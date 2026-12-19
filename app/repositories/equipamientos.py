from dataclasses import dataclass
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento

SRID_WGS84 = 4326


@dataclass(frozen=True)
class EquipamientoCercano:
    id: int
    categoria: str
    nombre: str
    distancia_m: float
    fuente: str
    licencia: str
    descargado_en: datetime


def buscar_en_radio(
    session: Session,
    lat: float,
    lon: float,
    radio_m: float,
    categoria: str | None = None,
) -> list[EquipamientoCercano]:
    """Equipamientos a `radio_m` metros o menos, en línea recta, ordenados por distancia.

    Si `categoria` es None se devuelven todas las categorías. ST_DWithin sobre geography usa
    el índice GIST y es inclusivo. Las distancias son metros.
    """
    punto = cast(func.ST_SetSRID(func.ST_MakePoint(lon, lat), SRID_WGS84), Geography)
    distancia = func.ST_Distance(Equipamiento.geom, punto)
    consulta = (
        select(
            Equipamiento.id,
            Equipamiento.categoria,
            Equipamiento.nombre,
            Equipamiento.fuente,
            Equipamiento.licencia,
            Equipamiento.descargado_en,
            distancia.label("distancia_m"),
        )
        .where(func.ST_DWithin(Equipamiento.geom, punto, radio_m))
        .order_by(distancia, Equipamiento.id)
    )
    if categoria is not None:
        consulta = consulta.where(Equipamiento.categoria == categoria)
    filas = session.execute(consulta).all()
    return [
        EquipamientoCercano(
            id=fila.id,
            categoria=fila.categoria,
            nombre=fila.nombre,
            distancia_m=fila.distancia_m,
            fuente=fila.fuente,
            licencia=fila.licencia,
            descargado_en=fila.descargado_en,
        )
        for fila in filas
    ]
