"""Centralized application settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    database_url: str = "sqlite:///database/tesis.db"
    app_name: str = "DataGob Score"
    primary_color: str = "#0B3C6F"
    secondary_color: str = "#1976D2"
    background_color: str = "#F5F9FF"
    admin_access_code: str = "cambia-este-codigo"
    public_base_url: str = "http://localhost:8501"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
