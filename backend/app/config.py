"""
app/config.py - Centralized Application Configuration

PURPOSE:
    Loads and validates all environment variables using Pydantic Settings.
    Provides a single `settings` object used across the entire app.

HOW TO USE:
    from app.config import settings
    print(settings.openai_api_key)

CUSTOMIZATION:
    Add new settings here and expose them via the `Settings` class.
    Pydantic will validate types and raise errors on startup if anything is wrong.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    """
    Application-wide settings loaded from environment variables or .env file.
    All fields are type-validated by Pydantic at startup.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_name: str = "Resume & Cover Letter Builder"
    app_env: str = "development"
    secret_key: str = "change-this-secret"
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    # AI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    # Database
    database_url: str = "sqlite+aiosqlite:///./resume_builder.db"

    # File handling
    upload_dir: str = "uploads"
    output_dir: str = "generated"
    max_upload_size_mb: int = 10

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated allowed origins into a list."""
        return [o.strip() for o in self.allowed_origins.split(",")]

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def output_path(self) -> Path:
        p = Path(self.output_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache()
def get_settings() -> Settings:
    """
    Returns a cached singleton Settings instance.
    Use this in FastAPI dependency injection:
        settings: Settings = Depends(get_settings)
    """
    return Settings()


# Module-level shortcut for non-DI usage
settings = get_settings()
