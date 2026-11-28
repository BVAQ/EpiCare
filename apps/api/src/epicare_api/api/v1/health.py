import asyncio
from collections.abc import Coroutine
from typing import Any, Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from epicare_api.core.logging import get_logger

router = APIRouter(tags=["system"])
log = get_logger(__name__)

# A readiness probe that hangs is worse than one that fails: the orchestrator
# needs an answer within its own timeout.
_CHECK_TIMEOUT_S = 2.0

ComponentStatus = Literal["ok", "error"]


class LivenessResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadinessResponse(BaseModel):
    status: ComponentStatus
    components: dict[str, ComponentStatus]


@router.get("/healthz", response_model=LivenessResponse, summary="Liveness probe")
async def get_health() -> LivenessResponse:
    # Deliberately touches no dependency: a DB outage must not get the
    # process restarted, only taken out of rotation (that's /readyz's job).
    return LivenessResponse()


async def _check_postgres(engine: AsyncEngine) -> ComponentStatus:
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    return "ok"


async def _check_redis(redis: Redis) -> ComponentStatus:
    await redis.ping()
    return "ok"


async def _guarded(name: str, check: Coroutine[Any, Any, ComponentStatus]) -> ComponentStatus:
    try:
        return await asyncio.wait_for(check, timeout=_CHECK_TIMEOUT_S)
    except Exception as exc:
        log.warning("readiness_check_failed", component=name, error=repr(exc))
        return "error"


@router.get(
    "/readyz",
    response_model=ReadinessResponse,
    summary="Readiness probe (Postgres + Redis)",
    # Merged on top of the router-level COMMON_ERROR_RESPONSES, not replacing them.
    responses={
        503: {"model": ReadinessResponse, "description": "Postgres hoặc Redis chưa sẵn sàng."}
    },
)
async def get_readiness(request: Request, response: Response) -> ReadinessResponse:
    pg, rd = await asyncio.gather(
        _guarded("postgres", _check_postgres(request.app.state.engine)),
        _guarded("redis", _check_redis(request.app.state.redis)),
    )
    components: dict[str, ComponentStatus] = {"postgres": pg, "redis": rd}
    ok = all(v == "ok" for v in components.values())
    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(status="ok" if ok else "error", components=components)
