from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

URL_BASE_DATOS_LOCAL = "postgresql+psycopg://entorno:entorno@localhost:5432/entorno"
URL_REDIS_LOCAL = "redis://localhost:6379/0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = URL_BASE_DATOS_LOCAL
    redis_url: str = URL_REDIS_LOCAL
    # Peticiones por clave de API y ventana fija en segundos (ADR 0009).
    limite_peticiones: int = 60
    ventana_limite_s: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
