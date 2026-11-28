from fastapi import APIRouter

from epicare_api.api.v1 import health, meta
from epicare_api.schemas.common import COMMON_ERROR_RESPONSES

# Every versioned business router is included here; main.py stays untouched
# when new modules are added.
api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(meta.router)

# Root router: the only one main.py mounts. COMMON_ERROR_RESPONSES lives here
# so every endpoint (probes included) documents the shared error envelope.
api_router = APIRouter(responses=COMMON_ERROR_RESPONSES)
api_router.include_router(health.router)
api_router.include_router(api_v1_router)
