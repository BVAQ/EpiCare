from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AiSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    log_level: str = "INFO"
    redis_url: str

    # Active model version per task type. Temporary: will be read from the
    # AI_MODEL_VERSION table so a model can be rolled back without a deploy.
    ai_model_eeg_detection: str
    ai_model_dre_risk: str
    ai_model_previsit_summary: str


@lru_cache
def get_settings() -> AiSettings:
    return AiSettings()
