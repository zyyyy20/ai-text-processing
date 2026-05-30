from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    deepseek_api_key: str = Field(default="", validation_alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com", validation_alias="DEEPSEEK_BASE_URL"
    )
    deepseek_model: str = Field(default="deepseek-chat", validation_alias="DEEPSEEK_MODEL")
    database_url: str = Field(
        default="postgresql+psycopg://ai_app:ai_app@postgres:5432/ai_app",
        validation_alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://redis:6379/0", validation_alias="REDIS_URL")
    celery_broker_url: str = Field(
        default="redis://redis:6379/1", validation_alias="CELERY_BROKER_URL"
    )
    celery_result_backend: str = Field(
        default="redis://redis:6379/2", validation_alias="CELERY_RESULT_BACKEND"
    )
    task_timeout_seconds: int = Field(default=120, validation_alias="TASK_TIMEOUT_SECONDS")
    ai_app_api_base_url: str = Field(
        default="http://localhost:8000", validation_alias="AI_APP_API_BASE_URL"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
