from dataclasses import dataclass
from datetime import datetime

from geoalchemy2 import WKTElement
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento
from app.services.capas import CapaFuente
from app.services.normalizer import EquipamientoNormalizado, normalizar_feed

SRID_WGS84 = 4326


@dataclass(frozen=True)
class ResumenImportacion:
    procesados: int
    descartados: dict[str, int]


def importar_contenido(
    session: Session,
    contenido: bytes,
    capa: CapaFuente,
    descargado_en: datetime,
) -> ResumenImportacion:
    """Normaliza un feed descargado y lo importa; devuelve también lo descartado por motivo."""
    normalizado = normalizar_feed(contenido)
    importar(session, normalizado.equipamientos, capa.fuente, capa.licencia, descargado_en)
    return ResumenImportacion(
        procesados=len(normalizado.equipamientos),
        descartados=normalizado.descartados,
    )


def importar(
    session: Session,
    equipamientos: list[EquipamientoNormalizado],
    fuente: str,
    licencia: str,
    descargado_en: datetime,
) -> ResumenImportacion:
    """Inserta o actualiza por (fuente, id_externo). Reimportar la misma carga es idempotente.

    La lista debe venir sin duplicados (lo garantiza normalizar_feed); Postgres rechaza dos
    filas con la misma clave dentro de una sola sentencia.
    """
    if not equipamientos:
        return ResumenImportacion(procesados=0, descartados={})
    filas = [
        {
            "categoria": equipamiento.categoria,
            "nombre": equipamiento.nombre,
            "id_externo": equipamiento.id_externo,
            "geom": WKTElement(f"POINT({equipamiento.lon} {equipamiento.lat})", SRID_WGS84),
            "fuente": fuente,
            "licencia": licencia,
            "descargado_en": descargado_en,
        }
        for equipamiento in equipamientos
    ]
    sentencia = insert(Equipamiento).values(filas)
    sentencia = sentencia.on_conflict_do_update(
        index_elements=["fuente", "id_externo"],
        set_={
            "categoria": sentencia.excluded.categoria,
            "nombre": sentencia.excluded.nombre,
            "geom": sentencia.excluded.geom,
            "licencia": sentencia.excluded.licencia,
            "descargado_en": sentencia.excluded.descargado_en,
        },
    )
    session.execute(sentencia)
    return ResumenImportacion(procesados=len(equipamientos), descartados={})
