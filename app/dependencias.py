from collections.abc import Iterator
from functools import lru_cache

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.repositories.geocode_cache import CacheGeocodificacion, crear_redis
from app.services.cartociudad import ClienteCartoCiudad
from app.services.geocoder import Geocodificador

ESPERA_CARTOCIUDAD_S = 5.0


@lru_cache
def fabrica_de_sesiones() -> sessionmaker[Session]:
    return sessionmaker(create_engine(Settings().database_url, pool_pre_ping=True))


def obtener_sesion() -> Iterator[Session]:
    with fabrica_de_sesiones()() as sesion:
        yield sesion


@lru_cache
def obtener_geocodificador() -> Geocodificador:
    """Una instancia por proceso, creada en la primera petición que la necesita."""
    return Geocodificador(
        ClienteCartoCiudad(httpx.Client(timeout=ESPERA_CARTOCIUDAD_S)),
        CacheGeocodificacion(fabrica_de_sesiones(), crear_redis(Settings().redis_url)),
    )
