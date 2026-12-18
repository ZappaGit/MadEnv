from datetime import datetime

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import DateTime, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Equipamiento(Base):
    __tablename__ = "equipamientos"
    # Índice GIST declarado aquí y creado en la migración; spatial_index=False evita duplicarlo.
    __table_args__ = (Index("ix_equipamientos_geom", "geom", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria: Mapped[str] = mapped_column(String(64), index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    geom: Mapped[WKBElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False)
    )
    fuente: Mapped[str] = mapped_column(String(255))
    licencia: Mapped[str] = mapped_column(String(255))
    descargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
