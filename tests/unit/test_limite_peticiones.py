import logging
from typing import Any

import fakeredis
import pytest
import redis

from app.services.limite_peticiones import LimitadorPeticiones

VENTANA_S = 60
LIMITE = 2


class Reloj:
    def __init__(self, instante: float) -> None:
        self.instante = instante

    def __call__(self) -> float:
        return self.instante


class RedisCaido:
    def incr(self, clave: str) -> Any:
        raise redis.ConnectionError("Redis no responde")

    def expire(self, clave: str, segundos: int) -> Any:
        raise redis.ConnectionError("Redis no responde")


@pytest.fixture
def reloj() -> Reloj:
    return Reloj(instante=1_000.0)


@pytest.fixture
def limitador(reloj: Reloj) -> LimitadorPeticiones:
    return LimitadorPeticiones(
        fakeredis.FakeRedis(), limite=LIMITE, ventana_s=VENTANA_S, reloj=reloj
    )


def test_permite_hasta_el_limite_y_luego_bloquea(limitador: LimitadorPeticiones):
    # Act
    resultados = [limitador.consumir("hash-a") for _ in range(LIMITE + 1)]

    # Assert
    assert [r.permitida for r in resultados] == [True] * LIMITE + [False]
    assert 1 <= resultados[-1].reintento_en_s <= VENTANA_S


def test_una_ventana_nueva_restablece_el_contador(limitador: LimitadorPeticiones, reloj: Reloj):
    # Arrange
    for _ in range(LIMITE):
        limitador.consumir("hash-a")
    reloj.instante += VENTANA_S

    # Act
    resultado = limitador.consumir("hash-a")

    # Assert
    assert resultado.permitida


def test_cada_clave_tiene_su_propio_contador(limitador: LimitadorPeticiones):
    # Arrange
    for _ in range(LIMITE):
        limitador.consumir("hash-a")

    # Act
    resultado = limitador.consumir("hash-b")

    # Assert
    assert resultado.permitida


def test_si_redis_falla_la_peticion_se_permite_y_se_registra(
    caplog: pytest.LogCaptureFixture, reloj: Reloj
):
    # Arrange
    caplog.set_level(logging.WARNING, logger="app.services.limite_peticiones")
    limitador = LimitadorPeticiones(RedisCaido(), limite=LIMITE, ventana_s=VENTANA_S, reloj=reloj)

    # Act
    resultado = limitador.consumir("hash-a")

    # Assert: el límite protege de abusos, no es una barrera de seguridad; ver ADR 0009.
    assert resultado.permitida
    assert "Redis no disponible" in caplog.text
