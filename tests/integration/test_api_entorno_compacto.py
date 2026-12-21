from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.seguridad import exigir_clave_api
from app.db import get_session
from app.main import app
from app.services.cache_geocodificacion import obtener_cache
from app.services.capas import CAPA_CENTROS_SALUD
from app.services.geocoder import URL_CARTOCIUDAD_CANDIDATES
from app.services.importacion import importar, importar_contenido
from app.services.normalizer import EquipamientoNormalizado
from tests.integration.test_api_entorno import CacheEnMemoria, respuesta_con_portal_en

pytestmark = pytest.mark.integration

CARPETA_CAPAS = Path(__file__).resolve().parents[1] / "fixtures" / "capas"
MUESTRA_SALUD = (CARPETA_CAPAS / "centros_salud_muestra.geo").read_bytes()
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION_PRUEBA = "calle mayor 1 madrid"
FUENTE_SINTETICA = "Fuente sintética"
LICENCIA_SINTETICA = "CC BY 4.0"
PORTAL_LAT = 40.381081043385464
PORTAL_LON = -3.727450083546552
# Tres colegios sintéticos a distintas distancias del portal, todos dentro de 500 m.
COLEGIOS_SINTETICOS = [
    EquipamientoNormalizado(
        id_externo=f"sintetico-colegio-{indice}",
        categoria="colegio",
        nombre=f"Colegio sintético {indice}",
        lat=PORTAL_LAT + 0.0005 * indice,
        lon=PORTAL_LON,
    )
    for indice in range(1, 4)
]


@pytest.fixture
def cliente_compacto(session: Session) -> Iterator[TestClient]:
    importar_contenido(session, MUESTRA_SALUD, CAPA_CENTROS_SALUD, DESCARGADO_EN)
    importar(session, COLEGIOS_SINTETICOS, FUENTE_SINTETICA, LICENCIA_SINTETICA, DESCARGADO_EN)
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def _mockear_portal() -> None:
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=respuesta_con_portal_en(PORTAL_LAT, PORTAL_LON))
    )


@respx.mock
def test_limite_acota_el_numero_de_elementos_por_anillo(cliente_compacto: TestClient):
    # Arrange
    _mockear_portal()

    # Act
    cuerpo = cliente_compacto.get(
        "/entorno", params={"direccion": DIRECCION_PRUEBA, "limite": 1}
    ).json()

    # Assert
    colegios = cuerpo["categorias"]["colegio"]
    assert len(colegios["hasta_500_m"]) == 1
    assert len(colegios["hasta_1000_m"]) == 1


@respx.mock
def test_limite_por_defecto_no_recorta_un_resultado_pequeno(cliente_compacto: TestClient):
    # Arrange
    _mockear_portal()

    # Act
    cuerpo = cliente_compacto.get("/entorno", params={"direccion": DIRECCION_PRUEBA}).json()

    # Assert
    assert len(cuerpo["categorias"]["colegio"]["hasta_500_m"]) == len(COLEGIOS_SINTETICOS)


@pytest.mark.parametrize("limite", [0, 101])
def test_limite_fuera_de_rango_devuelve_422(cliente_compacto: TestClient, limite: int):
    # Act
    respuesta = cliente_compacto.get(
        "/entorno", params={"direccion": DIRECCION_PRUEBA, "limite": limite}
    )

    # Assert
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "parametro_no_valido"


@respx.mock
def test_compacto_quita_los_campos_por_elemento_y_lista_las_fuentes(
    cliente_compacto: TestClient,
):
    # Arrange
    _mockear_portal()

    # Act
    cuerpo = cliente_compacto.get(
        "/entorno",
        params={"direccion": DIRECCION_PRUEBA, "compacto": True, "categorias": "colegio"},
    ).json()

    # Assert
    elemento = cuerpo["categorias"]["colegio"]["hasta_500_m"][0]
    assert set(elemento) == {"id", "nombre", "distancia_m"}
    assert cuerpo["fuentes"] == [{"fuente": FUENTE_SINTETICA, "licencia": LICENCIA_SINTETICA}]


@respx.mock
def test_respuesta_completa_mantiene_fuente_y_licencia_por_elemento(
    cliente_compacto: TestClient,
):
    # Arrange
    _mockear_portal()

    # Act
    cuerpo = cliente_compacto.get(
        "/entorno", params={"direccion": DIRECCION_PRUEBA, "categorias": "colegio"}
    ).json()

    # Assert
    elemento = cuerpo["categorias"]["colegio"]["hasta_500_m"][0]
    assert elemento["fuente"] == FUENTE_SINTETICA
    assert elemento["licencia"] == LICENCIA_SINTETICA
    assert elemento["descargado_en"]
    assert cuerpo["fuentes"] == [{"fuente": FUENTE_SINTETICA, "licencia": LICENCIA_SINTETICA}]
