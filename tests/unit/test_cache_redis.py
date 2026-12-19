import pytest
import redis
from fakeredis import FakeRedis

from app.services.cache_geocodificacion import CacheEnCapas
from app.services.cache_redis import CacheRedis
from app.services.geocoder import Coordenadas

COORDENADAS = Coordenadas(
    lat=40.416461, lon=-3.704658, direccion="CALLE MAYOR 1, Madrid", id_cartociudad="13.PV.1"
)


class RedisCaido:
    def get(self, clave: str) -> None:
        raise redis.ConnectionError("Redis no responde")

    def set(self, clave: str, valor: str, ex: int) -> None:
        raise redis.ConnectionError("Redis no responde")


class CacheFalsa:
    def __init__(self, datos: dict[str, Coordenadas] | None = None) -> None:
        self.datos = dict(datos or {})
        self.consultas = 0

    def obtener(self, clave: str) -> Coordenadas | None:
        self.consultas += 1
        return self.datos.get(clave)

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        self.datos[clave] = coordenadas


def test_cache_redis_devuelve_lo_guardado():
    # Arrange
    cache = CacheRedis(FakeRedis(), ttl_s=60)

    # Act
    cache.guardar("CALLE MAYOR 1 MADRID", COORDENADAS)

    # Assert
    assert cache.obtener("CALLE MAYOR 1 MADRID") == COORDENADAS


def test_cache_redis_devuelve_none_si_la_clave_no_existe():
    # Arrange
    cache = CacheRedis(FakeRedis(), ttl_s=60)

    # Act
    resultado = cache.obtener("NO EXISTE")

    # Assert
    assert resultado is None


def test_cache_redis_aplica_el_ttl_configurado():
    # Arrange
    cliente = FakeRedis()
    cache = CacheRedis(cliente, ttl_s=120)

    # Act
    cache.guardar("CALLE MAYOR 1 MADRID", COORDENADAS)

    # Assert
    assert 0 < cliente.ttl("geocode:CALLE MAYOR 1 MADRID") <= 120


def test_cache_redis_degrada_a_cache_vacia_si_redis_no_responde():
    # Arrange
    cache = CacheRedis(RedisCaido(), ttl_s=60)

    # Act
    resultado = cache.obtener("CALLE MAYOR 1 MADRID")
    cache.guardar("CALLE MAYOR 1 MADRID", COORDENADAS)

    # Assert
    assert resultado is None


def test_cache_en_capas_no_consulta_la_persistente_si_la_rapida_acierta():
    # Arrange
    rapida = CacheFalsa({"CLAVE": COORDENADAS})
    persistente = CacheFalsa()
    cache = CacheEnCapas(rapida=rapida, persistente=persistente)

    # Act
    resultado = cache.obtener("CLAVE")

    # Assert
    assert resultado == COORDENADAS
    assert persistente.consultas == 0


def test_cache_en_capas_rellena_la_rapida_cuando_solo_acierta_la_persistente():
    # Arrange
    rapida = CacheFalsa()
    persistente = CacheFalsa({"CLAVE": COORDENADAS})
    cache = CacheEnCapas(rapida=rapida, persistente=persistente)

    # Act
    cache.obtener("CLAVE")

    # Assert
    assert rapida.datos == {"CLAVE": COORDENADAS}


def test_cache_en_capas_guarda_en_ambas_capas():
    # Arrange
    rapida = CacheFalsa()
    persistente = CacheFalsa()
    cache = CacheEnCapas(rapida=rapida, persistente=persistente)

    # Act
    cache.guardar("CLAVE", COORDENADAS)

    # Assert
    assert rapida.datos == {"CLAVE": COORDENADAS}
    assert persistente.datos == {"CLAVE": COORDENADAS}


@pytest.mark.parametrize("acierto", [True, False])
def test_cache_en_capas_funciona_aunque_la_rapida_este_caida(acierto: bool):
    # Arrange
    datos = {"CLAVE": COORDENADAS} if acierto else {}
    persistente = CacheFalsa(datos)
    cache = CacheEnCapas(rapida=CacheRedis(RedisCaido(), ttl_s=60), persistente=persistente)

    # Act
    resultado = cache.obtener("CLAVE")

    # Assert
    assert resultado == (COORDENADAS if acierto else None)
