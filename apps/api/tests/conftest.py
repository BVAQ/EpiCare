"""Test fixtures.

Integration tests run against real Postgres + Redis: locally the compose
stack (`make up`), in CI the GitHub Actions service containers. A dedicated
`epicare_test` database (created by infra/init-db) keeps dev data untouched.
"""

import argparse
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from epicare_api.core.config import AppEnv, Settings
from epicare_api.core.roles import Role
from epicare_api.core.security import create_access_token
from epicare_api.main import create_app

API_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def settings() -> Settings:
    base = Settings()
    db_url = base.test_database_url or base.database_url
    # APP_ENV=test disables the dev auth bypass, so auth behaves like production.
    return base.model_copy(
        update={"app_env": AppEnv.TEST, "database_url": db_url, "storage_backend": "memory"}
    )


@pytest.fixture(scope="session")
def migrated_db(settings: Settings) -> Iterator[None]:
    # Sync fixture on purpose: alembic's env.py calls asyncio.run(), which
    # can't be nested inside pytest-asyncio's running loop.
    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    cfg.cmd_opts = argparse.Namespace(x=[f"dburl={settings.database_url.get_secret_value()}"])
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(scope="session")
async def app(settings: Settings, migrated_db: None) -> AsyncIterator[FastAPI]:
    application = create_app(settings)
    # httpx's ASGITransport doesn't run lifespan events; drive them explicitly.
    async with application.router.lifespan_context(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def token_for(settings: Settings):
    def _make(role: Role, user_id: str = "u-1", department_id: str | None = "dept-neuro") -> str:
        return create_access_token(
            settings, subject=user_id, role=role, department_id=department_id
        )

    return _make
