import asyncio
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidTokenError
from fastapi import Response
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import get_settings
settings = get_settings()

REFRESH_COOKIE_PATH = "/api/auth/refresh-token"

# First hasher is used for new hashes, the rest only for verifying old ones
password_hasher = PasswordHash((Argon2Hasher(), BcryptHasher()))
_DUMMY_HASH = password_hasher.hash("dummy-password")

# Hashing is CPU-heavy; run it off the event loop
async def hash_password(password: str) -> str:
    return await asyncio.to_thread(password_hasher.hash, password)


async def verify_password(plain: str, hashed: str | None) -> tuple[bool, str | None]:
    """Returns (is_valid, new_hash_if_upgrade_needed). Constant-ish time for unknown users."""
    if hashed is None:
        await asyncio.to_thread(password_hasher.verify, plain, _DUMMY_HASH)
        return False, None
    return await asyncio.to_thread(password_hasher.verify_and_update, plain, hashed )


def create_token(sub: str, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": sub,
            "type": token_type,
            "iat": now,
            "exp": now + expires_delta,
            "jti": uuid.uuid4().hex,
        },
        settings.secret_key,
        algorithm = settings.algorithm,
    )


def decode_token(token: str, expected_type: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except InvalidTokenError:
        return None
    return payload if payload.get("type") == expected_type else None


def set_auth_cookies(response: Response, user_id: str, *, refresh: bool = True) -> None:
    access_ttl = timedelta(minutes=settings.access_token_expire_minutes)
    refresh_ttl = timedelta(days=settings.refresh_token_expire_days)
    secure = settings.cookie_secure  # add to Settings; False only for plain-HTTP dev

    response.set_cookie(
        "access_token",
        create_token(user_id, "access", access_ttl),
        max_age=int(access_ttl.total_seconds()),
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )

    if refresh:
        response.set_cookie(
            "refresh_token",
            create_token(user_id, "refresh", refresh_ttl),
            max_age=int(refresh_ttl.total_seconds()),
            httponly=True,
            secure=secure,
            samesite="strict",
            path=REFRESH_COOKIE_PATH,
        )

    response.set_cookie(
        "csrf_token",
        secrets.token_urlsafe(32),
        max_age=int(refresh_ttl.total_seconds()),
        httponly=False,
        secure=secure,
        samesite="lax",
        path="/"
    )

def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path=REFRESH_COOKIE_PATH)
    response.delete_cookie("csrf_token", path="/")
    

"""
# Older code using python-jose and bcrypt[passlib]. No longer in use.

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=['bcrypt'], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
"""