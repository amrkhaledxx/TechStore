"""Local demo only. No external payment gateway, card data or real funds."""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel
from sqlalchemy import text

from backend.database import engine
from backend.orders import money
from backend.sessions import current_user


router = APIRouter(tags=["Demo payments and order status"])
User = Annotated[dict, Depends(current_user)]
OrderId = Annotated[int, Path(ge=1, le=9223372036854775807)]


class Simulation(BaseModel, extra="forbid"):
    outcome: Literal["approved", "declined"]


class PaymentResult(BaseModel):
    order_id: int
    order_status: str
    payment_status: Literal["paid", "declined"]
    amount: Decimal
    currency: str
    method: Literal["simulation"] = "simulation"
    reference: str | None = None
    paid_at: datetime | None = None


class Shipment(BaseModel, extra="forbid"):
    status: Literal["shipped", "delivered"]


class Status(BaseModel):
    order_id: int
    status: str


class Event(BaseModel):
    status: str
    created_at: datetime


def owned_order(db, order_id, user_id, *, lock=False):
    # Every customer operation is restricted to the current user's order.
    sql = """
        SELECT id, status, total, currency, created_at
        FROM orders WHERE id = :oid AND user_id = :uid
    """
    if lock:
        sql += " FOR UPDATE"
    order = db.execute(text(sql), {"oid": order_id, "uid": user_id}).mappings().first()
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


def record_transition(db, oid, actor_id, old, new):
    params = {"oid": oid, "actor": actor_id, "old": old, "new": new}
    changed = db.execute(text("""
        UPDATE orders SET status = :new
        WHERE id = :oid AND status = :old RETURNING id
    """), params).scalar_one_or_none()
    if changed is None:
        raise HTTPException(409, "Order changed. Reload the order.")
    db.execute(text("""
        INSERT INTO order_events (order_id, actor_id, status)
        VALUES (:oid, :actor, :new)
    """), params)


def read_payment(db, oid):
    row = db.execute(text("""
        SELECT p.order_id, o.status AS order_status, p.amount,
               p.currency, p.method, p.reference, p.paid_at
        FROM payments p JOIN orders o ON o.id = p.order_id
        WHERE p.order_id = :oid
    """), {"oid": oid}).mappings().first()
    if row is None:
        raise HTTPException(404, "No payment recorded for this order")
    return PaymentResult(**{**row, "amount": money(row["amount"])}, payment_status="paid")


@router.post("/orders/{order_id}/simulate-payment", response_model=PaymentResult)
def simulate_payment(order_id: OrderId, data: Simulation, user: User):
    """Simulate approval or rejection locally. No real money is processed."""
    with engine.begin() as db:
        order = owned_order(db, order_id, user["id"], lock=True)
        if order["status"] == "cancelled":
            raise HTTPException(409, "Cancelled orders cannot be paid")
        if order["status"] != "pending":
            # Retries always return the first receipt and never change fulfillment.
            return read_payment(db, order_id)
        if data.outcome == "declined":
            return PaymentResult(
                order_id=order_id, order_status="pending", payment_status="declined",
                amount=money(order["total"]), currency=order["currency"]
            )
        # Only the total saved at checkout can become the receipt amount.
        # Stock was already deducted at checkout. Payment never touches products.
        db.execute(text("""
            INSERT INTO payments (order_id, reference, amount, currency)
            SELECT id, :ref, total, currency FROM orders WHERE id = :oid
        """), {"oid": order_id, "ref": "DEMO-" + uuid4().hex})
        record_transition(db, order_id, user["id"], "pending", "paid")
        return read_payment(db, order_id)


@router.get("/orders/{order_id}/payment", response_model=PaymentResult)
def payment_details(order_id: OrderId, user: User):
    """Show the authenticated customer's simulated receipt."""
    with engine.connect() as db:
        owned_order(db, order_id, user["id"])
        return read_payment(db, order_id)


@router.get("/orders/{order_id}/history", response_model=list[Event])
def order_history(order_id: OrderId, user: User):
    """Start with the checkout timestamp, including orders created before Step 17."""
    with engine.connect() as db:
        order = owned_order(db, order_id, user["id"])
        events = db.execute(text("""
            SELECT status, created_at FROM order_events
            WHERE order_id = :oid ORDER BY id
        """), {"oid": order_id}).mappings()
        return [Event(status="pending", created_at=order["created_at"])] + [
            Event(**row) for row in events
        ]


@router.post("/orders/{order_id}/cancel", response_model=Status)
def cancel_order(order_id: OrderId, user: User):
    """Cancel an unpaid order and restore stock exactly once."""
    with engine.begin() as db:
        order = owned_order(db, order_id, user["id"], lock=True)
        if order["status"] == "cancelled":
            return Status(order_id=order_id, status="cancelled")
        if order["status"] != "pending":
            raise HTTPException(409, "Only pending orders can be cancelled")
        lines = db.execute(text("""
            SELECT product_id, quantity FROM order_items
            WHERE order_id = :oid ORDER BY product_id
        """), {"oid": order_id}).mappings().all()
        if not lines:
            raise HTTPException(409, "Order has no items")
        # Acquire product locks in checkout order to avoid opposing lock orders.
        for line in lines:
            changed = db.execute(text("""
                UPDATE products SET stock = stock + :qty
                WHERE id = :pid AND stock <= 2147483647 - :qty
                RETURNING id
            """), {"pid": line["product_id"], "qty": line["quantity"]}).scalar_one_or_none()
            if changed is None:
                raise HTTPException(409, "Could not restore inventory")
        record_transition(db, order_id, user["id"], "pending", "cancelled")
        return Status(order_id=order_id, status="cancelled")


@router.patch("/admin/orders/{order_id}/status", response_model=Status, tags=["Admin"])
def update_fulfillment(order_id: OrderId, data: Shipment, user: User):
    """Admins can ship a paid order and mark a shipped order delivered."""
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required")
    with engine.begin() as db:
        status = db.execute(text("""
            SELECT status FROM orders WHERE id = :oid FOR UPDATE
        """), {"oid": order_id}).scalar_one_or_none()
        if status is None:
            raise HTTPException(404, "Order not found")
        if status == data.status:
            return Status(order_id=order_id, status=status)
        next_status = {"paid": "shipped", "shipped": "delivered"}
        if next_status.get(status) != data.status:
            raise HTTPException(409, "Expected paid -> shipped -> delivered")
        record_transition(db, order_id, user["id"], status, data.status)
        return Status(order_id=order_id, status=data.status)
