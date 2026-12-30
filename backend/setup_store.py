"""Initialize an empty local PostgreSQL database. Run python -m backend.setup_store."""
import secrets
from getpass import getpass
from pathlib import Path

from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError


def configure_if_needed():
    env = Path(__file__).with_name(".env")
    if env.exists():
        return
    name = input("Database [techstore_db]: ").strip() or "techstore_db"
    role = input("Database owner [techstore_user]: ").strip() or "techstore_user"
    password = getpass("PostgreSQL password for that role: ")
    if not password:
        raise SystemExit("A password is required. No configuration written.")
    url = URL.create("postgresql+psycopg", username=role, password=password, host="127.0.0.1",
                     port=5432, database=name, query={"connect_timeout": "5"})
    check = create_engine(url)
    try:
        with check.connect() as db:
            db.execute(text("SELECT 1"))
    finally:
        check.dispose()
    value = url.render_as_string(hide_password=False)
    if any(c in value for c in "\r\n"):
        raise SystemExit("Invalid connection settings.")
    with env.open("x", encoding="utf-8") as target:
        target.write(f"DATABASE_URL={value}\nJWT_SECRET={secrets.token_urlsafe(48)}\n")


def setup_catalog(engine):
    with engine.begin() as db:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS categories (
                id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                name VARCHAR(100) NOT NULL UNIQUE,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                description TEXT,
                price DECIMAL(12,2) NOT NULL CHECK (price > 0),
                stock INT NOT NULL DEFAULT 0 CHECK (stock >= 0),
                image_url TEXT,
                category_id INT NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
            )
        """))
        db.execute(text("LOCK TABLE categories, products IN SHARE ROW EXCLUSIVE MODE"))
        if db.scalar(text("SELECT EXISTS(SELECT 1 FROM categories) OR EXISTS(SELECT 1 FROM products)")):
            return
        names = ["Laptops", "Accessories", "Monitors", "Smartphones", "Gaming", "Audio"]
        ids = {}
        for name in names:
            ids[name] = db.scalar(text("INSERT INTO categories(name) VALUES (:n) RETURNING id"), {"n":name})
        for name, price, stock, category in [
            ("Gaming Mouse", 750, 10, "Accessories"),
            ("Mechanical Keyboard", 1500, 5, "Accessories"),
            ("Gaming Headset", 2000, 8, "Audio"),
            ("Lenovo LOQ", 45000, 4, "Laptops"),
            ("Samsung Monitor", 8000, 7, "Monitors"),
            ("Gaming Controller", 2500, 12, "Gaming"),
        ]:
            db.execute(text("""
                INSERT INTO products(name,price,stock,category_id) VALUES (:n,:p,:s,:c)
            """), {"n":name, "p":price, "s":stock, "c":ids[category]})


def main():
    configure_if_needed()
    from backend.database import engine
    from backend.setup_users import setup_users
    from backend.setup_cart import setup_cart
    from backend.setup_orders import setup_orders
    from backend.setup_payments import setup_payments
    setup_catalog(engine)
    setup_users()
    setup_cart()
    setup_orders()
    setup_payments()
    print("TechStore tables ready.")


if __name__ == "__main__":
    try:
        main()
    except SQLAlchemyError:
        raise SystemExit("Database setup failed. Check PostgreSQL, your connection settings and role permissions.") from None
