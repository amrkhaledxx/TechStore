"""TechStore admin console. Public assets contain no data. All API calls require admin."""
from decimal import Decimal
from pathlib import Path as FilePath
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import text

from backend.database import engine
from backend.product_photos import reset_photo, upload_photo, with_photo
from backend.orders import money, receipt
from backend.sessions import current_user


router = APIRouter(prefix="/admin", tags=["Admin"])
UI = FilePath(__file__).with_name("admin_ui")
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


@router.get("", include_in_schema=False)
def dashboard():
    return FileResponse(UI / "index.html", media_type="text/html", headers=HEADERS)


@router.get("/ui/{asset}", include_in_schema=False)
def assets(asset: Literal["admin.css", "admin.js"]):
    mime = "text/css" if asset.endswith(".css") else "application/javascript"
    return FileResponse(UI / asset, media_type=mime, headers=HEADERS)


def require_admin(response: Response, user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required")
    response.headers["Cache-Control"] = "no-store"
    return user


api = APIRouter(dependencies=[Depends(require_admin)])
ID = Annotated[int, Path(ge=1, le=2147483647)]
OrderID = Annotated[int, Path(ge=1, le=9223372036854775807)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2147483647)]
Search = Annotated[str, Query(max_length=120)]


def keyword(value):
    term = value.strip().lower().replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return "%" + term + "%"


def page(db, sql, args, limit, offset):
    # All SQL fragments are defined in this module. User data is bound separately.
    args.update(n=limit + 1, skip=offset)
    rows = db.execute(text(sql + " LIMIT :n OFFSET :skip"), args).mappings().all()
    return {"items": [dict(r) for r in rows[:limit]], "more": len(rows) > limit}


@api.get("/overview")
def overview(admin=Depends(require_admin)):
    with engine.connect() as db:
        counts = dict(db.execute(text("""
            SELECT (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
                   (SELECT COUNT(*) FROM products WHERE is_active = TRUE) AS products,
                   (SELECT COUNT(*) FROM products WHERE is_active = TRUE AND stock <= 5) AS low,
                   (SELECT COUNT(*) FROM orders) AS orders,
                   (SELECT COUNT(*) FROM orders WHERE status = 'paid') AS ready,
                   (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE method = 'simulation') AS revenue
        """)).mappings().one())
        counts["revenue"] = str(money(counts["revenue"]))
        states = db.execute(text("""
            SELECT status, COUNT(*) AS count FROM orders GROUP BY status
        """))
        counts["states"] = {r.status: r.count for r in states}
        counts["stock_watch"] = [dict(r) for r in db.execute(text("""
            SELECT id, name, stock FROM products WHERE is_active = TRUE
            ORDER BY stock, id LIMIT 5
        """)).mappings()]
        return {"admin": admin["name"], **counts}


@api.get("/orders")
def list_orders(q: Search = "", status: Literal["all", "pending", "paid", "shipped", "delivered", "cancelled"] = "all",
                limit: Limit = 20, offset: Offset = 0):
    sql = """
        SELECT o.id, o.status, o.created_at, o.total, o.currency, u.name, u.email,
               (SELECT SUM(i.quantity) FROM order_items i WHERE i.order_id = o.id) AS quantity
        FROM orders o JOIN users u ON u.id = o.user_id
        WHERE (:state = 'all' OR o.status = :state)
        AND (LOWER(u.name) LIKE :q ESCAPE '!' OR LOWER(u.email) LIKE :q ESCAPE '!'
             OR CAST(o.id AS TEXT) LIKE :q ESCAPE '!')
        ORDER BY o.id DESC
    """
    with engine.connect() as db:
        result = page(db, sql, {"state": status, "q": keyword(q)}, limit, offset)
        for row in result["items"]:
            row["total"] = str(money(row["total"]))
        return result


@api.get("/orders/{order_id}")
def order_detail(order_id: OrderID):
    with engine.connect() as db:
        buyer = db.execute(text("""
            SELECT u.id, u.name, u.email FROM users u JOIN orders o ON u.id = o.user_id
            WHERE o.id = :oid
        """), {"oid": order_id}).mappings().first()
        if buyer is None:
            raise HTTPException(404, "Order not found")
        order = receipt(db, buyer["id"], order_id)
        payment = db.execute(text("""
            SELECT reference, paid_at, method FROM payments WHERE order_id = :oid
        """), {"oid": order_id}).mappings().first()
        return {"order": order.model_dump(mode="json"), "buyer": dict(buyer),
                "payment": dict(payment) if payment else None}


@api.get("/categories")
def categories():
    with engine.connect() as db:
        return [dict(r) for r in db.execute(text("SELECT id, name FROM categories ORDER BY name")).mappings()]


@api.get("/products")
def list_products(q: Search = "", status: Literal["all", "active", "hidden", "low"] = "all",
                  limit: Limit = 20, offset: Offset = 0):
    sql = """
        SELECT p.id, p.name, p.category_id, c.name AS category, p.description, p.image_url,
               p.price, p.stock, p.is_active
        FROM products p JOIN categories c ON p.category_id = c.id
        WHERE (LOWER(p.name) LIKE :q ESCAPE '!' OR LOWER(c.name) LIKE :q ESCAPE '!'
               OR CAST(p.id AS TEXT) LIKE :q ESCAPE '!')
    """
    sql += {"all": "", "active": " AND p.is_active = TRUE", "hidden": " AND p.is_active = FALSE",
            "low": " AND p.is_active = TRUE AND p.stock <= 5"}[status]
    with engine.connect() as db:
        result = page(db, sql + " ORDER BY p.id DESC", {"q": keyword(q)}, limit, offset)
        for row in result["items"]:
            row["price"] = str(money(row["price"]))
            row.update(with_photo(row))
        return result


class Product(BaseModel, extra="forbid"):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    category_id: int = Field(strict=True, ge=1, le=2147483647)
    description: str = Field(default="", max_length=4000)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(strict=True, ge=0, le=2147483647)
    is_active: bool = Field(strict=True)


class EditProduct(Product):
    expected_stock: int = Field(strict=True, ge=0, le=2147483647)


def check_category(db, category_id):
    if db.scalar(text("SELECT id FROM categories WHERE id = :cid FOR SHARE"), {"cid": category_id}) is None:
        raise HTTPException(422, "Unknown category")


@api.post("/products", status_code=201)
def add_product(data: Product):
    with engine.begin() as db:
        check_category(db, data.category_id)
        pid = db.scalar(text("""
            INSERT INTO products (name, category_id, description, price, stock, is_active)
            VALUES (:name, :category_id, :description, :price, :stock, :is_active)
            RETURNING id
        """), data.model_dump())
    return {"id": pid}


@api.put("/products/{product_id}")
def update_product(product_id: ID, data: EditProduct):
    # Do not overwrite a stock change caused by checkout after opening the form.
    with engine.begin() as db:
        check_category(db, data.category_id)
        pid = db.scalar(text("""
            UPDATE products SET name=:name, category_id=:category_id,
                   description=:description, price=:price, stock=:stock, is_active=:is_active
            WHERE id=:pid AND stock=:expected_stock RETURNING id
        """), {**data.model_dump(), "pid": product_id})
        if pid is None:
            raise HTTPException(409, "Product or stock changed. Reload and try again.")
    return {"id": pid}


@api.get("/customers")
def list_customers(q: Search = "", status: Literal["all", "active", "inactive"] = "all",
                   limit: Limit = 20, offset: Offset = 0):
    sql = """
        SELECT u.id, u.name, u.email, u.is_active, u.created_at,
               COUNT(o.id) AS orders, COALESCE(SUM(p.amount), 0) AS spent
        FROM users u LEFT JOIN orders o ON o.user_id = u.id
        LEFT JOIN payments p ON p.order_id = o.id AND p.method = 'simulation'
        WHERE u.role = 'customer'
          AND (LOWER(u.name) LIKE :q ESCAPE '!' OR LOWER(u.email) LIKE :q ESCAPE '!')
    """
    sql += {"all": "", "active": " AND u.is_active = TRUE", "inactive": " AND u.is_active = FALSE"}[status]
    sql += " GROUP BY u.id, u.name, u.email, u.is_active, u.created_at ORDER BY u.id DESC"
    with engine.connect() as db:
        result = page(db, sql, {"q": keyword(q)}, limit, offset)
        for row in result["items"]:
            row["spent"] = str(money(row["spent"]))
        return result


class Access(BaseModel, extra="forbid"):
    is_active: bool = Field(strict=True)


@api.patch("/customers/{customer_id}/access")
def set_access(customer_id: ID, data: Access):
    with engine.begin() as db:
        row = db.execute(text("""
            UPDATE users SET is_active = :active
            WHERE id = :uid AND role = 'customer' RETURNING id, is_active
        """), {"uid": customer_id, "active": data.is_active}).mappings().first()
        if row is None:
            raise HTTPException(404, "Customer not found")
        return dict(row)


api.add_api_route("/products/{product_id}/photo", upload_photo, methods=["PUT"])
api.add_api_route("/products/{product_id}/photo", reset_photo, methods=["DELETE"])
router.include_router(api)

# TechStore product photos v1
