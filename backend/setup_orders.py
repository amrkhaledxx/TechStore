"""Create the order tables with: python -m backend.setup_orders"""
from sqlalchemy import text

from backend.database import engine


def setup_orders():
    with engine.begin() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                user_id INT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                request_id VARCHAR(36) NOT NULL,
                status VARCHAR(16) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'paid', 'shipped', 'delivered', 'cancelled')),
                total NUMERIC(30, 2) NOT NULL CHECK (total > 0),
                currency CHAR(3) NOT NULL DEFAULT 'EGP' CHECK (currency = 'EGP'),
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user_id, request_id)
            )
        """))
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS order_items (
                order_id BIGINT NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
                product_id INT NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
                product_name TEXT NOT NULL,
                unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price > 0),
                quantity INT NOT NULL CHECK (quantity > 0),
                PRIMARY KEY (order_id, product_id)
            )
        """))
        db.execute(text("""
            CREATE INDEX IF NOT EXISTS orders_user_history_idx
            ON orders (user_id, id DESC)
        """))
        db.execute(text("""
            CREATE INDEX IF NOT EXISTS order_items_product_idx
            ON order_items (product_id)
        """))
        # Check existing installations too. Nothing is dropped or truncated.
        db.execute(text("""
            SELECT o.id, o.user_id, o.request_id, o.status, o.total, o.currency,
                   o.created_at, i.product_id, i.product_name, i.quantity, i.unit_price
            FROM orders o JOIN order_items i ON i.order_id = o.id WHERE FALSE
        """))


if __name__ == "__main__":
    setup_orders()
    print("Order tables ready")
