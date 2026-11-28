import uuid

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from epicare_api.core.config import Settings
from epicare_api.jobs.tasks import example_task
from epicare_api.main import create_app


async def test_unhandled_error_uses_envelope_without_leaking_details(settings: Settings) -> None:
    app: FastAPI = create_app(settings)

    @app.get("/_test/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/_test/boom")

    assert resp.status_code == 500
    body = resp.json()
    assert body["error"]["code"] == "internal_error"
    assert "secret" not in resp.text
    assert body["error"]["request_id"] == resp.headers["X-Request-ID"]


async def test_invalid_client_request_id_is_replaced(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/meta", headers={"X-Request-ID": "not-a-uuid"})
    # Invalid client request ids are replaced, never echoed into logs.
    assert uuid.UUID(resp.headers["X-Request-ID"])


async def test_example_task_is_idempotent(app: FastAPI) -> None:
    ctx = {"redis": app.state.redis}
    key = f"test-{uuid.uuid4()}"
    first = await example_task(ctx, idempotency_key=key, payload={"n": 1})
    # Same key, different payload: must return the first result, not redo the work.
    second = await example_task(ctx, idempotency_key=key, payload={"n": 2})
    assert first == second == {"status": "done", "echo": {"n": 1}}
