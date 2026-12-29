from datetime import datetime

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import DateTime, Index, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Equipamiento(Base):
    __tablename__ = "equipamientos"
    __table_args__ = (
        Index("ix_equipamientos_geom", "geom", postgresql_using="gist"),
        UniqueConstraint("capa", "id_externo", name="uq_equipamientos_capa_id_externo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    capa: Mapped[str] = mapped_column(Text)
    id_externo: Mapped[str] = mapped_column(Text)
    categoria: Mapped[str] = mapped_column(Text)
    tipo: Mapped[str | None] = mapped_column(Text)
    nombre: Mapped[str] = mapped_column(Text)
    # El índice se declara arriba; spatial_index=False evita que GeoAlchemy2 cree otro.
    geom: Mapped[WKBElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False)
    )
    fuente: Mapped[str] = mapped_column(Text)
    licencia: Mapped[str] = mapped_column(Text)
    descargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GeocodeCache(Base):
    """Direcciones ya resueltas, para no repetir llamadas a CartoCiudad."""

    __tablename__ = "geocode_cache"

    clave: Mapped[str] = mapped_column(Text, primary_key=True)
    direccion: Mapped[str] = mapped_column(Text)
    lat: Mapped[float]
    lon: Mapped[float]
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
