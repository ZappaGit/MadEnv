import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.api.seguridad import exigir_clave_api
from app.main import app
from app.services.cache_geocodificacion import obtener_cache
from app.services.geocoder import URL_CARTOCIUDAD_CANDIDATES, Coordenadas

CARPETA_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "cartociudad"


def cargar_fixture(nombre: str) -> Any:
    return json.loads((CARPETA_FIXTURES / nombre).read_text(encoding="utf-8"))


class CacheEnMemoria:
    def __init__(self) -> None:
        self.datos: dict[str, Coordenadas] = {}

    def obtener(self, clave: str) -> Coordenadas | None:
        return self.datos.get(clave)

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        self.datos[clave] = coordenadas


@pytest.fixture
def cliente_api() -> Iterator[TestClient]:
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@respx.mock
def test_geocodificar_responde_200_con_las_coordenadas(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_madrid.json"))
    )

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "calle mayor 1 madrid"})

    # Assert
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["direccion"] == "CALLE MAYOR 1, Madrid"
    assert cuerpo["lat"] == pytest.approx(40.416461059323886)


@respx.mock
def test_geocodificar_responde_422_ambigua_con_sugerencia_y_candidatos(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_sin_numero.json"))
    )

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "calle mayor madrid"})

    # Assert
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "direccion_ambigua"
    assert cuerpo["sugerencia"]
    assert len(cuerpo["candidatos"]) > 0
    assert set(cuerpo["candidatos"][0]) == {"direccion", "tipo"}


@respx.mock
def test_geocodificar_responde_422_no_encontrada_con_sugerencia(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("sin_resultados.json"))
    )

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "xqzvbnwq kjhsdf"})

    # Assert
    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "direccion_no_encontrada"
    assert cuerpo["sugerencia"]
    assert cuerpo["candidatos"] == []


@respx.mock
def test_geocodificar_responde_422_fuera_de_madrid(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_getafe.json"))
    )

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "calle mayor 1 getafe"})

    # Assert
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "fuera_de_madrid"


@respx.mock
def test_geocodificar_responde_502_si_el_proveedor_falla(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(503))

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "calle mayor 1 madrid"})

    # Assert
    assert respuesta.status_code == 502
    assert respuesta.json()["codigo"] == "proveedor_no_disponible"


@respx.mock
def test_geocodificar_responde_502_si_hay_timeout(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(side_effect=httpx.ReadTimeout("tiempo agotado"))

    # Act
    respuesta = cliente_api.get("/geocodificar", params={"direccion": "calle mayor 1 madrid"})

    # Assert
    assert respuesta.status_code == 502
