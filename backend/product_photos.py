"""Local product photos for TechStore. No network requests or original uploads."""
from pathlib import Path
import re
import struct
import uuid
import zlib

from fastapi import HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from backend.database import engine


BASE = Path(__file__).resolve().parents[1]
SAMPLES = BASE / "frontend" / "store" / "photos"
UPLOADS = BASE / "var" / "product-photos"
URL = "/products/photos/"
DEFAULTS = {
    (1, "Gaming Mouse"): "mouse.jpg",
    (2, "Mechanical Keyboard"): "keyboard.jpg",
    (3, "Gaming Headset"): "headset.jpg",
    (4, "Lenovo LOQ"): "loq.jpg",
    (5, "Samsung Monitor"): "monitor.jpg",
    (6, "Gaming Controller"): "controller.jpg",
}
CUSTOM = re.compile(r"([1-9][0-9]{0,9})-([a-f0-9]{32})\.png")


def with_photo(row):
    result = dict(row)
    sample = DEFAULTS.get((result["id"], result["name"]))
    if sample and not (SAMPLES / sample).is_file():
        sample = None
    saved = result.get("image_url") or ""
    match = CUSTOM.fullmatch(saved.removeprefix(URL)) if saved.startswith(URL) else None
    custom = bool(match and int(match[1]) == result["id"])
    result["photo_kind"] = "upload" if custom else "sample" if sample else "drawing"
    result["image_url"] = saved if custom else URL + sample if sample else None
    return result


def serve_photo(filename: str):
    if filename in DEFAULTS.values():
        path, mime = SAMPLES / filename, "image/jpeg"
    elif CUSTOM.fullmatch(filename):
        path, mime = UPLOADS / filename, "image/png"
    else:
        raise HTTPException(404, "Unknown photo")
    if not path.is_file() or path.is_symlink():
        raise HTTPException(404, "Missing photo")
    return FileResponse(path, media_type=mime, headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "public, max-age=3600",
        "Content-Security-Policy": "default-src 'none'",
    })


def _chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))


def png(width, height, rgb):
    # Only bounded, raw RGB pixels are accepted. Encode a new 8-bit truecolor
    # PNG (filter 0 per row) so metadata and user-supplied file types never persist.
    stride = width * 3
    rows = b"".join(b"\x00" + rgb[i:i + stride] for i in range(0, len(rgb), stride))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", zlib.compress(rows, 5)) + _chunk(b"IEND", b""))


def _update(product_id, content):
    if not 1 <= product_id <= 2147483647:
        raise HTTPException(404, "Product not found")
    previous = None
    new_path = None
    new_url = None
    try:
        with engine.begin() as db:
            record = db.execute(text(
                "SELECT id, name, image_url FROM products WHERE id=:id FOR UPDATE"
            ), {"id": product_id}).mappings().first()
            if not record:
                raise HTTPException(404, "Product not found")
            if record["image_url"]:
                if with_photo(record)["photo_kind"] != "upload":
                    raise HTTPException(409, "Unmanaged image URL. Original preserved.")
                previous = UPLOADS / record["image_url"].removeprefix(URL)
            if content is not None:
                UPLOADS.mkdir(parents=True, exist_ok=True)
                if UPLOADS.resolve() != UPLOADS:
                    raise HTTPException(409, "Check upload directory")
                path = UPLOADS / f"{product_id}-{uuid.uuid4().hex}.png"
                with path.open("xb") as handle:
                    new_path = path
                    handle.write(content)
                new_url = URL + path.name
            db.execute(text("UPDATE products SET image_url=:url WHERE id=:id"),
                       {"id": product_id, "url": new_url})
    except Exception:
        if new_path:
            new_path.unlink(missing_ok=True)
        raise
    if previous and UPLOADS.resolve() == UPLOADS:
        try:
            previous.unlink(missing_ok=True)
        except OSError:
            pass  # A viewer may still hold the old file open on Windows.
    return with_photo({"id": product_id, "name": record["name"], "image_url": new_url})


async def upload_photo(product_id: int, request: Request, width: int = Query(ge=1, le=960),
                       height: int = Query(ge=1, le=960)):
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/octet-stream":
        raise HTTPException(415, "Expected RGB pixel data")
    expected = width * height * 3
    data = bytearray()
    async for block in request.stream():
        if len(data) + len(block) > expected:
            raise HTTPException(413, "Image is too large")
        data.extend(block)
    if len(data) != expected:
        raise HTTPException(422, "Incomplete image")
    content = await run_in_threadpool(png, width, height, bytes(data))
    return await run_in_threadpool(_update, product_id, content)


def reset_photo(product_id: int):
    return _update(product_id, None)
