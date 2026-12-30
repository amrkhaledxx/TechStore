"""Create TechStore's local demo payment receipts and order event log."""
from sqlalchemy import text
from backend.database import engine


def setup_payments():
    with engine.begin() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS payments (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                order_id BIGINT NOT NULL UNIQUE REFERENCES orders(id) ON DELETE RESTRICT,
                reference VARCHAR(42) NOT NULL UNIQUE,
                amount NUMERIC(30, 2) NOT NULL CHECK (amount > 0),
                currency CHAR(3) NOT NULL CHECK (currency = 'EGP'),
                method VARCHAR(16) NOT NULL DEFAULT 'simulation' CHECK (method = 'simulation'),
                paid_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS order_events (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                order_id BIGINT NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
                actor_id INT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                status VARCHAR(16) NOT NULL
                    CHECK (status IN ('paid', 'shipped', 'delivered', 'cancelled')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (order_id, status)
            )
        """))
        # Check for incompatible prior schemas before linking the new routes.
        db.execute(text("""
            SELECT p.id, p.order_id, p.reference, p.amount, p.currency, p.method, p.paid_at,
                   e.id, e.order_id, e.actor_id, e.status, e.created_at
            FROM payments p JOIN order_events e ON e.order_id = p.order_id WHERE FALSE
        """))


if __name__ == "__main__":
    setup_payments()
    print("Payment tables ready")
