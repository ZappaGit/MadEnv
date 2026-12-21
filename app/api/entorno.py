from datetime import datetime
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.errores import RESPUESTAS_ERROR
from app.api.geocodificacion import obtener_cliente_cartociudad
from app.api.seguridad import exigir_clave_api
from app.db import get_session
from app.services.cache_geocodificacion import obtener_cache
from app.services.capas import categorias_del_catalogo
from app.services.entorno import (
    RADIO_CORTO_M,
    RADIO_LARGO_M,
    AnillosCategoria,
    ElementoEntorno,
    Entorno,
    consultar_entorno,
    radios_de_la_consulta,
)
from app.services.geocoder import CacheGeocodificacion

router = APIRouter(dependencies=[Depends(exigir_clave_api)])

LIMITE_POR_DEFECTO = 50
LIMITE_MAXIMO = 100

AVISO_PROXIMIDAD = (
    "Esto es proximidad, no un ranking de admisión. Los criterios de admisión de los "
    "centros públicos son públicos y están regulados."
)
AVISO_DISTANCIAS = "Las distancias son en línea recta, en metros, no a pie."


class FuenteRespuesta(BaseModel):
    fuente: str = Field(description="Catálogo de origen del dato.")
    licencia: str = Field(description="Licencia del dato de origen (o atribución exigida).")


class ElementoRespuesta(BaseModel):
    id: int
    nombre: str
    distancia_m: float = Field(description="Distancia en línea recta, en metros.")
    # Opcionales: con `compacto=true` se omiten y las fuentes van en `fuentes` de la respuesta.
    fuente: str | None = Field(default=None, description="Catálogo de origen del dato.")
    licencia: str | None = Field(default=None, description="Licencia del dato de origen.")
    descargado_en: datetime | None = Field(
        default=None, description="Fecha de descarga de la fuente."
    )


class AnillosRespuesta(BaseModel):
    hasta_500_m: list[ElementoRespuesta] = Field(
        description=(
            "Equipamientos a 500 m o menos (o al radio pedido, si es menor), del más "
            "cercano al más lejano."
        )
    )
    hasta_1000_m: list[ElementoRespuesta] = Field(
        description=(
            "Equipamientos dentro del radio pedido (por defecto 1000 m). Es un anillo "
            "acumulado: incluye también los de hasta_500_m."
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
    fuentes: list[FuenteRespuesta] = Field(
        default_factory=list,
        description="Fuentes y licencias de los elementos devueltos. Siempre presentes.",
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
    response_model_exclude_none=True,
    responses=RESPUESTAS_ERROR,
    operation_id="buscar_entorno",
    summary="Equipamientos cercanos a una dirección de Madrid",
    description=(
        "Usar para saber qué equipamientos (colegios, centros de salud, zonas verdes, "
        "transporte...) hay cerca de una dirección de Madrid. Devuelve distancias en línea "
        "recta agrupadas por categoría. Pase `categorias` para acotar; consulte listar_capas."
    ),
)
def consultar_direccion(
    direccion: Annotated[
        str,
        Query(min_length=1, max_length=200, examples=["Calle Mayor 1, Madrid"]),
    ],
    sesion: Annotated[Session, Depends(get_session)],
    cliente: Annotated[httpx.Client, Depends(obtener_cliente_cartociudad)],
    cache: Annotated[CacheGeocodificacion, Depends(obtener_cache)],
    categorias: Annotated[
        str | None,
        Query(
            max_length=200,
            examples=["centro_salud,colegio"],
            description="Categorías a devolver, separadas por comas. Sin valor, todas.",
        ),
    ] = None,
    radio: Annotated[
        int,
        Query(
            ge=1,
            le=RADIO_LARGO_M,
            description="Radio máximo de búsqueda en metros.",
        ),
    ] = RADIO_LARGO_M,
    limite: Annotated[
        int,
        Query(
            ge=1,
            le=LIMITE_MAXIMO,
            description="Máximo de elementos por categoría y anillo. Los más cercanos primero.",
        ),
    ] = LIMITE_POR_DEFECTO,
    compacto: Annotated[
        bool,
        Query(
            description=(
                "Si es true, omite fuente, licencia y fecha en cada elemento; las fuentes "
                "se listan una vez en `fuentes`."
            ),
        ),
    ] = False,
) -> EntornoRespuesta:
    entorno = consultar_entorno(
        sesion,
        cliente,
        cache,
        direccion,
        categorias=_categorias_pedidas(categorias),
        radio_m=radio,
    )
    return _a_respuesta(entorno, radio, limite, compacto)


def _categorias_pedidas(texto: str | None) -> frozenset[str] | None:
    """Convierte «a,b» en un conjunto. Sin valor devuelve None (todas); una desconocida da 422."""
    if texto is None:
        return None
    pedidas = frozenset(parte.strip() for parte in texto.split(",") if parte.strip())
    if not pedidas:
        return None
    desconocidas = pedidas - categorias_del_catalogo()
    if desconocidas:
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("query", "categorias"),
                    "msg": f"Categoría desconocida: {', '.join(sorted(desconocidas))}",
                    "input": texto,
                }
            ]
        )
    return pedidas


def _a_respuesta(entorno: Entorno, radio_m: int, limite: int, compacto: bool) -> EntornoRespuesta:
    return EntornoRespuesta(
        direccion_resuelta=entorno.direccion_resuelta,
        punto=PuntoRespuesta(lat=entorno.punto.lat, lon=entorno.punto.lon),
        radios_m=radios_de_la_consulta(radio_m),
        categorias={
            categoria: _a_anillos(anillos, limite, compacto)
            for categoria, anillos in entorno.categorias.items()
        },
        fuentes=_fuentes_de(entorno, limite),
    )


def _a_anillos(anillos: AnillosCategoria, limite: int, compacto: bool) -> AnillosRespuesta:
    return AnillosRespuesta(
        hasta_500_m=[_a_elemento(e, compacto) for e in anillos.hasta_500_m[:limite]],
        hasta_1000_m=[_a_elemento(e, compacto) for e in anillos.hasta_1000_m[:limite]],
    )


def _a_elemento(elemento: ElementoEntorno, compacto: bool) -> ElementoRespuesta:
    if compacto:
        return ElementoRespuesta(
            id=elemento.id,
            nombre=elemento.nombre,
            distancia_m=round(elemento.distancia_m, 1),
        )
    return ElementoRespuesta(
        id=elemento.id,
        nombre=elemento.nombre,
        distancia_m=round(elemento.distancia_m, 1),
        fuente=elemento.fuente,
        licencia=elemento.licencia,
        descargado_en=elemento.descargado_en,
    )


def _fuentes_de(entorno: Entorno, limite: int) -> list[FuenteRespuesta]:
    """Fuentes distintas de los elementos que realmente se devuelven, sin repetir."""
    pares = {
        (elemento.fuente, elemento.licencia)
        for anillos in entorno.categorias.values()
        for elemento in (*anillos.hasta_500_m[:limite], *anillos.hasta_1000_m[:limite])
    }
    return [FuenteRespuesta(fuente=fuente, licencia=licencia) for fuente, licencia in sorted(pares)]
