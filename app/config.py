from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno. Los valores por defecto son los de Compose."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://entorno:entorno@localhost:5432/entorno"
    redis_url: str = "redis://localhost:6379/0"
