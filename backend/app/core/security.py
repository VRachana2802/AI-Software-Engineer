"""Password hashing and JWT token utilities."""
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Optional

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

# We call bcrypt directly rather than going through passlib's CryptContext:
# passlib 1.7.x's bcrypt backend probes bcrypt.__about__.__version__, which
# was removed in bcrypt>=4.1, causing spurious failures. bcrypt's own API
# is stable and this avoids the dependency entirely.
_BCRYPT_MAX_BYTES = 72  # bcrypt silently ignores bytes beyond this; we truncate explicitly.


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    try:
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except ValueError:
        return False


def _create_token(subject: str, expires_delta: timedelta, token_type: Literal["access", "refresh"]) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(subject: str) -> str:
    return _create_token(
        subject,
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "access",
    )


def create_refresh_token(subject: str) -> str:
    return _create_token(
        subject,
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "refresh",
    )


class TokenError(Exception):
    """Raised when a JWT is invalid, expired, or the wrong type."""


def decode_token(token: str, expected_type: Literal["access", "refresh"]) -> str:
    """Decode a JWT and return its subject (user id), or raise TokenError."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise TokenError("Invalid or expired token") from exc

    if payload.get("type") != expected_type:
        raise TokenError(f"Expected a {expected_type} token")

    subject: Optional[str] = payload.get("sub")
    if subject is None:
        raise TokenError("Token missing subject")

    return subject
