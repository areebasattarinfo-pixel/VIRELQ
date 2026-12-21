
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "VIRELQ"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    site_id: str = "FACTORY_01"

    database_url: str

    rabbitmq_url: str
    redis_url: str

    open_meteo_latitude: float = 31.5204
    open_meteo_longitude: float = 74.3587
    timezone: str = "Asia/Karachi"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
