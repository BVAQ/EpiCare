"""Background tasks for the API's own arq worker.

TEMPLATE FOR EVERY FUTURE JOB: copy `example_task`. Each job
  1. takes keyword-only args, including a caller-supplied `idempotency_key`
     (e.g. f"pacs-ingest:{study_uid}") so retries and duplicate enqueues are
     harmless,
  2. claims the key with Redis SET NX before doing any work,
  3. stores its JSON result under that key so a duplicate returns the
     previous result instead of redoing side effects.
arq retries on failure and enqueue can race, so "at-least-once" delivery is
the reality; idempotency is what turns it into "effectively once".
"""

import json
from collections.abc import Awaitable, Callable
from typing import Any

from redis.asyncio import Redis

from epicare_api.core.logging import get_logger

log = get_logger(__name__)

IDEMPOTENCY_TTL_S = 24 * 60 * 60
_IN_PROGRESS = "__in_progress__"

JobResult = dict[str, Any]


def _idem_key(task_name: str, idempotency_key: str) -> str:
    return f"epicare:idem:{task_name}:{idempotency_key}"


async def run_idempotent(
    redis: Redis,
    *,
    task_name: str,
    idempotency_key: str,
    work: Callable[[], Awaitable[JobResult]],
) -> JobResult:
    key = _idem_key(task_name, idempotency_key)
    claimed = await redis.set(key, _IN_PROGRESS, nx=True, ex=IDEMPOTENCY_TTL_S)
    if not claimed:
        previous = await redis.get(key)
        if previous is not None and previous != _IN_PROGRESS.encode():
            log.info("job_skipped_duplicate", task=task_name, idempotency_key=idempotency_key)
            cached: JobResult = json.loads(previous)
            return cached
        # Another worker is running it right now; don't double-execute.
        log.info("job_skipped_in_progress", task=task_name, idempotency_key=idempotency_key)
        return {"status": "in_progress", "idempotency_key": idempotency_key}

    try:
        result = await work()
    except Exception:
        # Release the claim so arq's retry can actually re-run the job.
        await redis.delete(key)
        raise
    await redis.set(key, json.dumps(result), ex=IDEMPOTENCY_TTL_S)
    return result


async def example_task(
    ctx: dict[str, Any], *, idempotency_key: str, payload: dict[str, Any]
) -> JobResult:
    """No-op job that echoes its payload. Exists to prove the pipeline end to end."""

    async def work() -> JobResult:
        log.info("example_task_running", idempotency_key=idempotency_key)
        return {"status": "done", "echo": payload}

    redis: Redis = ctx["redis"]
    return await run_idempotent(
        redis, task_name="example_task", idempotency_key=idempotency_key, work=work
    )
