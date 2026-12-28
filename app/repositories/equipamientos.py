from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.models import Equipamiento
from app.services.proximity import Cercano, validar_radio


def buscar_en_radio(
    sesion: Session,
    lat: float,
    lon: float,
    radio_m: float,
    categoria: str | None = None,
) -> list[Cercano[Equipamiento]]:
    """Equipamientos a `radio_m` metros o menos en línea recta, de más cerca a más lejos.

    Sin `categoria` devuelve todas.
    """
    validar_radio(radio_m)
    # ST_MakePoint recibe (x, y), es decir, (longitud, latitud).
    punto = cast(
        func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326),
        Geography(geometry_type="POINT", srid=4326),
    )
    distancia = func.ST_Distance(Equipamiento.geom, punto)
    consulta = (
        select(Equipamiento, distancia)
        .where(func.ST_DWithin(Equipamiento.geom, punto, radio_m))
        .order_by(distancia, Equipamiento.id)
    )
    if categoria is not None:
        consulta = consulta.where(Equipamiento.categoria == categoria)
    return [Cercano(equipamiento, metros) for equipamiento, metros in sesion.execute(consulta)]
