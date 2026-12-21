from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.api.errores import ErrorApi
from app.config import get_settings
from app.db import get_session
from app.services.cache_redis import get_cliente_redis
from app.services.claves_api import ClienteAutorizado, validar_clave
from app.services.limite_peticiones import LimitadorPeticiones

CABECERA_CLAVE = "X-API-Key"
ESQUEMA_CLAVE = APIKeyHeader(
    name=CABECERA_CLAVE,
    auto_error=False,
    description="Clave de API del cliente. La emite el responsable del servicio.",
)
SUGERENCIA_CLAVE_REQUERIDA = (
    "Envíe su clave en la cabecera X-API-Key. "
    "Si no tiene una, solicítela al responsable del servicio."
)
SUGERENCIA_CLAVE_NO_VALIDA = (
    "Revise que la clave sea la completa y esté activa. Si no lo está, solicite una nueva."
)
SUGERENCIA_LIMITE = "Espere los segundos indicados en la cabecera Retry-After antes de reintentar."


def obtener_limitador() -> LimitadorPeticiones:
    ajustes = get_settings()
    return LimitadorPeticiones(
        get_cliente_redis(),
        limite=ajustes.limite_peticiones,
        ventana_s=ajustes.ventana_limite_s,
    )


def exigir_clave_api(
    clave: Annotated[str | None, Security(ESQUEMA_CLAVE)],
    sesion: Annotated[Session, Depends(get_session)],
    limitador: Annotated[LimitadorPeticiones, Depends(obtener_limitador)],
) -> ClienteAutorizado:
    if not clave:
        raise ErrorApi(
            401, "clave_api_requerida", "Falta la clave de API.", SUGERENCIA_CLAVE_REQUERIDA
        )
    autorizado = validar_clave(sesion, clave)
    if autorizado is None:
        raise ErrorApi(
            401,
            "clave_api_no_valida",
            "La clave de API no es válida o está desactivada.",
            SUGERENCIA_CLAVE_NO_VALIDA,
        )
    resultado = limitador.consumir(autorizado.hash)
    if not resultado.permitida:
        raise ErrorApi(
            429,
            "limite_superado",
            "Ha superado el límite de peticiones de su clave.",
            SUGERENCIA_LIMITE,
            headers={"Retry-After": str(resultado.reintento_en_s)},
        )
    return autorizado
