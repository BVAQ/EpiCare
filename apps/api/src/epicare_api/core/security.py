"""Token and password primitives. No login flow lives here yet; this module only
provides the building blocks the future auth endpoints will use."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from pydantic import BaseModel

from epicare_api.core.config import Settings
from epicare_api.core.roles import Role

TokenType = Literal["access", "refresh"]

# argon2id with library defaults (RFC 9106 "second recommended" profile).
_hasher = PasswordHasher()


class TokenPayload(BaseModel):
    sub: str
    role: Role
    department_id: str | None = None
    type: TokenType
    jti: str
    iat: int
    exp: int


class InvalidTokenError(Exception):
    pass


def _encode(
    settings: Settings,
    *,
    subject: str,
    role: Role,
    department_id: str | None,
    token_type: TokenType,
    ttl: timedelta,
) -> str:
    now = datetime.now(UTC)
    claims: dict[str, Any] = {
        "sub": subject,
        "role": role.value,
        "department_id": department_id,
        "type": token_type,
        # jti lets a future revocation list target a single token.
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
    }
    return jwt.encode(
        claims, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )


def create_access_token(
    settings: Settings, *, subject: str, role: Role, department_id: str | None = None
) -> str:
    return _encode(
        settings,
        subject=subject,
        role=role,
        department_id=department_id,
        token_type="access",
        ttl=timedelta(minutes=settings.access_token_ttl_min),
    )


def create_refresh_token(
    settings: Settings, *, subject: str, role: Role, department_id: str | None = None
) -> str:
    return _encode(
        settings,
        subject=subject,
        role=role,
        department_id=department_id,
        token_type="refresh",
        ttl=timedelta(days=settings.refresh_token_ttl_days),
    )


def decode_token(settings: Settings, token: str, *, expected_type: TokenType) -> TokenPayload:
    try:
        raw = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            # Pin the algorithm list to prevent alg-confusion attacks.
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat", "type"]},
        )
        payload = TokenPayload.model_validate(raw)
    except (jwt.PyJWTError, ValueError) as exc:
        raise InvalidTokenError(str(exc)) from exc
    # A refresh token must never be accepted where an access token is expected.
    if payload.type != expected_type:
        raise InvalidTokenError("unexpected token type")
    return payload


async def hash_password(password: str) -> str:
    # argon2 is deliberately CPU-heavy (~tens of ms); keep it off the event loop.
    return await asyncio.to_thread(_hasher.hash, password)


async def verify_password(password: str, password_hash: str) -> bool:
    def _verify() -> bool:
        try:
            return _hasher.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False

    return await asyncio.to_thread(_verify)


def password_needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)
