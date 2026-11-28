"""Same pattern as epicare_api.jobs.tasks.run_idempotent, duplicated on purpose:
the two services share no code package so they can be deployed independently."""

import json
from collections.abc import Awaitable, Callable
from typing import Any

from redis.asyncio import Redis

from epicare_ai.logging import get_logger

log = get_logger(__name__)

IDEMPOTENCY_TTL_S = 24 * 60 * 60
_IN_PROGRESS = "__in_progress__"

JobResult = dict[str, Any]


async def run_idempotent(
    redis: Redis,
    *,
    task_name: str,
    idempotency_key: str,
    work: Callable[[], Awaitable[JobResult]],
) -> JobResult:
    key = f"epicare:idem:ai:{task_name}:{idempotency_key}"
    if not await redis.set(key, _IN_PROGRESS, nx=True, ex=IDEMPOTENCY_TTL_S):
        previous = await redis.get(key)
        if previous is not None and previous != _IN_PROGRESS.encode():
            log.info("ai_job_skipped_duplicate", task=task_name, idempotency_key=idempotency_key)
            cached: JobResult = json.loads(previous)
            return cached
        log.info("ai_job_skipped_in_progress", task=task_name, idempotency_key=idempotency_key)
        return {"status": "in_progress", "idempotency_key": idempotency_key}

    try:
        result = await work()
    except Exception:
        await redis.delete(key)  # let arq's retry actually run the job again
        raise
    await redis.set(key, json.dumps(result), ex=IDEMPOTENCY_TTL_S)
    return result
