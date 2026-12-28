from datetime import datetime

from geoalchemy2 import Geography, WKBElement
from sqlalchemy import DateTime, Index, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Equipamiento(Base):
    __tablename__ = "equipamientos"
    __table_args__ = (Index("ix_equipamientos_geom", "geom", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria: Mapped[str] = mapped_column(Text)
    nombre: Mapped[str] = mapped_column(Text)
    # El índice se declara arriba; spatial_index=False evita que GeoAlchemy2 cree otro.
    geom: Mapped[WKBElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False)
    )
    fuente: Mapped[str] = mapped_column(Text)
    licencia: Mapped[str] = mapped_column(Text)
    descargado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
