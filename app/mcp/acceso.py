from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.seguridad import CABECERA_CLAVE, SUGERENCIA_CLAVE_REQUERIDA

CABECERA_CLAVE_BYTES = CABECERA_CLAVE.lower().encode()


class ExigirCabeceraClave:
    """Primera barrera del endpoint MCP: rechaza sin cabecera antes de abrir ninguna sesión.

    No valida la clave ni cuenta el uso: eso lo hace la API REST cuando la herramienta la llama.
    Así `initialize` y `tools/list` no consumen cuota, y cada llamada se cuenta una sola vez.
    """

    def __init__(self, aplicacion: ASGIApp) -> None:
        self._aplicacion = aplicacion

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not _tiene_clave(scope):
            respuesta = JSONResponse(
                status_code=401,
                content={
                    "codigo": "clave_api_requerida",
                    "mensaje": "Falta la clave de API.",
                    "sugerencia": SUGERENCIA_CLAVE_REQUERIDA,
                    "candidatos": [],
                },
            )
            await respuesta(scope, receive, send)
            return
        await self._aplicacion(scope, receive, send)


def _tiene_clave(scope: Scope) -> bool:
    return any(
        nombre == CABECERA_CLAVE_BYTES and valor.strip()
        for nombre, valor in scope.get("headers", [])
    )
