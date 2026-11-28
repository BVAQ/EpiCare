"""arq worker entrypoint: `arq epicare_ai.worker.WorkerSettings`.

Runs as its own process/container, consuming only the AI queue, so model
inference can never block an API request and can be scaled (or moved to GPU
nodes) independently.

Enqueue from the API with:
    await redis.enqueue_job("detect_seizure_segments", _queue_name=AI_QUEUE_NAME,
                            _job_id=idempotency_key, idempotency_key=..., ...)
"""

from typing import Any, ClassVar

from arq.connections import RedisSettings
from arq.typing import WorkerCoroutine

from epicare_ai.core.config import get_settings
from epicare_ai.logging import configure_logging, get_logger
from epicare_ai.registry import ModelRegistry
from epicare_ai.tasks.dre_risk import score_dre_risk
from epicare_ai.tasks.eeg_detection import detect_seizure_segments
from epicare_ai.tasks.previsit_summary import build_previsit_summary

AI_QUEUE_NAME = "epicare:queue:ai"

log = get_logger(__name__)


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    # Loaded once per process: real models are expensive to load.
    ctx["registry"] = ModelRegistry(settings)
    log.info("ai_worker_started", queue=AI_QUEUE_NAME)


async def shutdown(ctx: dict[str, Any]) -> None:
    log.info("ai_worker_stopped")


class WorkerSettings:
    functions: ClassVar[list[WorkerCoroutine]] = [
        detect_seizure_segments,
        score_dre_risk,
        build_previsit_summary,
    ]
    queue_name = AI_QUEUE_NAME
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    on_startup = startup
    on_shutdown = shutdown
    # Inference on a large EDF can take minutes; retries are safe (idempotent).
    job_timeout = 15 * 60
    max_tries = 3
    # Keep results long enough for the API to collect them after a restart.
    keep_result = 24 * 60 * 60
