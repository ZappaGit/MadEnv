from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import cast, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.capas import Capa, Registro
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


# Por debajo de esta parte de lo ya guardado, la descarga se considera incompleta.
MINIMO_RESPECTO_A_LO_GUARDADO = 0.5


class ImportacionSospechosa(Exception):
    """La fuente trae muchos menos datos que la última vez: no se aplica."""


@dataclass(frozen=True)
class ResumenImportacion:
    recibidos: int
    retirados: int


def sincronizar_capa(
    sesion: Session, capa: Capa, registros: Sequence[Registro], descargado_en: datetime
) -> ResumenImportacion:
    """Deja la capa igual que la fuente: añade, actualiza y retira. No confirma la transacción."""
    guardados = sesion.scalar(
        select(func.count()).select_from(Equipamiento).where(Equipamiento.capa == capa.id)
    )
    if not registros or len(registros) < (guardados or 0) * MINIMO_RESPECTO_A_LO_GUARDADO:
        raise ImportacionSospechosa(
            f"{capa.id}: {len(registros)} registros recibidos y {guardados} guardados"
        )

    nuevos = insert(Equipamiento)
    campos = ("categoria", "tipo", "nombre", "geom", "fuente", "licencia", "descargado_en")
    sesion.execute(
        nuevos.on_conflict_do_update(
            constraint="uq_equipamientos_capa_id_externo",
            set_={campo: nuevos.excluded[campo] for campo in campos},
        ),
        [
            {
                "capa": capa.id,
                "id_externo": r.id_externo,
                "categoria": capa.categoria,
                "tipo": r.tipo,
                "nombre": r.nombre,
                "geom": f"SRID=4326;POINT({r.lon} {r.lat})",
                "fuente": capa.fuente,
                "licencia": capa.licencia,
                "descargado_en": descargado_en,
            }
            for r in registros
        ],
    )
    retirados = sesion.scalars(
        delete(Equipamiento)
        .where(
            Equipamiento.capa == capa.id,
            Equipamiento.id_externo.not_in([r.id_externo for r in registros]),
        )
        .returning(Equipamiento.id),
        execution_options={"synchronize_session": False},
    ).all()
    return ResumenImportacion(recibidos=len(registros), retirados=len(retirados))


def capas_con_datos(sesion: Session) -> set[str]:
    return set(sesion.scalars(select(Equipamiento.capa).distinct()))
