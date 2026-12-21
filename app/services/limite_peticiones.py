import logging
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import redis

logger = logging.getLogger(__name__)

PREFIJO_LIMITE = "limite:clave:"


class ClienteContador(Protocol):
    # Parámetros posicionales: los stubs de redis-py y fakeredis varían de nombre.
    def incr(self, clave: str, /) -> Any: ...

    def expire(self, clave: str, segundos: int, /) -> Any: ...


@dataclass(frozen=True)
class ResultadoLimite:
    permitida: bool
    reintento_en_s: int


class LimitadorPeticiones:
    """Ventana fija por clave de API: un INCR por petición y expiración al cerrar la ventana.

    Si Redis falla, la petición se permite y se registra (ADR 0009): el límite protege de abusos,
    no es la barrera de acceso, que sigue exigiendo una clave válida en base de datos.
    """

    def __init__(
        self,
        cliente: ClienteContador,
        limite: int,
        ventana_s: int,
        reloj: Callable[[], float] = time.time,
    ) -> None:
        self._cliente = cliente
        self._limite = limite
        self._ventana_s = ventana_s
        self._reloj = reloj

    def consumir(self, hash_clave: str) -> ResultadoLimite:
        instante = self._reloj()
        ventana = int(instante // self._ventana_s)
        reintento_en_s = math.ceil(self._ventana_s - instante % self._ventana_s)
        clave = f"{PREFIJO_LIMITE}{hash_clave}:{ventana}"
        try:
            usos = self._cliente.incr(clave)
            if usos == 1:
                self._cliente.expire(clave, self._ventana_s)
        except redis.RedisError as error:
            logger.warning("Redis no disponible al limitar peticiones: %s", error)
            return ResultadoLimite(permitida=True, reintento_en_s=reintento_en_s)
        return ResultadoLimite(permitida=usos <= self._limite, reintento_en_s=reintento_en_s)
