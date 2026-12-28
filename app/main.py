from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.dependencias import obtener_geocodificador
from app.services.errores import ErrorGeocodificacion, GeocodificadorNoDisponible
from app.services.geocoder import Geocodificador

app = FastAPI(title="MadEnv", version="0.1.0")


class RespuestaUbicacion(BaseModel):
    direccion: str
    lat: float
    lon: float
    fuente: str = "CartoCiudad (IGN)"


class RespuestaError(BaseModel):
    codigo: str
    mensaje: str
    sugerencia: str
    candidatos: list[str]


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


ERRORES: dict[int | str, dict[str, Any]] = {
    422: {"model": RespuestaError, "description": "La dirección no se puede resolver"},
    502: {"model": RespuestaError, "description": "CartoCiudad no responde correctamente"},
}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/geocodificar", responses=ERRORES)
def geocodificar(
    direccion: Annotated[
        str, Query(max_length=200, description="Calle y número de Madrid capital")
    ],
    geocodificador: Annotated[Geocodificador, Depends(obtener_geocodificador)],
) -> RespuestaUbicacion:
    """Coordenadas (WGS84) de una dirección de Madrid capital."""
    ubicacion = geocodificador.geocodificar(direccion)
    return RespuestaUbicacion(direccion=ubicacion.direccion, lat=ubicacion.lat, lon=ubicacion.lon)
