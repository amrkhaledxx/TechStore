"""Shopping cart endpoints. All cart access is scoped to the signed-in user."""
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import text

from backend.database import engine
from backend.sessions import current_user


router = APIRouter(prefix="/cart", tags=["Cart"])
User = Annotated[dict, Depends(current_user)]
ProductId = Annotated[int, Path(ge=1, le=2147483647)]


class Quantity(BaseModel, extra="forbid"):
    quantity: int = Field(strict=True, ge=1, le=2147483647)


class AddItem(Quantity):
    product_id: int = Field(strict=True, ge=1, le=2147483647)


class CartItem(BaseModel):
    product_id: int
    name: str
    price: Decimal
    quantity: int
    subtotal: Decimal
    available: bool


class Cart(BaseModel):
    items: list[CartItem]
    total_quantity: int
    total: Decimal
    currency: str = "EGP"
    ready_for_checkout: bool


def read_cart(db, user_id):
    # Prices come from the catalog. A cart does not reserve inventory.
    query = text("""
        SELECT p.id AS product_id, p.name, p.price, ci.quantity,
               (p.is_active AND p.stock >= ci.quantity) AS available
        FROM cart_items ci
        JOIN products p ON p.id = ci.product_id
        WHERE ci.user_id = :uid
        ORDER BY ci.product_id
    """)
    items = []
    for row in db.execute(query, {"uid": user_id}).mappings():
        price = Decimal(str(row["price"])).quantize(Decimal("0.01"))
        items.append(CartItem(
            product_id=row["product_id"], name=row["name"], price=price,
            quantity=row["quantity"], subtotal=price * row["quantity"],
            available=row["available"]
        ))
    return Cart(
        items=items,
        total_quantity=sum(item.quantity for item in items),
        total=sum((item.subtotal for item in items), Decimal("0.00")),
        ready_for_checkout=bool(items) and all(item.available for item in items),
    )


@router.get("", response_model=Cart)
def get_cart(user: User):
    with engine.connect() as db:
        return read_cart(db, user["id"])


# Lock the product for the duration of the stock check and cart write.
LOCK_PRODUCT = text("""
    SELECT stock FROM products
    WHERE id = :pid AND is_active = TRUE
    FOR SHARE
""")

# Merge repeated additions atomically, even for simultaneous requests.
ADD = text("""
    INSERT INTO cart_items (user_id, product_id, quantity)
    VALUES (:uid, :pid, :qty)
    ON CONFLICT (user_id, product_id) DO UPDATE
    SET quantity = cart_items.quantity + EXCLUDED.quantity
    WHERE cart_items.quantity <= :stock - EXCLUDED.quantity
    RETURNING quantity
""")

SET_QUANTITY = text("""
    INSERT INTO cart_items (user_id, product_id, quantity)
    VALUES (:uid, :pid, :qty)
    ON CONFLICT (user_id, product_id) DO UPDATE
    SET quantity = EXCLUDED.quantity
    RETURNING quantity
""")


def save_item(user_id, product_id, quantity, statement):
    params = {"uid": user_id, "pid": product_id, "qty": quantity}
    with engine.begin() as db:
        stock = db.execute(LOCK_PRODUCT, params).scalar_one_or_none()
        if stock is None:
            raise HTTPException(404, "Product is unavailable")
        if quantity > stock:
            raise HTTPException(409, "Not enough stock")
        params["stock"] = stock
        if db.execute(statement, params).scalar_one_or_none() is None:
            raise HTTPException(409, "Cart quantity would exceed stock")
        return read_cart(db, user_id)


@router.post("/items", response_model=Cart)
def add_to_cart(data: AddItem, user: User):
    """Add units to the existing quantity of one product."""
    return save_item(user["id"], data.product_id, data.quantity, ADD)


@router.put("/items/{product_id}", response_model=Cart)
def set_cart_quantity(product_id: ProductId, data: Quantity, user: User):
    """Set the exact quantity. Repeating the same request is safe."""
    return save_item(user["id"], product_id, data.quantity, SET_QUANTITY)


@router.delete("/items/{product_id}", response_model=Cart)
def remove_from_cart(product_id: ProductId, user: User):
    with engine.begin() as db:
        db.execute(text("""
            DELETE FROM cart_items
            WHERE user_id = :uid AND product_id = :pid
        """), {"uid": user["id"], "pid": product_id})
        return read_cart(db, user["id"])


@router.delete("", response_model=Cart)
def clear_cart(user: User):
    with engine.begin() as db:
        db.execute(text("DELETE FROM cart_items WHERE user_id = :uid"),
                   {"uid": user["id"]})
        return read_cart(db, user["id"])
