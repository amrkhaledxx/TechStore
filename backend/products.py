from decimal import Decimal
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text
from backend.database import engine
from backend.product_photos import serve_photo, with_photo

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("")
def get_products(
    search: str = "",
    category: str = "",
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
):

    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "min_price cannot exceed max_price")

    term = search.strip().replace("!", "!!").replace("%", "!%").replace("_", "!_")

    query = text("""
        SELECT
            p.id,
            p.name,
            p.price,
            p.stock,
            c.name AS category,
            p.image_url
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.is_active = TRUE
        AND LOWER(p.name) LIKE LOWER(:search) ESCAPE '!'
        AND (:category = '' OR LOWER(c.name) = LOWER(:category))
        AND p.price >= COALESCE(:min_price, p.price)
        AND p.price <= COALESCE(:max_price, p.price)
        ORDER BY p.id
    """)

    params = {
        "search": f"%{term}%",
        "category": category.strip(),
        "min_price": min_price,
        "max_price": max_price
    }

    with engine.connect() as db:
        return [with_photo(row) for row in db.execute(query, params).mappings()]


@router.get("/{product_id}")
def get_product(product_id: int):

    query = text("""
        SELECT
            p.id,
            p.name,
            p.price,
            p.stock,
            c.name AS category,
            p.description,
            p.image_url
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = :id AND p.is_active = TRUE
    """)

    with engine.connect() as db:
        row = db.execute(query, {"id": product_id}).mappings().first()

    if row is None:
        raise HTTPException(404, "Product not found")

    return with_photo(row)


router.add_api_route("/photos/{filename}", serve_photo, methods=["GET"], include_in_schema=False)
# TechStore product photos v1
