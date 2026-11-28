from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from epicare_api import __version__
from epicare_api.api.deps import OPTIONAL_BEARER_AUTH
from epicare_api.core.config import AppEnv, Settings, get_settings
from epicare_api.core.roles import Role

router = APIRouter(prefix="/meta", tags=["system"])


class MetaResponse(BaseModel):
    name: str = "epicare-api"
    version: str
    env: AppEnv
    commit_sha: str
    # Exposed so generated client types carry the role enum from the backend.
    roles: list[Role]


@router.get(
    "",
    response_model=MetaResponse,
    summary="Build and runtime metadata",
    # Public, but accepts a token: the one place to try Swagger's Authorize flow
    # until real protected endpoints exist (those get a *required* BearerAuth
    # requirement automatically through get_current_user).
    openapi_extra=OPTIONAL_BEARER_AUTH,
)
async def get_meta(settings: Annotated[Settings, Depends(get_settings)]) -> MetaResponse:
    return MetaResponse(
        version=__version__,
        env=settings.app_env,
        commit_sha=settings.git_commit_sha,
        roles=list(Role),
    )
