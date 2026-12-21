from collections.abc import Iterator
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict

from app.api.errores import RESPUESTAS_ERROR
from app.api.seguridad import exigir_clave_api
from app.services.cache_geocodificacion import obtener_cache
from app.services.geocoder import CacheGeocodificacion, geocodificar

router = APIRouter(dependencies=[Depends(exigir_clave_api)])


class CoordenadasRespuesta(BaseModel):
    lat: float
    lon: float
    direccion: str
    id_cartociudad: str

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "lat": 40.416461,
                    "lon": -3.704658,
                    "direccion": "CALLE MAYOR 1, Madrid",
                    "id_cartociudad": "0000000001",
                }
            ]
        }
    )


def obtener_cliente_cartociudad() -> Iterator[httpx.Client]:
    with httpx.Client() as cliente:
        yield cliente


@router.get(
    "/geocodificar",
    response_model=CoordenadasRespuesta,
    responses=RESPUESTAS_ERROR,
    operation_id="geocodificar",
    summary="Coordenadas de una dirección de Madrid",
    description=(
        "Usar para convertir una dirección de Madrid en coordenadas WGS84 (lat, lon). "
        "No devuelve equipamientos: para eso use buscar_entorno."
    ),
)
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
