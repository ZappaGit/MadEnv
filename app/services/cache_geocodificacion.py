from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories.geocode_cache import CachePostgres
from app.services.cache_redis import CacheRedis, get_cliente_redis
from app.services.geocoder import CacheGeocodificacion, Coordenadas

TTL_CACHE_RAPIDA_S = 24 * 60 * 60


class CacheEnCapas:
    """Redis delante de Postgres. Si Redis falla, la persistente sigue respondiendo."""

    def __init__(self, rapida: CacheGeocodificacion, persistente: CacheGeocodificacion) -> None:
        self._rapida = rapida
        self._persistente = persistente

    def obtener(self, clave: str) -> Coordenadas | None:
        en_rapida = self._rapida.obtener(clave)
        if en_rapida is not None:
            return en_rapida
        en_persistente = self._persistente.obtener(clave)
        if en_persistente is not None:
            self._rapida.guardar(clave, en_persistente)
        return en_persistente

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        self._persistente.guardar(clave, coordenadas)
        self._rapida.guardar(clave, coordenadas)


def obtener_cache(
    sesion: Annotated[Session, Depends(get_session)],
) -> CacheGeocodificacion:
    return CacheEnCapas(
        rapida=CacheRedis(get_cliente_redis(), ttl_s=TTL_CACHE_RAPIDA_S),
        persistente=CachePostgres(sesion),
    )
