from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from epicare_api.core.config import Settings, get_settings
from epicare_api.core.logging import get_logger
from epicare_api.core.roles import Role
from epicare_api.core.security import InvalidTokenError, decode_token
from epicare_api.db.session import get_db

__all__ = [
    "OPTIONAL_BEARER_AUTH",
    "CurrentUser",
    "bearer_scheme",
    "get_current_user",
    "get_db",
    "require_roles",
]

log = get_logger(__name__)

# auto_error MUST stay False: with True, FastAPI rejects a request without a
# token before get_current_user runs, which would kill the development bypass
# below. get_current_user decides what a missing token means (mock user vs 401).
bearer_scheme = HTTPBearer(
    scheme_name="BearerAuth",
    bearerFormat="JWT",
    description="JWT access token. Dán chuỗi token, không kèm tiền tố Bearer.",
    auto_error=False,
)

# For endpoints that work without a token but accept one: documents an
# *optional* BearerAuth requirement (`{}` = anonymous allowed), so Swagger's
# Authorize button still attaches the header on "Try it out".
OPTIONAL_BEARER_AUTH: dict[str, Any] = {
    "security": [{}, {"BearerAuth": []}],
}

DEV_USER_ID = "00000000-0000-0000-0000-000000000000"


@dataclass(frozen=True, slots=True)
class CurrentUser:
    user_id: str
    role: Role
    department_id: str | None = None


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    if credentials is None:
        if settings.is_development:
            # Lets the web portal be built before real login exists.
            # Guarded by APP_ENV so it can never be active in staging/production.
            log.warning("dev_auth_bypass_used", path=request.url.path)
            user = CurrentUser(user_id=DEV_USER_ID, role=Role.SYSTEM_ADMIN)
        else:
            raise _unauthorized("Missing bearer token")
    else:
        try:
            payload = decode_token(settings, credentials.credentials, expected_type="access")
        except InvalidTokenError as exc:
            raise _unauthorized("Invalid or expired token") from exc
        user = CurrentUser(
            user_id=payload.sub, role=payload.role, department_id=payload.department_id
        )

    # Read by AuditMiddleware after the response is produced.
    request.state.user_id = user.user_id
    request.state.role = user.role.value
    return user


def require_roles(*roles: Role) -> Callable[..., Awaitable[CurrentUser]]:
    """Coarse role gate. Scope checks (department, assigned patients) belong in
    the service layer, because they depend on the specific resource requested."""
    if not roles:
        raise ValueError("require_roles() needs at least one role")
    allowed = frozenset(roles)

    async def _dependency(
        user: Annotated[CurrentUser, Depends(get_current_user)],
    ) -> CurrentUser:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role for this operation",
            )
        return user

    return _dependency
