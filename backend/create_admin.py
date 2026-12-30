"""Local-only setup. Creates a separate admin and never promotes existing accounts."""
from argparse import ArgumentParser
from getpass import getpass
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from pydantic import EmailStr, TypeAdapter, ValidationError

from backend.auth import hasher
from backend.database import engine


def create_admin(email):
    try:
        email = TypeAdapter(EmailStr).validate_python(email).lower()
    except ValidationError:
        raise SystemExit("Enter a valid email.") from None
    with engine.connect() as db:
        existing = db.execute(text("""
            SELECT role, is_active FROM users WHERE LOWER(email) = :email
        """), {"email": email}).mappings().first()
    if existing:
        if existing["role"] == "admin" and existing["is_active"]:
            print(f"Admin already exists: {email}. Password unchanged.")
            return
        raise SystemExit("Email in use. Choose another with --email. No changes made.")
    print(f"Creating a local admin: {email}")
    password = getpass("New admin password (15-128 characters): ")
    if not 15 <= len(password) <= 128 or not password.strip():
        raise SystemExit("Use 15-128 characters. No account was created.")
    if password != getpass("Confirm new admin password: "):
        raise SystemExit("Passwords do not match. No account was created.")
    hashed = hasher.hash(password)
    with engine.begin() as db:
        new_id = db.scalar(text("""
            INSERT INTO users (name, email, password_hash, role)
            VALUES ('TechStore Admin', :email, :hash, 'admin')
            ON CONFLICT (LOWER(email)) DO NOTHING RETURNING id
        """), {"email": email, "hash": hashed})
        if new_id is None:
            raise SystemExit("Email in use. No changes made.")
    print(f"Admin ready: {email}")
    print("Open http://127.0.0.1:8000/admin")


if __name__ == "__main__":
    parser = ArgumentParser(description="Create a separate TechStore administrator")
    parser.add_argument("--email", default="admin@example.com")
    try:
        create_admin(parser.parse_args().email)
    except SQLAlchemyError:
        raise SystemExit("Database error. Check PostgreSQL and the users table.") from None
