import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ENV: str = "development"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    # API Keys
    GEMINI_API_KEY: str = ""
    GOOGLE_MAPS_API_KEY: str = ""
    WEATHER_API_KEY: str = ""

    # Infrastructure
    REDIS_URL: str = "redis://localhost:6379/0"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/travel_planner"

    # Configuration loading details
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def is_dev(self) -> bool:
        return self.ENV.lower() in ("development", "dev", "local")


# Instantiate settings globally
settings = Settings()
