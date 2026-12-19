from datetime import datetime
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.errores import RESPUESTAS_ERROR
from app.api.geocodificacion import obtener_cliente_cartociudad
from app.db import get_session
from app.services.cache_geocodificacion import obtener_cache
from app.services.entorno import (
    RADIO_CORTO_M,
    RADIO_LARGO_M,
    AnillosCategoria,
    ElementoEntorno,
    Entorno,
    consultar_entorno,
)
from app.services.geocoder import CacheGeocodificacion

router = APIRouter()

AVISO_PROXIMIDAD = (
    "Esto es proximidad, no un ranking de admisión. Los criterios de admisión de los "
    "centros públicos son públicos y están regulados."
)
AVISO_DISTANCIAS = "Las distancias son en línea recta, en metros, no a pie."


class ElementoRespuesta(BaseModel):
    id: int
    nombre: str
    distancia_m: float = Field(description="Distancia en línea recta, en metros.")
    fuente: str = Field(description="Catálogo de origen del dato.")
    licencia: str = Field(description="Licencia del dato de origen.")
    descargado_en: datetime = Field(description="Fecha de descarga de la fuente.")


class AnillosRespuesta(BaseModel):
    hasta_500_m: list[ElementoRespuesta] = Field(
        description="Equipamientos a 500 m o menos, del más cercano al más lejano."
    )
    hasta_1000_m: list[ElementoRespuesta] = Field(
        description=(
            "Equipamientos a 1000 m o menos. Es un anillo acumulado: incluye también "
            "los de hasta_500_m."
        )
    )


class PuntoRespuesta(BaseModel):
    lat: float
    lon: float


class EntornoRespuesta(BaseModel):
    direccion_resuelta: str = Field(description="Dirección tal como la resuelve CartoCiudad.")
    punto: PuntoRespuesta
    radios_m: list[int] = Field(default=[RADIO_CORTO_M, RADIO_LARGO_M])
    categorias: dict[str, AnillosRespuesta] = Field(
        description="Equipamientos agrupados por categoría."
    )
    aviso: str = AVISO_PROXIMIDAD
    distancias: str = AVISO_DISTANCIAS

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "direccion_resuelta": "CALLE MAYOR 1, Madrid",
                    "punto": {"lat": 40.416461, "lon": -3.704658},
                    "radios_m": [500, 1000],
                    "categorias": {
                        "colegio": {
                            "hasta_500_m": [],
                            "hasta_1000_m": [
                                {
                                    "id": 1,
                                    "nombre": "Colegio Purísima Concepción",
                                    "distancia_m": 653.8,
                                    "fuente": (
                                        "datos.madrid.es - Centros educativos en Madrid (300614-0)"
                                    ),
                                    "licencia": "CC BY 4.0",
                                    "descargado_en": "2026-12-19T12:56:00Z",
                                }
                            ],
                        }
                    },
                    "aviso": AVISO_PROXIMIDAD,
                    "distancias": AVISO_DISTANCIAS,
                }
            ]
        }
    )


@router.get(
    "/entorno",
    response_model=EntornoRespuesta,
    responses=RESPUESTAS_ERROR,
    summary="Equipamientos cercanos a una dirección de Madrid",
)
def consultar_direccion(
    direccion: Annotated[
        str,
        Query(min_length=1, max_length=200, examples=["Calle Mayor 1, Madrid"]),
    ],
    sesion: Annotated[Session, Depends(get_session)],
    cliente: Annotated[httpx.Client, Depends(obtener_cliente_cartociudad)],
    cache: Annotated[CacheGeocodificacion, Depends(obtener_cache)],
) -> EntornoRespuesta:
    entorno = consultar_entorno(sesion, cliente, cache, direccion)
    return _a_respuesta(entorno)


def _a_respuesta(entorno: Entorno) -> EntornoRespuesta:
    return EntornoRespuesta(
        direccion_resuelta=entorno.direccion_resuelta,
        punto=PuntoRespuesta(lat=entorno.punto.lat, lon=entorno.punto.lon),
        categorias={
            categoria: _a_anillos(anillos) for categoria, anillos in entorno.categorias.items()
        },
    )


def _a_anillos(anillos: AnillosCategoria) -> AnillosRespuesta:
    return AnillosRespuesta(
        hasta_500_m=[_a_elemento(e) for e in anillos.hasta_500_m],
        hasta_1000_m=[_a_elemento(e) for e in anillos.hasta_1000_m],
    )


def _a_elemento(elemento: ElementoEntorno) -> ElementoRespuesta:
    return ElementoRespuesta(
        id=elemento.id,
        nombre=elemento.nombre,
        distancia_m=round(elemento.distancia_m, 1),
        fuente=elemento.fuente,
        licencia=elemento.licencia,
        descargado_en=elemento.descargado_en,
    )
