"""Authenticated local checkout, order history and receipts. No payment is taken."""
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from backend.database import engine
from backend.sessions import current_user


router = APIRouter(prefix="/orders", tags=["Orders"])
User = Annotated[dict, Depends(current_user)]
CENT = Decimal("0.01")


class ExpectedItem(BaseModel, extra="forbid"):
    product_id: int = Field(strict=True, ge=1, le=2147483647)
    quantity: int = Field(strict=True, ge=1, le=2147483647)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class Checkout(BaseModel, extra="forbid"):
    request_id: UUID
    items: list[ExpectedItem] = Field(min_length=1)


class Summary(BaseModel):
    id: int
    status: str
    created_at: datetime
    total: Decimal
    currency: str


class OrderLine(BaseModel):
    product_id: int
    name: str
    quantity: int
    price: Decimal
    subtotal: Decimal


class Receipt(Summary):
    items: list[OrderLine]


def money(value):
    return Decimal(str(value)).quantize(CENT)


def receipt(db, uid, oid):
    order = db.execute(text("""
        SELECT id, status, total, currency, created_at
        FROM orders WHERE id = :oid AND user_id = :uid
    """), {"uid": uid, "oid": oid}).mappings().first()
    if order is None:
        raise HTTPException(404, "Order not found")

    # Always show the name and price at checkout, even after catalog updates.
    rows = db.execute(text("""
        SELECT product_id, product_name, unit_price, quantity
        FROM order_items WHERE order_id = :oid ORDER BY product_id
    """), {"oid": oid}).mappings()
    items = []
    for row in rows:
        price = money(row["unit_price"])
        items.append(OrderLine(
            product_id=row["product_id"], name=row["product_name"],
            quantity=row["quantity"], price=price, subtotal=price * row["quantity"]
        ))
    return Receipt(**{**order, "total": money(order["total"])}, items=items)


def snapshot(items):
    return {line.product_id: (line.quantity, line.price) for line in items}


@router.post("/checkout", status_code=201, response_model=Receipt)
def checkout(data: Checkout, user: User, response: Response):
    """Send a new request_id per purchase. Retry the same request with the same ID."""
    wanted = snapshot(data.items)
    if len(wanted) != len(data.items):
        raise HTTPException(422, "Provide each product once")
    uid = user["id"]
    args = {"uid": uid, "key": str(data.request_id)}
    with engine.begin() as db:
        # Serialize checkouts for this account, including retries after a timeout.
        account = db.execute(text("""
            SELECT id FROM users WHERE id = :uid AND is_active = TRUE FOR NO KEY UPDATE
        """), args).scalar_one_or_none()
        if account is None:
            raise HTTPException(401, "Please sign in")

        previous = db.execute(text("""
            SELECT id FROM orders WHERE user_id = :uid AND request_id = :key
        """), args).scalar_one_or_none()
        if previous is not None:
            saved = receipt(db, uid, previous)
            if snapshot(saved.items) != wanted:
                raise HTTPException(409, "Request ID already used with different items")
            response.status_code = 200
            return saved

        # Lock products in one consistent order before touching cart rows.
        products = db.execute(text("""
            SELECT id, name, price, stock, is_active FROM products
            WHERE id IN (SELECT product_id FROM cart_items WHERE user_id = :uid)
            ORDER BY id FOR UPDATE
        """), args).mappings().all()
        # These are exactly the rows this order consumes. On any error they
        # are restored automatically by engine.begin() rolling back.
        rows = db.execute(text("""
            DELETE FROM cart_items WHERE user_id = :uid RETURNING product_id, quantity
        """), args)
        quantities = {row.product_id: row.quantity for row in rows}
        if not quantities:
            raise HTTPException(409, "Cart is empty")
        if quantities.keys() != wanted.keys() or {p["id"] for p in products} != quantities.keys():
            raise HTTPException(409, "Cart changed. Review it before checkout")

        total = Decimal("0.00")
        lines = []
        for p in products:
            pid = p["id"]
            qty = quantities[pid]
            price = money(p["price"])
            if (qty, price) != wanted[pid]:
                raise HTTPException(409, "Quantity or price changed. Review your cart")
            if not p["is_active"] or p["stock"] < qty:
                raise HTTPException(409, f"Product {pid} is unavailable in this quantity")
            total += price * qty
            lines.append({"pid": pid, "name": p["name"], "price": price, "qty": qty})

        # Use server-side prices and user identity only.
        oid = db.execute(text("""
            INSERT INTO orders (user_id, request_id, total)
            VALUES (:uid, :key, :total) RETURNING id
        """), {**args, "total": total}).scalar_one()
        for line in lines:
            updated_id = db.execute(text("""
                UPDATE products SET stock = stock - :qty
                WHERE id = :pid AND is_active = TRUE AND stock >= :qty RETURNING id
            """), line).scalar_one_or_none()
            if updated_id is None:
                raise HTTPException(409, "Insufficient stock")
            db.execute(text("""
                INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                VALUES (:oid, :pid, :name, :price, :qty)
            """), {**line, "oid": oid})
        return receipt(db, uid, oid)


@router.get("", response_model=list[Summary])
def my_orders(user: User, limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0)):
    """Newest orders first, scoped to the signed-in account."""
    with engine.connect() as db:
        rows = db.execute(text("""
            SELECT id, status, total, currency, created_at
            FROM orders WHERE user_id = :uid ORDER BY id DESC LIMIT :n OFFSET :skip
        """), {"uid": user["id"], "n": limit, "skip": offset}).mappings()
        return [{**r, "total": money(r["total"])} for r in rows]


@router.get("/{order_id}", response_model=Receipt)
def order_details(order_id: Annotated[int, Path(ge=1, le=9223372036854775807)], user: User):
    with engine.connect() as db:
        return receipt(db, user["id"], order_id)
