from typing import Annotated, Any

import httpx
from fastapi import FastAPI
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers
from pydantic import Field

from app.api.seguridad import CABECERA_CLAVE, SUGERENCIA_CLAVE_REQUERIDA
from app.services.entorno import RADIO_LARGO_M

# La API REST es la única fuente de verdad: las herramientas solo la llaman, en proceso.
URL_INTERNA = "http://madenv.interno"
CABECERA_CLAVE_MINUSCULAS = CABECERA_CLAVE.lower()
LIMITE_MCP_POR_DEFECTO = 10
LIMITE_MCP_MAXIMO = 50
DESCRIPCION_BUSCAR_ENTORNO = (
    "Usar para saber qué equipamientos (colegios, centros de salud, zonas verdes, "
    "transporte...) hay cerca de una dirección de Madrid. Devuelve distancias en línea recta "
    "agrupadas por categoría. Use `categorias` (valores de listar_capas) para acotar."
)


def crear_servidor_mcp(aplicacion: FastAPI) -> FastMCP:
    servidor = FastMCP("MadEnv")

    @servidor.tool(description=DESCRIPCION_BUSCAR_ENTORNO)
    async def buscar_entorno(
        direccion: Annotated[str, Field(min_length=1, max_length=200)],
        categorias: str | None = None,
        radio_m: Annotated[int, Field(ge=1, le=RADIO_LARGO_M)] = RADIO_LARGO_M,
        limite: Annotated[int, Field(ge=1, le=LIMITE_MCP_MAXIMO)] = LIMITE_MCP_POR_DEFECTO,
    ) -> dict[str, Any]:
        cuerpo = await _llamar_api(
            aplicacion,
            "/entorno",
            {
                "direccion": direccion,
                "categorias": categorias,
                "radio": radio_m,
                "limite": limite,
                "compacto": True,
            },
        )
        return dict(cuerpo)

    @servidor.tool(
        description=(
            "Usar para conocer las categorías de equipamiento disponibles, su fuente y su "
            "licencia. Sus valores sirven para el parámetro `categorias` de buscar_entorno."
        )
    )
    async def listar_capas() -> list[dict[str, Any]]:
        cuerpo = await _llamar_api(aplicacion, "/capas", {})
        return list(cuerpo)

    @servidor.tool(
        description=(
            "Usar para convertir una dirección de Madrid en coordenadas WGS84. "
            "No devuelve equipamientos: para eso use buscar_entorno."
        )
    )
    async def geocodificar(
        direccion: Annotated[str, Field(min_length=1, max_length=200)],
    ) -> dict[str, Any]:
        cuerpo = await _llamar_api(aplicacion, "/geocodificar", {"direccion": direccion})
        return dict(cuerpo)

    return servidor


async def _llamar_api(aplicacion: FastAPI, ruta: str, parametros: dict[str, Any]) -> Any:
    clave = get_http_headers(include={CABECERA_CLAVE_MINUSCULAS}).get(CABECERA_CLAVE_MINUSCULAS)
    if not clave:
        raise ToolError(f"Falta la clave de API. Sugerencia: {SUGERENCIA_CLAVE_REQUERIDA}")
    transporte = httpx.ASGITransport(app=aplicacion)
    async with httpx.AsyncClient(
        transport=transporte,
        base_url=URL_INTERNA,
        headers={CABECERA_CLAVE: clave},
    ) as cliente:
        respuesta = await cliente.get(ruta, params=_sin_valores_vacios(parametros))
    if respuesta.status_code >= 400:
        raise ToolError(_describir_error(respuesta))
    return respuesta.json()


def _sin_valores_vacios(parametros: dict[str, Any]) -> dict[str, Any]:
    return {nombre: valor for nombre, valor in parametros.items() if valor is not None}


def _describir_error(respuesta: httpx.Response) -> str:
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return f"La API respondió {respuesta.status_code}. Sugerencia: revise la petición."
    codigo = cuerpo.get("codigo", "error")
    mensaje = cuerpo.get("mensaje", "")
    sugerencia = cuerpo.get("sugerencia", "")
    espera = respuesta.headers.get("Retry-After")
    if espera is not None:
        # Un agente MCP no ve las cabeceras HTTP: el tiempo de espera debe ir en el texto.
        sugerencia = f"{sugerencia} Reintente en {espera} s."
    return f"{codigo}: {mensaje} Sugerencia: {sugerencia}"
