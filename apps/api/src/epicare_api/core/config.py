from enum import StrEnum
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Single source of runtime configuration.

    Secrets deliberately have no defaults: a missing secret must fail at
    startup instead of silently running with a well-known value.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- app
    app_env: AppEnv = AppEnv.DEVELOPMENT
    log_level: str = "INFO"
    git_commit_sha: str = "unknown"
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # --- data stores
    database_url: SecretStr
    redis_url: str
    # Only read by the test suite; keeps pytest away from the dev database.
    test_database_url: SecretStr | None = None

    # --- auth
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 7

    # --- object storage
    s3_endpoint: str
    s3_access_key: SecretStr
    s3_secret_key: SecretStr
    s3_secure: bool = False
    s3_region: str = "us-east-1"
    s3_bucket_eeg: str
    s3_bucket_media: str

    # --- integration backends; swapped by config so call sites never change
    storage_backend: Literal["minio", "memory"] = "minio"
    pacs_backend: Literal["fake"] = "fake"
    his_backend: Literal["fake"] = "fake"

    # --- OpenAPI `servers` entries (not secrets; shown in Swagger's server picker).
    # They end up in the committed openapi.json, so changing them locally shows
    # up as drift in CI. Override only in deployed environments.
    openapi_local_url: str = "http://localhost:8000"
    openapi_staging_url: str = "https://staging-api.epicare.invalid"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        # Comma-separated is friendlier in .env files than a JSON array.
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def is_development(self) -> bool:
        return self.app_env is AppEnv.DEVELOPMENT

    @property
    def api_docs_enabled(self) -> bool:
        return self.app_env is not AppEnv.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    return Settings()
