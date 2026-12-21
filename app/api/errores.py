from dataclasses import asdict
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

from app.services.geocoder import ErrorGeocodificacion

SUGERENCIA_RUTA_INEXISTENTE = "Consulte /llms.txt o /openapi.json para ver las rutas disponibles."
SUGERENCIA_METODO_NO_PERMITIDO = "Use un método que la ruta acepte; consulte /openapi.json."
SUGERENCIA_HTTP_GENERICA = "Revise la petición y consulte /openapi.json."


class CandidatoRespuesta(BaseModel):
    direccion: str
    tipo: str


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable para que el cliente distinga el caso.")
    mensaje: str
    sugerencia: str = Field(
        description="Qué puede hacer el cliente para resolver el error. Siempre presente."
    )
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
    "sugerencia": "El servicio de direcciones no responde. Reintente en unos minutos.",
    "candidatos": [],
}

RESPUESTAS_CLAVE: dict[int | str, dict[str, Any]] = {
    401: {
        "model": ErrorRespuesta,
        "description": (
            "Falta la cabecera `X-API-Key` (`clave_api_requerida`) o la clave no es válida "
            "o está desactivada (`clave_api_no_valida`)."
        ),
    },
    429: {
        "model": ErrorRespuesta,
        "description": (
            "Se ha superado el límite de peticiones de la clave (`limite_superado`). "
            "La cabecera `Retry-After` indica cuántos segundos esperar."
        ),
    },
}

RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    **RESPUESTAS_CLAVE,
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


class ErrorApi(Exception):
    """Error de acceso (401, 429) con el sobre común. Se lanza desde dependencias."""

    def __init__(
        self,
        estado: int,
        codigo: str,
        mensaje: str,
        sugerencia: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(mensaje)
        self.estado = estado
        self.codigo = codigo
        self.mensaje = mensaje
        self.sugerencia = sugerencia
        self.headers = headers


def manejar_error_api(_: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, ErrorApi):
        raise error
    return JSONResponse(
        status_code=error.estado,
        content={
            "codigo": error.codigo,
            "mensaje": error.mensaje,
            "sugerencia": error.sugerencia,
            "candidatos": [],
        },
        headers=error.headers,
    )


def manejar_error_http(_: Request, error: Exception) -> JSONResponse:
    # Sustituye el {"detail": ...} por defecto de FastAPI (404, 405...) por el sobre común.
    if not isinstance(error, HTTPException):
        raise error
    codigo, sugerencia = _codigo_y_sugerencia_http(error.status_code)
    return JSONResponse(
        status_code=error.status_code,
        content={
            "codigo": codigo,
            "mensaje": _mensaje_http(error.status_code),
            "sugerencia": sugerencia,
            "candidatos": [],
        },
        headers=error.headers,
    )


def _codigo_y_sugerencia_http(estado: int) -> tuple[str, str]:
    if estado == 404:
        return "ruta_no_encontrada", SUGERENCIA_RUTA_INEXISTENTE
    if estado == 405:
        return "metodo_no_permitido", SUGERENCIA_METODO_NO_PERMITIDO
    return "error_http", SUGERENCIA_HTTP_GENERICA


def _mensaje_http(estado: int) -> str:
    return {404: "La ruta no existe.", 405: "El método no está permitido en esta ruta."}.get(
        estado, "La petición no se pudo procesar."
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
