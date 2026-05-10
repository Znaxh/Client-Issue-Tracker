from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    env: str = Field(default="local")
    log_level: str = Field(default="INFO")

    database_url: str = Field(default="postgresql+psycopg://app:app@localhost:5432/issue_tracker")
    test_database_url: str = Field(
        default="postgresql+psycopg://app:app@localhost:5433/issue_tracker_test"
    )

    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_base_url: str = Field(default="http://localhost:8000")

    dashboard_port: int = Field(default=8501)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
