from collections.abc import Iterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.api.errores import RESPUESTAS_ERROR
from app.services.cache_geocodificacion import obtener_cache
from app.services.geocoder import CacheGeocodificacion, geocodificar

router = APIRouter()


class CoordenadasRespuesta(BaseModel):
    lat: float
    lon: float
    direccion: str
    id_cartociudad: str


def obtener_cliente_cartociudad() -> Iterator[httpx.Client]:
    with httpx.Client() as cliente:
        yield cliente


@router.get("/geocodificar", response_model=CoordenadasRespuesta, responses=RESPUESTAS_ERROR)
def geocodificar_direccion(
    direccion: Annotated[str, Query(min_length=1, max_length=200)],
    cliente: Annotated[httpx.Client, Depends(obtener_cliente_cartociudad)],
    cache: Annotated[CacheGeocodificacion, Depends(obtener_cache)],
) -> CoordenadasRespuesta:
    coordenadas = geocodificar(direccion, cliente, cache)
    return CoordenadasRespuesta(
        lat=coordenadas.lat,
        lon=coordenadas.lon,
        direccion=coordenadas.direccion,
        id_cartociudad=coordenadas.id_cartociudad,
    )
