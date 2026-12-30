from typing import Annotated
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field, SecretStr, StringConstraints
from pwdlib import PasswordHash
from sqlalchemy import text
from backend.database import engine

router = APIRouter(prefix="/auth", tags=["Auth"])

hasher = PasswordHash.recommended()


class RegisterInput(BaseModel, extra="forbid"):

    name: Annotated[str, StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )]

    email: EmailStr

    password: SecretStr = Field(
        min_length=15,
        max_length=128
    )


class PublicUser(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str


@router.post("/register", status_code=201, response_model=PublicUser)
def register(data: RegisterInput):

    params = {
        "name": data.name,
        "email": data.email.lower(),
        "hash": hasher.hash(data.password.get_secret_value())
    }

    query = text("""
        INSERT INTO users (name, email, password_hash, role)
        VALUES (:name, :email, :hash, 'customer')
        ON CONFLICT (LOWER(email)) DO NOTHING
        RETURNING id, name, email, role
    """)

    with engine.begin() as db:
        user = db.execute(query, params).mappings().first()

    if user is None:
        raise HTTPException(409, "Email already registered")

    return dict(user)
