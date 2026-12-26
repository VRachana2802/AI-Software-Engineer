"""
Application configuration.

Centralizes all environment-driven settings using pydantic-settings so that
config is validated once at process start rather than scattered os.getenv()
calls throughout the codebase.
"""
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App metadata ---
    APP_NAME: str = "Autonomous Coding Agent"
    APP_ENV: str = "development"  # development | staging | production
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api"

    # --- Security / Auth ---
    SECRET_KEY: str = Field(
        default="dev-secret-key-change-me-in-production",
        description="Used to sign JWT access/refresh tokens.",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Database ---
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./autonomous_agent.db",
        description="SQLAlchemy async connection string.",
    )

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --- External services ---
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key for LLM calls.")
    OPENAI_MODEL: str = "gpt-4.1"
    GITHUB_TOKEN: str = Field(default="", description="Optional GitHub PAT for private repo cloning.")

    # --- Repository storage ---
    REPO_CLONE_DIR: str = "./data/repos"
    MAX_REPO_SIZE_MB: int = 500

    # --- Search index (RAG) ---
    EMBEDDING_MODEL: str = "text-embedding-3-small"  # used when OPENAI_API_KEY is set
    INDEX_DIR: str = "./data/indexes"
    MAX_INDEX_FILE_KB: int = 512  # larger files are skipped
    MAX_INDEX_CHUNKS: int = 20000

    # --- Logging ---
    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once per process)."""
    return Settings()


settings = get_settings()
