from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.capas import CAPAS
from app.dependencias import obtener_geocodificador, obtener_sesion
from app.esquemas import (
    AVISOS,
    RespuestaCategoria,
    RespuestaElemento,
    RespuestaEntorno,
    RespuestaError,
    RespuestaUbicacion,
)
from app.repositories.equipamientos import buscar_en_radio, capas_con_datos
from app.services.direcciones import Ubicacion
from app.services.entorno import RADIOS_M, agrupar
from app.services.errores import ErrorGeocodificacion, GeocodificadorNoDisponible
from app.services.geocoder import Geocodificador

app = FastAPI(title="MadEnv", version="0.1.0")

Direccion = Annotated[str, Query(max_length=200, description="Calle y número de Madrid capital")]
ERRORES: dict[int | str, dict[str, Any]] = {
    422: {"model": RespuestaError, "description": "La dirección no se puede resolver"},
    502: {"model": RespuestaError, "description": "CartoCiudad no responde correctamente"},
}


@app.exception_handler(ErrorGeocodificacion)
def responder_error(_: Request, error: ErrorGeocodificacion) -> JSONResponse:
    cuerpo = RespuestaError(
        codigo=error.codigo,
        mensaje=error.mensaje,
        sugerencia=error.sugerencia,
        candidatos=error.candidatos,
    )
    estado = 502 if isinstance(error, GeocodificadorNoDisponible) else 422
    return JSONResponse(cuerpo.model_dump(), status_code=estado)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/geocodificar", responses=ERRORES)
def geocodificar(
    direccion: Direccion,
    geocodificador: Annotated[Geocodificador, Depends(obtener_geocodificador)],
) -> RespuestaUbicacion:
    """Coordenadas (WGS84) de una dirección de Madrid capital."""
    return _ubicacion(geocodificador.geocodificar(direccion))


@app.get("/entorno", responses=ERRORES)
def entorno(
    direccion: Direccion,
    geocodificador: Annotated[Geocodificador, Depends(obtener_geocodificador)],
    sesion: Annotated[Session, Depends(obtener_sesion)],
) -> RespuestaEntorno:
    """Equipamientos a 1 km o menos de una dirección, por categoría y de más cerca a más lejos.

    `totales` cuenta los que hay a 500 m y a 1000 m. `disponible` es falso si los datos de esa
    categoría aún no se han importado: en ese caso, cero no significa que no haya ninguno.
    """
    ubicacion = geocodificador.geocodificar(direccion)
    cercanos = buscar_en_radio(sesion, ubicacion.lat, ubicacion.lon, max(RADIOS_M))
    return RespuestaEntorno(
        ubicacion=_ubicacion(ubicacion),
        avisos=AVISOS,
        categorias=[
            RespuestaCategoria(
                categoria=grupo.categoria,
                disponible=grupo.disponible,
                totales=grupo.totales,
                elementos=[
                    RespuestaElemento(
                        nombre=c.elemento.nombre,
                        tipo=c.elemento.tipo,
                        distancia_m=round(c.distancia_m, 1),
                        fuente=c.elemento.fuente,
                        licencia=c.elemento.licencia,
                        descargado_en=c.elemento.descargado_en,
                    )
                    for c in grupo.elementos
                ],
            )
            for grupo in agrupar(cercanos, CAPAS.values(), capas_con_datos(sesion))
        ],
    )


def _ubicacion(ubicacion: Ubicacion) -> RespuestaUbicacion:
    return RespuestaUbicacion(direccion=ubicacion.direccion, lat=ubicacion.lat, lon=ubicacion.lon)
