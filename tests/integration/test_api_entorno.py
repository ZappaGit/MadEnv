import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.entorno import EntornoRespuesta
from app.api.seguridad import exigir_clave_api
from app.db import get_session
from app.main import app
from app.services.cache_geocodificacion import obtener_cache
from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.geocoder import URL_CARTOCIUDAD_CANDIDATES, Coordenadas
from app.services.importacion import importar_contenido
from app.services.normalizer import EquipamientoNormalizado, normalizar_feed

pytestmark = pytest.mark.integration

CARPETA_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
MUESTRA = (CARPETA_FIXTURES / "capas" / "centros_educativos_muestra.xml").read_bytes()
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION_PRUEBA = "calle mayor 1 madrid"


class CacheEnMemoria:
    def __init__(self) -> None:
        self.datos: dict[str, Coordenadas] = {}

    def obtener(self, clave: str) -> Coordenadas | None:
        return self.datos.get(clave)

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        self.datos[clave] = coordenadas


def cargar_fixture_cartociudad(nombre: str) -> list[dict[str, Any]]:
    ruta = CARPETA_FIXTURES / "cartociudad" / nombre
    datos: list[dict[str, Any]] = json.loads(ruta.read_text(encoding="utf-8"))
    return datos


def respuesta_con_portal_en(lat: float, lon: float) -> list[dict[str, Any]]:
    # Fixture real de "calle mayor 1 madrid" con las coordenadas del portal movidas a un colegio
    # de la muestra: así la búsqueda por radio tiene un centro cerca sin depender de la red.
    datos = cargar_fixture_cartociudad("calle_mayor_1_madrid.json")
    for candidato in datos:
        if candidato["address"] == "CALLE MAYOR 1, Madrid":
            candidato["lat"] = lat
            candidato["lng"] = lon
    return datos


@pytest.fixture
def colegio_de_la_muestra() -> EquipamientoNormalizado:
    return normalizar_feed(MUESTRA, CAPA_CENTROS_EDUCATIVOS.categorias).equipamientos[0]


@pytest.fixture
def cliente_api(session: Session) -> Iterator[TestClient]:
    importar_contenido(session, MUESTRA, CAPA_CENTROS_EDUCATIVOS, DESCARGADO_EN)
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


@respx.mock
def test_entorno_devuelve_colegios_agrupados_por_categoria_y_radio(
    cliente_api: TestClient, colegio_de_la_muestra: EquipamientoNormalizado
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200,
            json=respuesta_con_portal_en(colegio_de_la_muestra.lat, colegio_de_la_muestra.lon),
        )
    )

    # Act
    respuesta = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA})

    # Assert
    assert respuesta.status_code == 200
    colegios = respuesta.json()["categorias"]["colegio"]
    nombres_500 = [elemento["nombre"] for elemento in colegios["hasta_500_m"]]
    assert colegio_de_la_muestra.nombre in nombres_500


@respx.mock
def test_entorno_cada_elemento_lleva_fuente_licencia_y_fecha(
    cliente_api: TestClient, colegio_de_la_muestra: EquipamientoNormalizado
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200,
            json=respuesta_con_portal_en(colegio_de_la_muestra.lat, colegio_de_la_muestra.lon),
        )
    )

    # Act
    cuerpo = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA}).json()

    # Assert
    elementos = [
        elemento
        for categoria in cuerpo["categorias"].values()
        for anillo in categoria.values()
        for elemento in anillo
    ]
    assert elementos, "la prueba necesita al menos un equipamiento en el radio"
    for elemento in elementos:
        assert elemento["fuente"] == CAPA_CENTROS_EDUCATIVOS.fuente
        assert elemento["licencia"] == CAPA_CENTROS_EDUCATIVOS.licencia
        assert elemento["descargado_en"]


@respx.mock
def test_entorno_incluye_aviso_de_proximidad_y_distancias_en_linea_recta(
    cliente_api: TestClient, colegio_de_la_muestra: EquipamientoNormalizado
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200,
            json=respuesta_con_portal_en(colegio_de_la_muestra.lat, colegio_de_la_muestra.lon),
        )
    )

    # Act
    cuerpo = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA}).json()

    # Assert
    assert "no un ranking de admisión" in cuerpo["aviso"]
    assert "línea recta" in cuerpo["distancias"]


@respx.mock
def test_entorno_anillo_de_500_es_subconjunto_de_1000_y_respeta_las_distancias(
    cliente_api: TestClient, colegio_de_la_muestra: EquipamientoNormalizado
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200,
            json=respuesta_con_portal_en(colegio_de_la_muestra.lat, colegio_de_la_muestra.lon),
        )
    )

    # Act
    cuerpo = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA}).json()

    # Assert
    for categoria in cuerpo["categorias"].values():
        ids_500 = {elemento["id"] for elemento in categoria["hasta_500_m"]}
        ids_1000 = {elemento["id"] for elemento in categoria["hasta_1000_m"]}
        assert ids_500 <= ids_1000
        assert all(e["distancia_m"] <= 500 for e in categoria["hasta_500_m"])
        assert all(e["distancia_m"] <= 1000 for e in categoria["hasta_1000_m"])


@respx.mock
def test_entorno_respuesta_cumple_el_esquema_del_contrato(
    cliente_api: TestClient, colegio_de_la_muestra: EquipamientoNormalizado
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200,
            json=respuesta_con_portal_en(colegio_de_la_muestra.lat, colegio_de_la_muestra.lon),
        )
    )

    # Act
    cuerpo = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA}).json()

    # Assert
    EntornoRespuesta.model_validate(cuerpo)


@respx.mock
def test_entorno_devuelve_422_si_la_direccion_es_ambigua(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=cargar_fixture_cartociudad("calle_mayor_sin_numero.json")
        )
    )

    # Act
    respuesta = cliente_api.get("/entorno", params={"direccion": "calle mayor madrid"})

    # Assert
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "direccion_ambigua"


@respx.mock
def test_entorno_devuelve_502_si_cartociudad_no_responde(cliente_api: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(503))

    # Act
    respuesta = cliente_api.get("/entorno", params={"direccion": DIRECCION_PRUEBA})

    # Assert
    assert respuesta.status_code == 502


@pytest.mark.parametrize("ruta", ["/entorno", "/geocodificar"])
def test_openapi_documenta_422_y_502_con_ejemplos(cliente_api: TestClient, ruta: str):
    # Arrange / Act
    especificacion = cliente_api.get("/openapi.json").json()

    # Assert
    respuestas = especificacion["paths"][ruta]["get"]["responses"]
    assert "422" in respuestas
    assert "502" in respuestas
    assert "examples" in json.dumps(respuestas["502"])
