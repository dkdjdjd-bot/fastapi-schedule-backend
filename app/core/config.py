"""Application-level settings loaded from environment variables / .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration object.

    Values are read (in priority order) from:
      1. Real environment variables
      2. A `.env` file in the working directory
      3. The field defaults below
    """

    # ------------------------------------------------------------------ #
    # API metadata
    # ------------------------------------------------------------------ #
    APP_NAME: str = "Schedule Management API"
    APP_VERSION: str = "2.0.0"
    APP_DESCRIPTION: str = (
        "A CRUD backend service for managing schedule items. "
        "Built with FastAPI + SQLModel + SQLite."
    )

    # ------------------------------------------------------------------ #
    # Database
    # ------------------------------------------------------------------ #
    DATABASE_URL: str = "sqlite:///./app.db"
    # Set to True to echo every SQL statement – useful during development.
    DATABASE_ECHO: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",          # load from .env when present
        env_file_encoding="utf-8",
        case_sensitive=False,     # DATABASE_URL == database_url
        extra="ignore",           # silently ignore unknown env vars
    )


# Single shared instance imported everywhere else.
settings = Settings()
