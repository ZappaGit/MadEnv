import json
import logging
from dataclasses import asdict
from functools import lru_cache
from typing import Any, Protocol

import redis

from app.config import get_settings
from app.services.geocoder import Coordenadas

logger = logging.getLogger(__name__)

PREFIJO_CLAVE = "geocode:"


class ClienteRedis(Protocol):
    # Parámetros posicionales: los stubs de redis-py varían de nombre entre versiones.
    def get(self, clave: str, /) -> Any: ...

    def set(self, clave: str, valor: str, /, *, ex: int) -> Any: ...


@lru_cache
def get_cliente_redis() -> redis.Redis:
    return redis.Redis.from_url(get_settings().redis_url)


class CacheRedis:
    """Caché rápida. Un fallo de Redis se registra y se trata como fallo de caché."""

    def __init__(self, cliente: ClienteRedis, ttl_s: int) -> None:
        self._cliente = cliente
        self._ttl_s = ttl_s

    def obtener(self, clave: str) -> Coordenadas | None:
        try:
            valor = self._cliente.get(PREFIJO_CLAVE + clave)
        except redis.RedisError as error:
            logger.warning("Redis no disponible al leer caché: %s", error)
            return None
        if valor is None:
            return None
        return Coordenadas(**json.loads(valor))

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        try:
            self._cliente.set(
                PREFIJO_CLAVE + clave, json.dumps(asdict(coordenadas)), ex=self._ttl_s
            )
        except redis.RedisError as error:
            logger.warning("Redis no disponible al guardar caché: %s", error)
