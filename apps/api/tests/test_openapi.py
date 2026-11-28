import re
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from epicare_api.core.config import AppEnv, Settings
from epicare_api.main import create_app

EXPECTED_TAGS = [
    "identity",
    "patient",
    "medication",
    "care-orders",
    "messaging",
    "eeg-ai",
    "admin",
    "system",
]
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
ERROR_REF = "#/components/schemas/ErrorResponse"


def _app_for(settings: Settings, env: AppEnv) -> FastAPI:
    # A separate app instance per env: settings are injected, the process
    # environment and the shared `app` stay untouched.
    return create_app(settings.model_copy(update={"app_env": env}))


async def _get(app: FastAPI, path: str) -> int:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        return (await ac.get(path)).status_code


@pytest.fixture(scope="module")
def schema(settings: Settings) -> dict[str, Any]:
    return _app_for(settings, AppEnv.DEVELOPMENT).openapi()


def _operations(schema: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    return [
        (path, method, op)
        for path, item in schema["paths"].items()
        for method, op in item.items()
        if method in HTTP_METHODS
    ]


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
async def test_docs_enabled_in_development(settings: Settings, path: str) -> None:
    assert await _get(_app_for(settings, AppEnv.DEVELOPMENT), path) == 200


@pytest.mark.parametrize("env", [AppEnv.STAGING, AppEnv.TEST])
async def test_docs_enabled_outside_production(settings: Settings, env: AppEnv) -> None:
    assert await _get(_app_for(settings, env), "/docs") == 200


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
async def test_docs_disabled_in_production(settings: Settings, path: str) -> None:
    assert await _get(_app_for(settings, AppEnv.PRODUCTION), path) == 404


def test_bearer_security_scheme_declared(schema: dict[str, Any]) -> None:
    scheme = schema["components"]["securitySchemes"]["BearerAuth"]
    assert scheme["type"] == "http"
    assert scheme["scheme"] == "bearer"


def test_some_operation_lets_swagger_send_the_token(schema: dict[str, Any]) -> None:
    # Without at least one operation referencing BearerAuth, "Try it out"
    # never attaches the Authorization header.
    assert any({"BearerAuth": []} in op.get("security", []) for _, _, op in _operations(schema))


def test_tags_complete_and_ordered(schema: dict[str, Any]) -> None:
    assert [t["name"] for t in schema["tags"]] == EXPECTED_TAGS
    assert all(t.get("description") for t in schema["tags"])


def test_every_operation_uses_a_declared_tag(schema: dict[str, Any]) -> None:
    for path, method, op in _operations(schema):
        assert set(op["tags"]) <= set(EXPECTED_TAGS), f"{method.upper()} {path}"


def test_operation_ids_unique_and_snake_case(schema: dict[str, Any]) -> None:
    ids = [op["operationId"] for _, _, op in _operations(schema)]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"^[a-z0-9_]+$", i) for i in ids), ids
    assert "system_get_health" in ids


@pytest.mark.parametrize("status", ["401", "422"])
def test_every_operation_documents_error_envelope(schema: dict[str, Any], status: str) -> None:
    for path, method, op in _operations(schema):
        response = op["responses"].get(status)
        assert response, f"{method.upper()} {path} lacks {status}"
        content = response["content"]["application/json"]
        assert content["schema"]["$ref"] == ERROR_REF
        assert content["example"]["error"]["code"]


def test_route_specific_responses_are_merged_not_replaced(schema: dict[str, Any]) -> None:
    responses = schema["paths"]["/readyz"]["get"]["responses"]
    assert {"200", "401", "422", "500", "503"} <= responses.keys()


def test_servers_declared(schema: dict[str, Any]) -> None:
    assert schema["servers"][0]["url"] == "http://localhost:8000"
    assert len(schema["servers"]) >= 2
