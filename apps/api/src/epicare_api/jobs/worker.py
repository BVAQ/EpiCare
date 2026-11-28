"""arq worker for API-side jobs (PACS ingest, HIS sync, notifications...).

Run with: `uv run arq epicare_api.jobs.worker.WorkerSettings`.
Not part of the compose stack yet because no real job exists; add an
`api-worker` service reusing the api image when the first one lands.
"""

from typing import Any, ClassVar

from arq.connections import RedisSettings
from arq.typing import WorkerCoroutine

from epicare_api.core.config import get_settings
from epicare_api.core.logging import configure_logging, get_logger
from epicare_api.jobs.tasks import example_task

# Separate from the AI worker's queue so slow model inference never delays
# operational jobs and each pool can be scaled independently.
API_QUEUE_NAME = "epicare:queue:api"

log = get_logger(__name__)


async def startup(ctx: dict[str, Any]) -> None:
    configure_logging(get_settings().log_level)
    log.info("api_worker_started", queue=API_QUEUE_NAME)


async def shutdown(ctx: dict[str, Any]) -> None:
    log.info("api_worker_stopped")


class WorkerSettings:
    functions: ClassVar[list[WorkerCoroutine]] = [example_task]
    queue_name = API_QUEUE_NAME
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    on_startup = startup
    on_shutdown = shutdown
    max_tries = 3
    job_timeout = 300
