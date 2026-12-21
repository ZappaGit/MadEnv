from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.api.capas import router as capas_router
from app.api.entorno import router as entorno_router
from app.api.errores import (
    ErrorApi,
    manejar_error_api,
    manejar_error_geocodificacion,
    manejar_error_http,
    manejar_parametro_no_valido,
)
from app.api.geocodificacion import router as geocodificacion_router
from app.api.llms import router as llms_router
from app.mcp.acceso import ExigirCabeceraClave
from app.mcp.servidor import crear_servidor_mcp
from app.services.geocoder import ErrorGeocodificacion

DESCRIPCION_API = (
    "Equipamientos y servicios cercanos a una dirección de Madrid. Datos abiertos de "
    "datos.madrid.es y EMT con licencia CC BY 4.0 o atribución. Las distancias son en línea "
    "recta. Índice para agentes: /llms.txt."
)


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    # El sub-app MCP tiene su propio gestor de sesiones: debe arrancar junto con la API.
    async with mcp_app.lifespan(_):
        yield


app = FastAPI(
    title="MadEnv",
    version="0.1.0",
    description=DESCRIPCION_API,
    lifespan=ciclo_de_vida,
)
app.include_router(geocodificacion_router)
app.include_router(entorno_router)
app.include_router(capas_router)
app.include_router(llms_router)
app.add_exception_handler(ErrorGeocodificacion, manejar_error_geocodificacion)
app.add_exception_handler(RequestValidationError, manejar_parametro_no_valido)
app.add_exception_handler(HTTPException, manejar_error_http)
app.add_exception_handler(ErrorApi, manejar_error_api)

# Las herramientas llaman a la API REST en proceso: por eso el servidor recibe `app`.
mcp_app = crear_servidor_mcp(app).http_app(path="/")
app.mount("/mcp", ExigirCabeceraClave(mcp_app))


@app.get(
    "/health",
    operation_id="comprobar_estado",
    summary="Estado del servicio",
    description=(
        "Usar para comprobar que la API responde antes de consultarla. Devuelve status ok "
        "si el proceso está vivo; no comprueba la base de datos ni Redis."
    ),
)
def health() -> dict[str, str]:
    return {"status": "ok"}
