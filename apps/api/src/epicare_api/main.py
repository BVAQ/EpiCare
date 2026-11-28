from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from arq.connections import ArqRedis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from epicare_api import __version__
from epicare_api.api.openapi import (
    OPENAPI_TAGS,
    generate_operation_id,
    register_security_schemes,
)
from epicare_api.api.router import api_router
from epicare_api.core.audit import AuditMiddleware
from epicare_api.core.config import Settings, get_settings
from epicare_api.core.errors import register_exception_handlers
from epicare_api.core.logging import (
    REQUEST_ID_HEADER,
    RequestContextMiddleware,
    configure_logging,
    get_logger,
)
from epicare_api.db.session import create_engine, create_sessionmaker
from epicare_api.integrations.his import build_his_client
from epicare_api.integrations.pacs import build_pacs_client
from epicare_api.integrations.storage import build_object_storage

log = get_logger(__name__)

DESCRIPTION = """
API **nội bộ** của EpiCare, nền tảng theo dõi động kinh nhi khoa theo chiều dọc
(cổng bệnh viện và ứng dụng cho phụ huynh).

> ⚠️ **Mọi output AI** (đoạn co giật trên EEG, chỉ số nguy cơ DRE, tóm tắt trước khám)
> **đều ở trạng thái `PENDING` chờ bác sĩ duyệt**; chúng không phải kết luận lâm sàng.

* Xác thực: bấm **Authorize**, dán JWT access token (không kèm tiền tố `Bearer`).
* Mọi lỗi dùng một dạng: `{"error": {code, message, request_id, details}}`.
* Mọi response có header `X-Request-ID`; gửi UUID của bạn để đối chiếu log.
"""


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    # Connections are created lazily, so startup succeeds even if Postgres or
    # Redis is still booting; /readyz reports that instead of a crash loop.
    app.state.engine = create_engine(settings)
    app.state.sessionmaker = create_sessionmaker(app.state.engine)
    # ArqRedis is a redis.asyncio.Redis subclass: one pool for cache, ping and enqueue.
    app.state.redis = ArqRedis.from_url(settings.redis_url)
    app.state.storage = build_object_storage(settings)
    app.state.pacs = build_pacs_client(settings)
    app.state.his = build_his_client(settings)
    log.info("api_started", env=settings.app_env.value, version=__version__)
    try:
        yield
    finally:
        await app.state.redis.aclose()
        await app.state.engine.dispose()
        log.info("api_stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    # Medical system: publishing the API map in production only widens the
    # attack surface (endpoint inventory, schemas, auth scheme), and no
    # legitimate production client needs it. Docs stay on everywhere else.
    docs_on = settings.api_docs_enabled

    app = FastAPI(
        title="EpiCare API",
        version=__version__,
        description=DESCRIPTION,
        contact={"name": "EpiCare engineering team"},
        license_info={"name": "Proprietary. Internal use only"},
        openapi_tags=OPENAPI_TAGS,
        servers=[
            {"url": settings.openapi_local_url, "description": "Local (docker compose)"},
            {"url": settings.openapi_staging_url, "description": "Staging"},
        ],
        generate_unique_id_function=generate_operation_id,
        docs_url="/docs" if docs_on else None,
        redoc_url="/redoc" if docs_on else None,
        openapi_url="/openapi.json" if docs_on else None,
        swagger_ui_parameters={"persistAuthorization": True, "displayRequestDuration": True},
        lifespan=lifespan,
    )
    register_security_schemes(app)

    # Lifespan reads settings from here, so tests can inject their own.
    app.state.settings = settings
    app.dependency_overrides[get_settings] = lambda: settings
    register_exception_handlers(app)

    # Starlette runs the LAST added middleware FIRST. Order (outer -> inner):
    # RequestContext (binds request_id) -> CORS -> Audit -> routes.
    app.add_middleware(AuditMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[REQUEST_ID_HEADER],
    )
    app.add_middleware(RequestContextMiddleware)

    app.include_router(api_router)
    return app


app = create_app()
