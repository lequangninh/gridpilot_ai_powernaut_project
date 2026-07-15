from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://gridpilot:gridpilot@localhost:5432/gridpilot"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""
    simulator_tick_seconds: int = 5
    device_degraded_missed_intervals: int = 3
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
