import secrets
import time
import jwt

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import text

from backend.auth import PublicUser, hasher
from backend.database import config, engine


router = APIRouter(prefix="/auth", tags=["Auth"])

bearer = HTTPBearer(auto_error=False)

KEY = config["JWT_SECRET"]

TTL = 1800

DUMMY = hasher.hash(secrets.token_hex(24))


class LoginInput(BaseModel, extra="forbid"):

    email: EmailStr

    password: SecretStr = Field(
        min_length=1,
        max_length=128
    )


@router.post("/login")
def login(data: LoginInput, response: Response):

    query = text("""
        SELECT id, password_hash, is_active
        FROM users
        WHERE LOWER(email) = :email
    """)

    with engine.connect() as db:

        user = db.execute(
            query,
            {"email": data.email.lower()}
        ).mappings().first()

    saved = user["password_hash"] if user else DUMMY

    valid = hasher.verify(
        data.password.get_secret_value(),
        saved
    )

    if not user or not valid or not user["is_active"]:
        raise HTTPException(401, "Invalid email or password")

    now = int(time.time())

    claims = {
        "sub": str(user["id"]),
        "iat": now,
        "exp": now + TTL
    }

    token = jwt.encode(
        claims,
        KEY,
        algorithm="HS256"
    )

    response.headers["Cache-Control"] = "no-store"

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TTL
    }


def current_user(auth=Depends(bearer)):

    denied = HTTPException(
        401,
        "Please sign in",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if not auth:
        raise denied

    try:
        claims = jwt.decode(
            auth.credentials,
            KEY,
            algorithms=["HS256"],
            options={"require": ["sub", "iat", "exp"]}
        )

        user_id = int(claims["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise denied from None

    query = text("""
        SELECT id, name, email, role
        FROM users
        WHERE id = :id
        AND is_active = TRUE
    """)

    with engine.connect() as db:

        user = db.execute(
            query,
            {"id": user_id}
        ).mappings().first()

    if not user:
        raise denied

    return dict(user)


@router.get("/me", response_model=PublicUser)
def me(user=Depends(current_user)):
    return user
