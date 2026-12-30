"""Serve only the four public storefront files, on the same origin as the API."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(prefix="/shop", include_in_schema=False)
PUBLIC = Path(__file__).resolve().parents[1] / "frontend" / "store"
HEADERS = {
    "Cache-Control": "no-cache",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


@router.get("")
def storefront():
    return FileResponse(PUBLIC / "index.html", media_type="text/html", headers=HEADERS)


@router.get("/assets/{filename}")
def asset(filename: Literal["art.js", "shop.js", "shop.css"]):
    mime = "text/css" if filename.endswith(".css") else "application/javascript"
    return FileResponse(PUBLIC / filename, media_type=mime, headers=HEADERS)
