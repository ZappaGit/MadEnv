import logging
import time

from sqlalchemy import text

from app.repositories.geocode_cache import CacheGeocodificacion, crear_redis
from app.services.direcciones import Ubicacion

CLAVE = "CALLE DE ALCALA, 50"
UBICACION = Ubicacion(direccion="CALLE ALCALÁ 50, Madrid", lat=40.4185, lon=-3.6957)


def test_una_clave_desconocida_no_esta_en_cache(cache):
    assert cache.obtener(CLAVE) is None


def test_devuelve_lo_guardado(cache):
    cache.guardar(CLAVE, UBICACION)

    assert cache.obtener(CLAVE) == UBICACION


def test_guardar_dos_veces_actualiza_sin_duplicar(cache, sesiones):
    otra = Ubicacion(direccion="otra", lat=40.0, lon=-3.0)
    cache.guardar(CLAVE, UBICACION)
    cache.guardar(CLAVE, otra)

    assert cache.obtener(CLAVE) == otra
    with sesiones() as sesion:
        assert sesion.scalar(text("SELECT count(*) FROM geocode_cache")) == 1


def test_postgres_responde_si_redis_se_ha_vaciado_y_lo_rellena(cache, redis, prefijo, sesiones):
    cache.guardar(CLAVE, UBICACION)
    redis.delete(prefijo + CLAVE)

    assert cache.obtener(CLAVE) == UBICACION
    assert redis.exists(prefijo + CLAVE)


def test_redis_responde_sin_consultar_postgres(cache, sesiones):
    cache.guardar(CLAVE, UBICACION)
    with sesiones.begin() as sesion:
        sesion.execute(text("TRUNCATE geocode_cache"))

    assert cache.obtener(CLAVE) == UBICACION


def test_las_claves_de_redis_caducan(cache, redis, prefijo):
    cache.guardar(CLAVE, UBICACION)

    assert 0 < redis.ttl(prefijo + CLAVE) <= 86_400


def test_un_valor_ilegible_en_redis_se_ignora(cache, redis, prefijo):
    cache.guardar(CLAVE, UBICACION)
    redis.set(prefijo + CLAVE, '{"formato": "antiguo"}')

    assert cache.obtener(CLAVE) == UBICACION


def test_si_redis_no_responde_la_cache_sigue_funcionando(sesiones, caplog):
    cache = CacheGeocodificacion(sesiones, crear_redis("redis://localhost:1/0"))
    inicio = time.monotonic()

    with caplog.at_level(logging.WARNING):
        cache.guardar(CLAVE, UBICACION)
        assert cache.obtener(CLAVE) == UBICACION

    assert time.monotonic() - inicio < 2  # sin los reintentos de serie del cliente
    assert "Redis" in caplog.text
    assert CLAVE not in caplog.text  # las direcciones no van a los logs
