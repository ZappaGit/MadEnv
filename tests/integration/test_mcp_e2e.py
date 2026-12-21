import asyncio
from typing import Any

import httpx
import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.exceptions import ToolError

from app.api.seguridad import CABECERA_CLAVE
from tests.integration.test_entorno_e2e import CAPA_CENTROS_EDUCATIVOS, DIRECCION

pytestmark = [pytest.mark.integration, pytest.mark.e2e]

HERRAMIENTAS_ESPERADAS = {"buscar_entorno", "listar_capas", "geocodificar"}
CLAVE_INVENTADA = "clave-que-no-existe"


def _llamar(url: str, clave: str, herramienta: str, argumentos: dict[str, Any]) -> Any:
    async def ejecutar() -> Any:
        async with Client(
            StreamableHttpTransport(f"{url}/mcp/", headers={CABECERA_CLAVE: clave})
        ) as cliente:
            resultado = await cliente.call_tool(herramienta, argumentos)
            return resultado.structured_content

    return asyncio.run(ejecutar())


def test_mcp_sin_clave_devuelve_401(servidor: str, datos_e2e: Any):
    # Act
    respuesta = httpx.post(
        f"{servidor}/mcp/",
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        headers={"Accept": "application/json, text/event-stream"},
        timeout=10,
    )

    # Assert
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "clave_api_requerida"


def test_mcp_lista_las_tres_herramientas(servidor: str, clave_e2e: str):
    # Act
    async def listar() -> set[str]:
        async with Client(
            StreamableHttpTransport(f"{servidor}/mcp/", headers={CABECERA_CLAVE: clave_e2e})
        ) as cliente:
            return {herramienta.name for herramienta in await cliente.list_tools()}

    herramientas = asyncio.run(listar())

    # Assert
    assert herramientas == HERRAMIENTAS_ESPERADAS


def test_listar_capas_por_mcp_devuelve_el_catalogo(servidor: str, clave_e2e: str):
    # Act
    resultado = _llamar(servidor, clave_e2e, "listar_capas", {})

    # Assert
    capas = resultado["result"]
    claves = {capa["clave"] for capa in capas}
    assert "centros_educativos" in claves


def test_buscar_entorno_por_mcp_es_compacto_y_conserva_la_atribucion(
    servidor: str, datos_e2e: Any, clave_e2e: str
):
    # Act
    resultado = _llamar(
        servidor,
        clave_e2e,
        "buscar_entorno",
        {"direccion": DIRECCION, "categorias": "colegio"},
    )

    # Assert
    colegios = resultado["categorias"]["colegio"]["hasta_500_m"]
    assert colegios, "la muestra debe aportar al menos un colegio cerca"
    assert set(colegios[0]) == {"id", "nombre", "distancia_m"}
    assert resultado["fuentes"] == [
        {
            "fuente": CAPA_CENTROS_EDUCATIVOS.fuente,
            "licencia": CAPA_CENTROS_EDUCATIVOS.licencia,
        }
    ]


def test_geocodificar_por_mcp_devuelve_coordenadas(servidor: str, datos_e2e: Any, clave_e2e: str):
    # Act
    resultado = _llamar(servidor, clave_e2e, "geocodificar", {"direccion": DIRECCION})

    # Assert
    assert {"lat", "lon", "direccion"} <= set(resultado)


def test_mcp_con_clave_no_valida_devuelve_error_con_sugerencia(servidor: str, datos_e2e: Any):
    # Act / Assert
    with pytest.raises(ToolError, match="Sugerencia"):
        _llamar(servidor, CLAVE_INVENTADA, "listar_capas", {})
