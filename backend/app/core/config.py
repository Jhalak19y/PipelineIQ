"""
Core configuration for PipelineIQ.

Uses pydantic-settings so config can be overridden via environment
variables or a .env file without touching code — standard practice
for anything meant to run in more than one environment (dev/prod).
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_NAME: str = "PipelineIQ"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./pipelineiq.db"

    # File storage
    UPLOAD_DIR: str = "./storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 200
    ALLOWED_EXTENSIONS: set[str] = {".csv", ".xlsx", ".xls", ".json", ".parquet"}

    # Data quality thresholds
    QUALITY_SCORE_WARNING_THRESHOLD: float = 80.0
    QUALITY_SCORE_CRITICAL_THRESHOLD: float = 60.0
    DUPLICATE_FUZZY_MATCH_THRESHOLD: float = 90.0

    # AI engine (mock mode until a real API key is supplied)
    OPENAI_API_KEY: str | None = None
    AI_MOCK_MODE: bool = True


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — avoids re-reading .env on every call."""
    return Settings()


settings = get_settings()
