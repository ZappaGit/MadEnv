from datetime import datetime

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import DateTime, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Equipamiento(Base):
    __tablename__ = "equipamientos"
    # Índice GIST declarado aquí y creado en la migración; spatial_index=False evita duplicarlo.
    __table_args__ = (
        Index("ix_equipamientos_geom", "geom", postgresql_using="gist"),
        # Clave de idempotencia de la importación: reimportar actualiza, no duplica.
        UniqueConstraint("fuente", "id_externo", name="uq_equipamientos_fuente_id_externo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria: Mapped[str] = mapped_column(String(64), index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    id_externo: Mapped[str] = mapped_column(String(64))
    geom: Mapped[WKBElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False)
    )
    fuente: Mapped[str] = mapped_column(String(255))
    licencia: Mapped[str] = mapped_column(String(255))
    descargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
