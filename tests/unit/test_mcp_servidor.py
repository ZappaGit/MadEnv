import asyncio

import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from app.main import app
from app.mcp.servidor import _describir_error, crear_servidor_mcp


def test_herramienta_sin_peticion_http_se_niega_pidiendo_la_clave():
    # Arrange: en memoria no hay cabecera X-API-Key, así que la herramienta no debe llamar a la API
    servidor = crear_servidor_mcp(app)

    async def llamar() -> None:
        async with Client(servidor) as cliente:
            await cliente.call_tool("listar_capas", {})

    # Act / Assert
    with pytest.raises(ToolError, match="clave"):
        asyncio.run(llamar())


def test_error_429_en_mcp_incluye_el_tiempo_de_espera_del_header():
    # Arrange: el agente MCP no ve cabeceras HTTP, así que el segundo de espera debe ir en el texto
    respuesta = httpx.Response(
        429,
        headers={"Retry-After": "17"},
        json={"codigo": "limite_superado", "mensaje": "Límite.", "sugerencia": "Espere."},
    )

    # Act
    texto = _describir_error(respuesta)

    # Assert
    assert "17" in texto
    assert "limite_superado" in texto
