from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

router = APIRouter()

RUTA_MCP = "/mcp/"
METODOS_OPERACION = ("get", "post", "put", "patch", "delete")


@router.get("/llms.txt", response_class=PlainTextResponse, include_in_schema=False)
def llms_txt(request: Request) -> PlainTextResponse:
    """Índice para agentes, generado desde la OpenAPI para que no se desincronice."""
    esquema = request.app.openapi()
    lineas = [
        f"# {esquema['info']['title']}",
        "",
        esquema["info"].get("description", ""),
        "",
        "## Operaciones REST",
    ]
    for ruta, metodos in esquema["paths"].items():
        for metodo in METODOS_OPERACION:
            if metodo in metodos:
                operacion = metodos[metodo]
                lineas.append(
                    f"- {operacion['operationId']}: {metodo.upper()} {ruta}. "
                    f"{operacion.get('description', '')}"
                )
    lineas += [
        "",
        "## Autenticación",
        "- Cabecera `X-API-Key: <clave>` en todas las operaciones salvo /health, "
        "/openapi.json y /llms.txt.",
        "- La clave la emite el responsable del servicio "
        "(python -m app.cli crear-clave <cliente>).",
        "- Al superar el límite de peticiones, la respuesta 429 trae la cabecera Retry-After.",
        "",
        "## Recursos",
        "- /openapi.json: especificación OpenAPI completa.",
        f"- {RUTA_MCP}: servidor MCP (Streamable HTTP), misma cabecera X-API-Key.",
    ]
    return PlainTextResponse("\n".join(lineas) + "\n")
