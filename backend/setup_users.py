from sqlalchemy import text
from backend.database import engine


def setup_users():

    with engine.begin() as db:

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS users (

                id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

                name VARCHAR(100) NOT NULL
                    CHECK (btrim(name) <> ''),

                email VARCHAR(254) NOT NULL
                    CHECK (email = btrim(email) AND email <> ''),

                password_hash TEXT NOT NULL
                    CHECK (password_hash <> ''),

                role VARCHAR(20) NOT NULL DEFAULT 'customer'
                    CHECK (role IN ('customer', 'admin')),

                is_active BOOLEAN NOT NULL DEFAULT TRUE,

                created_at TIMESTAMPTZ NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            )
        """))

        db.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique
            ON users (LOWER(email))
        """))

    print("Users table ready")


if __name__ == "__main__":
    setup_users()
