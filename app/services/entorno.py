from dataclasses import dataclass
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.repositories.equipamientos import EquipamientoCercano, buscar_en_radio
from app.services.geocoder import CacheGeocodificacion, Coordenadas, geocodificar
from app.services.proximity import filtrar_por_radio

RADIO_CORTO_M = 500
# Radio por defecto y máximo de la búsqueda (ADR 0007: docs/decisiones/0007-*.md)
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


def radios_de_la_consulta(radio_m: int) -> list[int]:
    """Radios reales de los anillos: el corto nunca supera al pedido."""
    return [min(RADIO_CORTO_M, radio_m), radio_m]


def consultar_entorno(
    session: Session,
    cliente: httpx.Client,
    cache: CacheGeocodificacion,
    direccion: str,
    categorias: frozenset[str] | None = None,
    radio_m: int = RADIO_LARGO_M,
) -> Entorno:
    """`categorias` None devuelve todas; un conjunto, solo esas. `radio_m` acota la búsqueda."""
    punto = geocodificar(direccion, cliente, cache)
    cercanos = buscar_en_radio(session, punto.lat, punto.lon, radio_m)
    if categorias is not None:
        cercanos = [e for e in cercanos if e.categoria in categorias]
    return Entorno(
        direccion_resuelta=punto.direccion,
        punto=punto,
        categorias=_agrupar_por_categoria(cercanos, radio_m, categorias),
    )


def _agrupar_por_categoria(
    cercanos: list[EquipamientoCercano],
    radio_m: int,
    categorias: frozenset[str] | None,
) -> dict[str, AnillosCategoria]:
    por_categoria: dict[str, list[EquipamientoCercano]] = {}
    for equipamiento in cercanos:
        por_categoria.setdefault(equipamiento.categoria, []).append(equipamiento)
    # Una categoría pedida sin resultados aparece vacía: «no hay nada cerca» no es «no se pidió».
    for pedida in sorted(categorias or ()):
        por_categoria.setdefault(pedida, [])
    radio_corto_m = radios_de_la_consulta(radio_m)[0]
    return {
        categoria: AnillosCategoria(
            hasta_500_m=[_a_elemento(e) for e in filtrar_por_radio(items, radio_corto_m)],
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
