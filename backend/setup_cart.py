"""Run from the TechStore root with python -m backend.setup_cart."""
from sqlalchemy import text
from backend.database import engine


def setup_cart():
    with engine.begin() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS cart_items (
                user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                product_id INT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                quantity INT NOT NULL CHECK (quantity > 0),
                PRIMARY KEY (user_id, product_id)
            )
        """))
        db.execute(text("""
            CREATE INDEX IF NOT EXISTS cart_items_product_idx
            ON cart_items (product_id)
        """))


if __name__ == "__main__":
    setup_cart()
    print("Cart table ready")
