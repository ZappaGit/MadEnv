from dataclasses import dataclass
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.repositories.equipamientos import EquipamientoCercano, buscar_en_radio
from app.services.geocoder import CacheGeocodificacion, Coordenadas, geocodificar
from app.services.proximity import filtrar_por_radio

RADIO_CORTO_M = 500
RADIO_LARGO_M = 1000


@dataclass(frozen=True)
class ElementoEntorno:
    id: int
    nombre: str
    distancia_m: float
    fuente: str
    licencia: str
    descargado_en: datetime


@dataclass(frozen=True)
class AnillosCategoria:
    """Anillos acumulados: `hasta_1000_m` incluye también los de `hasta_500_m`."""

    hasta_500_m: list[ElementoEntorno]
    hasta_1000_m: list[ElementoEntorno]


@dataclass(frozen=True)
class Entorno:
    direccion_resuelta: str
    punto: Coordenadas
    categorias: dict[str, AnillosCategoria]


def consultar_entorno(
    session: Session,
    cliente: httpx.Client,
    cache: CacheGeocodificacion,
    direccion: str,
) -> Entorno:
    punto = geocodificar(direccion, cliente, cache)
    cercanos = buscar_en_radio(session, punto.lat, punto.lon, RADIO_LARGO_M)
    return Entorno(
        direccion_resuelta=punto.direccion,
        punto=punto,
        categorias=_agrupar_por_categoria(cercanos),
    )


def _agrupar_por_categoria(cercanos: list[EquipamientoCercano]) -> dict[str, AnillosCategoria]:
    por_categoria: dict[str, list[EquipamientoCercano]] = {}
    for equipamiento in cercanos:
        por_categoria.setdefault(equipamiento.categoria, []).append(equipamiento)
    return {
        categoria: AnillosCategoria(
            hasta_500_m=[_a_elemento(e) for e in filtrar_por_radio(items, RADIO_CORTO_M)],
            hasta_1000_m=[_a_elemento(e) for e in items],
        )
        for categoria, items in por_categoria.items()
    }


def _a_elemento(equipamiento: EquipamientoCercano) -> ElementoEntorno:
    return ElementoEntorno(
        id=equipamiento.id,
        nombre=equipamiento.nombre,
        distancia_m=equipamiento.distancia_m,
        fuente=equipamiento.fuente,
        licencia=equipamiento.licencia,
        descargado_en=equipamiento.descargado_en,
    )
