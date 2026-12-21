from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.errores import ErrorRespuesta
from app.api.seguridad import exigir_clave_api
from app.db import get_session
from app.main import app
from app.services.cache_geocodificacion import obtener_cache

RUTAS_CON_DIRECCION = ["/entorno", "/geocodificar"]
DIRECCION_DEMASIADO_LARGA = "x" * 201


class CacheNula:
    def obtener(self, clave: str) -> None:
        return None

    def guardar(self, clave: str, coordenadas: object) -> None:
        return None


@pytest.fixture
def cliente_sin_base_de_datos() -> Iterator[TestClient]:
    # La validación de parámetros ocurre antes de tocar la base: no hace falta PostGIS aquí.
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheNula
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@pytest.mark.parametrize("ruta", RUTAS_CON_DIRECCION)
def test_direccion_vacia_devuelve_422_con_el_sobre_de_error(
    cliente_sin_base_de_datos: TestClient, ruta: str
):
    # Act
    respuesta = cliente_sin_base_de_datos.get(ruta, params={"direccion": ""})

    # Assert
    assert respuesta.status_code == 422
    cuerpo = ErrorRespuesta.model_validate(respuesta.json())
    assert cuerpo.codigo == "parametro_no_valido"
    assert cuerpo.candidatos == []


@pytest.mark.parametrize("ruta", RUTAS_CON_DIRECCION)
def test_direccion_demasiado_larga_devuelve_422_con_el_sobre_de_error(
    cliente_sin_base_de_datos: TestClient, ruta: str
):
    # Act
    respuesta = cliente_sin_base_de_datos.get(ruta, params={"direccion": DIRECCION_DEMASIADO_LARGA})

    # Assert
    assert respuesta.status_code == 422
    assert ErrorRespuesta.model_validate(respuesta.json()).codigo == "parametro_no_valido"


@pytest.mark.parametrize("ruta", RUTAS_CON_DIRECCION)
def test_parametro_no_valido_no_filtra_el_detalle_interno_de_fastapi(
    cliente_sin_base_de_datos: TestClient, ruta: str
):
    # Act
    respuesta = cliente_sin_base_de_datos.get(ruta, params={"direccion": ""})

    # Assert
    assert "detail" not in respuesta.json()
    assert "string_too_short" not in respuesta.text
