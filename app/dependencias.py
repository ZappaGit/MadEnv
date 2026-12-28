from functools import lru_cache

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.repositories.geocode_cache import CacheGeocodificacion, crear_redis
from app.services.cartociudad import ClienteCartoCiudad
from app.services.geocoder import Geocodificador

ESPERA_CARTOCIUDAD_S = 5.0


@lru_cache
def obtener_geocodificador() -> Geocodificador:
    """Una instancia por proceso, creada en la primera petición que la necesita."""
    ajustes = Settings()
    engine = create_engine(ajustes.database_url, pool_pre_ping=True)
    return Geocodificador(
        ClienteCartoCiudad(httpx.Client(timeout=ESPERA_CARTOCIUDAD_S)),
        CacheGeocodificacion(sessionmaker(engine), crear_redis(ajustes.redis_url)),
    )
