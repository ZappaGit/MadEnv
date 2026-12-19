from dataclasses import asdict
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services.geocoder import ErrorGeocodificacion


class CandidatoRespuesta(BaseModel):
    direccion: str
    tipo: str


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable para que el cliente distinga el caso.")
    mensaje: str
    sugerencia: str | None = None
    candidatos: list[CandidatoRespuesta] = Field(default_factory=list)


EJEMPLO_AMBIGUA: dict[str, Any] = {
    "codigo": "direccion_ambigua",
    "mensaje": "La dirección no identifica un único portal de Madrid.",
    "sugerencia": "Indique el número de portal o elija una de las direcciones sugeridas.",
    "candidatos": [{"direccion": "CALLE MAYOR, Madrid", "tipo": "callejero"}],
}
EJEMPLO_PROVEEDOR: dict[str, Any] = {
    "codigo": "proveedor_no_disponible",
    "mensaje": "No se pudo consultar el servicio de direcciones.",
    "sugerencia": None,
    "candidatos": [],
}

RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    422: {
        "model": ErrorRespuesta,
        "description": (
            "Dirección inexistente (`direccion_no_encontrada`), fuera de Madrid "
            "(`fuera_de_madrid`) o ambigua (`direccion_ambigua`)."
        ),
        "content": {"application/json": {"examples": {"ambigua": {"value": EJEMPLO_AMBIGUA}}}},
    },
    502: {
        "model": ErrorRespuesta,
        "description": (
            "CartoCiudad no responde, responde con error o con una respuesta no válida "
            "(`proveedor_no_disponible`)."
        ),
        "content": {"application/json": {"examples": {"proveedor": {"value": EJEMPLO_PROVEEDOR}}}},
    },
}


def manejar_error_geocodificacion(_: Request, error: Exception) -> JSONResponse:
    # Starlette tipa los manejadores con Exception; este solo se registra para ErrorGeocodificacion.
    if not isinstance(error, ErrorGeocodificacion):
        raise error
    return JSONResponse(
        status_code=error.estado_http,
        content={
            "codigo": error.codigo,
            "mensaje": error.mensaje,
            "sugerencia": error.sugerencia,
            "candidatos": [asdict(candidato) for candidato in error.candidatos],
        },
    )


def manejar_parametro_no_valido(_: Request, error: Exception) -> JSONResponse:
    # Mismo sobre que el resto de errores: no se devuelve el detalle interno de FastAPI
    # ni el valor enviado, solo los nombres de los parámetros afectados.
    if not isinstance(error, RequestValidationError):
        raise error
    parametros = sorted({str(parte) for detalle in error.errors() for parte in detalle["loc"][1:]})
    return JSONResponse(
        status_code=422,
        content={
            "codigo": "parametro_no_valido",
            "mensaje": f"Parámetro no válido: {', '.join(parametros) or 'petición'}.",
            "sugerencia": "Revise los parámetros enviados y vuelva a intentarlo.",
            "candidatos": [],
        },
    )
