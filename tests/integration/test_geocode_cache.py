import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.geocode_cache import GeocodeCache
from app.repositories.geocode_cache import CachePostgres
from app.services.geocoder import (
    URL_CARTOCIUDAD_CANDIDATES,
    Coordenadas,
    ErrorProveedor,
    geocodificar,
)

pytestmark = pytest.mark.integration

CARPETA_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "cartociudad"
CLAVE_CALLE_MAYOR = "CALLE MAYOR 1 MADRID"
COORDENADAS = Coordenadas(
    lat=40.416461, lon=-3.704658, direccion="CALLE MAYOR 1, Madrid", id_cartociudad="13.PV.1"
)


def cargar_fixture(nombre: str) -> Any:
    return json.loads((CARPETA_FIXTURES / nombre).read_text(encoding="utf-8"))


@pytest.fixture
def sesion_sin_calle_mayor(session: Session) -> Session:
    # La tabla es compartida con el entorno local: la clave se borra solo dentro de la
    # transacción del test, que se revierte al final, así que no se pierde ningún dato real.
    session.execute(delete(GeocodeCache).where(GeocodeCache.clave == CLAVE_CALLE_MAYOR))
    return session


def test_cache_postgres_devuelve_lo_guardado(sesion_sin_calle_mayor: Session):
    # Arrange
    session = sesion_sin_calle_mayor
    cache = CachePostgres(session)

    # Act
    cache.guardar(CLAVE_CALLE_MAYOR, COORDENADAS)
    session.flush()

    # Assert
    assert cache.obtener(CLAVE_CALLE_MAYOR) == COORDENADAS


def test_cache_postgres_devuelve_none_si_la_clave_no_existe(session: Session):
    # Arrange
    cache = CachePostgres(session)

    # Act
    resultado = cache.obtener("NO EXISTE")

    # Assert
    assert resultado is None


@respx.mock
def test_segunda_geocodificacion_de_la_misma_direccion_no_sale_a_la_red(
    sesion_sin_calle_mayor: Session,
):
    # Arrange
    session = sesion_sin_calle_mayor
    cache = CachePostgres(session)
    ruta = respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_madrid.json"))
    )
    with httpx.Client() as cliente:
        primera = geocodificar("calle mayor 1 madrid", cliente, cache)
        session.flush()

        # Act
        segunda = geocodificar("Calle  Mayor 1, Madrid", cliente, cache)

    # Assert
    assert segunda == primera
    assert ruta.call_count == 1


@respx.mock
def test_errores_del_proveedor_no_se_guardan_y_vuelven_a_consultarse(
    sesion_sin_calle_mayor: Session,
):
    # Arrange
    cache = CachePostgres(sesion_sin_calle_mayor)
    ruta = respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(503))

    # Act
    with httpx.Client() as cliente:
        for _ in range(2):
            with pytest.raises(ErrorProveedor):
                geocodificar("calle mayor 1 madrid", cliente, cache)

    # Assert
    assert ruta.call_count == 2
