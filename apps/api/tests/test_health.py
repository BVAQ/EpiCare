import uuid

from fastapi import FastAPI
from httpx import AsyncClient
from redis.asyncio import Redis


async def test_healthz_returns_200(client: AsyncClient) -> None:
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_readyz_returns_200_when_postgres_and_redis_ready(client: AsyncClient) -> None:
    resp = await client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"status": "ok", "components": {"postgres": "ok", "redis": "ok"}}


async def test_readyz_returns_503_when_redis_down(app: FastAPI, client: AsyncClient) -> None:
    real = app.state.redis
    # Port 1 is never a Redis server; connect fails fast.
    app.state.redis = Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.5)
    try:
        resp = await client.get("/readyz")
    finally:
        await app.state.redis.aclose()
        app.state.redis = real
    assert resp.status_code == 503
    assert resp.json()["components"] == {"postgres": "ok", "redis": "error"}


async def test_request_id_is_generated_and_echoed(client: AsyncClient) -> None:
    generated = (await client.get("/healthz")).headers["X-Request-ID"]
    assert uuid.UUID(generated)

    mine = str(uuid.uuid4())
    resp = await client.get("/healthz", headers={"X-Request-ID": mine})
    assert resp.headers["X-Request-ID"] == mine


async def test_meta_returns_version_and_env(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/meta")
    assert resp.status_code == 200
    body = resp.json()
    assert body["env"] == "test"
    assert body["version"]
    assert len(body["roles"]) == 7
