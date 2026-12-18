from dataclasses import dataclass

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


def buscar_en_radio(
    session: Session, lat: float, lon: float, radio_m: float, categoria: str
) -> list[EquipamientoCercano]:
    """Equipamientos de una categoría a `radio_m` metros o menos, en línea recta, por distancia.

    ST_DWithin sobre geography usa el índice GIST y es inclusivo. Las distancias son metros.
    """
    punto = cast(func.ST_SetSRID(func.ST_MakePoint(lon, lat), SRID_WGS84), Geography)
    distancia = func.ST_Distance(Equipamiento.geom, punto)
    consulta = (
        select(
            Equipamiento.id,
            Equipamiento.categoria,
            Equipamiento.nombre,
            distancia.label("distancia_m"),
        )
        .where(Equipamiento.categoria == categoria)
        .where(func.ST_DWithin(Equipamiento.geom, punto, radio_m))
        .order_by(distancia, Equipamiento.id)
    )
    filas = session.execute(consulta).all()
    return [
        EquipamientoCercano(
            id=fila.id,
            categoria=fila.categoria,
            nombre=fila.nombre,
            distancia_m=fila.distancia_m,
        )
        for fila in filas
    ]
