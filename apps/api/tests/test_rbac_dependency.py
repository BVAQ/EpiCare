from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from epicare_api.api.deps import CurrentUser, require_roles
from epicare_api.core.config import AppEnv, Settings
from epicare_api.core.roles import Role
from epicare_api.main import create_app


def _app_with_protected_route(settings: Settings) -> FastAPI:
    app = create_app(settings)

    @app.get("/_test/neuro-only")
    async def neuro_only(
        user: Annotated[CurrentUser, Depends(require_roles(Role.NEUROLOGIST))],
    ) -> dict[str, str]:
        return {"user_id": user.user_id, "role": user.role.value}

    return app


async def _get(app: FastAPI, headers: dict[str, str] | None = None) -> tuple[int, dict]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/_test/neuro-only", headers=headers or {})
    return resp.status_code, resp.json()


async def test_allows_matching_role(settings: Settings, token_for) -> None:
    app = _app_with_protected_route(settings)
    status, body = await _get(app, {"Authorization": f"Bearer {token_for(Role.NEUROLOGIST)}"})
    assert status == 200
    assert body == {"user_id": "u-1", "role": "NEUROLOGIST"}


@pytest.mark.parametrize("role", [r for r in Role if r is not Role.NEUROLOGIST])
async def test_rejects_other_roles_with_403(settings: Settings, token_for, role: Role) -> None:
    app = _app_with_protected_route(settings)
    status, body = await _get(app, {"Authorization": f"Bearer {token_for(role)}"})
    assert status == 403
    assert body["error"]["code"] == "forbidden"


async def test_missing_token_is_401_outside_development(settings: Settings) -> None:
    app = _app_with_protected_route(settings)
    status, body = await _get(app)
    assert status == 401
    assert body["error"]["code"] == "unauthorized"


async def test_invalid_token_is_401(settings: Settings) -> None:
    app = _app_with_protected_route(settings)
    status, _ = await _get(app, {"Authorization": "Bearer not-a-jwt"})
    assert status == 401


async def test_dev_bypass_yields_system_admin(settings: Settings) -> None:
    dev = settings.model_copy(update={"app_env": AppEnv.DEVELOPMENT})
    app = _app_with_protected_route(dev)
    # The fake dev user is SYSTEM_ADMIN, so a NEUROLOGIST-only route still refuses it.
    status, _ = await _get(app)
    assert status == 403


def test_require_roles_needs_at_least_one_role() -> None:
    with pytest.raises(ValueError):
        require_roles()
