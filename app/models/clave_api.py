from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ClaveApi(Base):
    """Clave de acceso de un cliente (agente o integración). Solo se guarda su hash SHA-256."""

    __tablename__ = "claves_api"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente: Mapped[str] = mapped_column(String(100))
    hash: Mapped[str] = mapped_column(String(64), unique=True)
    activa: Mapped[bool] = mapped_column(Boolean, server_default=true(), default=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
