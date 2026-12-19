from datetime import datetime

from sqlalchemy import DateTime, Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GeocodeCache(Base):
    """Resultado de geocodificar una dirección normalizada. Solo se guardan los aciertos."""

    __tablename__ = "geocode_cache"

    clave: Mapped[str] = mapped_column(String(512), primary_key=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    direccion: Mapped[str] = mapped_column(String(255))
    id_cartociudad: Mapped[str] = mapped_column(String(64))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
