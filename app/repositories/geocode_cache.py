import json
import logging
from dataclasses import asdict

from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from app.models import GeocodeCache
from app.services.direcciones import Ubicacion

log = logging.getLogger(__name__)

CADUCIDAD_REDIS_S = 86_400
ESPERA_REDIS_S = 0.5


def crear_redis(url: str) -> Redis:
    """Cliente sin reintentos y con esperas cortas: si Redis cae, Postgres responde antes."""
    return Redis.from_url(
        url,
        socket_connect_timeout=ESPERA_REDIS_S,
        socket_timeout=ESPERA_REDIS_S,
        retry=Retry(NoBackoff(), 0),
    )


class CacheGeocodificacion:
    """Redis delante, como caché rápida, y Postgres detrás, como caché persistente.

    Si Redis falla, sigue funcionando solo con Postgres.
    """

    def __init__(
        self, sesiones: sessionmaker[Session], redis: Redis, prefijo: str = "geocode:"
    ) -> None:
        self._sesiones = sesiones
        self._redis = redis
        self._prefijo = prefijo

    def obtener(self, clave: str) -> Ubicacion | None:
        if (ubicacion := self._leer_redis(clave)) is not None:
            return ubicacion
        with self._sesiones() as sesion:
            fila = sesion.get(GeocodeCache, clave)
            if fila is None:
                return None
            ubicacion = Ubicacion(direccion=fila.direccion, lat=fila.lat, lon=fila.lon)
        self._escribir_redis(clave, ubicacion)
        return ubicacion

    def guardar(self, clave: str, ubicacion: Ubicacion) -> None:
        valores = asdict(ubicacion)
        with self._sesiones.begin() as sesion:
            sesion.execute(
                insert(GeocodeCache)
                .values(clave=clave, **valores)
                .on_conflict_do_update(
                    index_elements=[GeocodeCache.clave],
                    set_={**valores, "actualizado_en": func.now()},
                )
            )
        self._escribir_redis(clave, ubicacion)

    def _leer_redis(self, clave: str) -> Ubicacion | None:
        try:
            valor = self._redis.get(self._prefijo + clave)
        except RedisError as error:
            log.warning("Redis no disponible al leer la caché: %s", type(error).__name__)
            return None
        if not isinstance(valor, bytes | str):
            return None
        try:
            return Ubicacion(**json.loads(valor))
        except (ValueError, TypeError):
            return None

    def _escribir_redis(self, clave: str, ubicacion: Ubicacion) -> None:
        try:
            self._redis.set(
                self._prefijo + clave, json.dumps(asdict(ubicacion)), ex=CADUCIDAD_REDIS_S
            )
        except RedisError as error:
            log.warning("Redis no disponible al escribir la caché: %s", type(error).__name__)
