from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

URL_BASE_DATOS_LOCAL = "postgresql+psycopg://entorno:entorno@localhost:5432/entorno"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = URL_BASE_DATOS_LOCAL


@lru_cache
def get_settings() -> Settings:
    return Settings()
