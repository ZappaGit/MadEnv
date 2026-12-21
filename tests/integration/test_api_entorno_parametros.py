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
from app.services.capas import (
    CAPA_APARCABICIS,
    CAPA_APARCAMIENTOS_EMT,
    CAPA_BICIPARKS_EMT,
    CAPA_CENTROS_EDUCATIVOS,
    CAPA_CENTROS_SALUD,
    CAPA_ESTACIONES_BICIMAD,
    CAPA_PARADAS_EMT,
    CAPA_POIS,
    CAPA_ZONAS_VERDES,
)
from app.services.geocoder import URL_CARTOCIUDAD_CANDIDATES
from app.services.importacion import importar, importar_contenido, normalizar_capa
from app.services.normalizer import EquipamientoNormalizado
from tests.integration.test_api_entorno import CacheEnMemoria, respuesta_con_portal_en

pytestmark = pytest.mark.integration

CARPETA_CAPAS = Path(__file__).resolve().parents[1] / "fixtures" / "capas"
MUESTRA_SALUD = (CARPETA_CAPAS / "centros_salud_muestra.geo").read_bytes()
MUESTRA_PARQUES = (CARPETA_CAPAS / "zonas_verdes_muestra.geo").read_bytes()
MUESTRA_MUSEOS = (CARPETA_CAPAS / "museos_muestra.geo").read_bytes()
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION_PRUEBA = "calle mayor 1 madrid"
# Portal junto al Centro de Salud Abrantes (dato real de la muestra).
PORTAL_LAT = 40.381081043385464
PORTAL_LON = -3.727450083546552
# Colegio sintético a ~556 m del portal (0,005 grados de latitud): entre 500 y 1000 m.
COLEGIO_SINTETICO = EquipamientoNormalizado(
    id_externo="sintetico-colegio-556m",
    categoria="colegio",
    nombre="Colegio sintético a 556 m",
    lat=PORTAL_LAT + 0.005,
    lon=PORTAL_LON,
)


@pytest.fixture
def cliente_con_capas(session: Session) -> Iterator[TestClient]:
    importar_contenido(session, MUESTRA_SALUD, CAPA_CENTROS_SALUD, DESCARGADO_EN)
    importar(
        session,
        [COLEGIO_SINTETICO],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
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


def _consultar(cliente: TestClient, **parametros: object) -> httpx.Response:
    return cliente.get("/entorno", params={"direccion": DIRECCION_PRUEBA, **parametros})


@respx.mock
def test_entorno_sin_categorias_devuelve_todas_las_categorias_con_resultados(
    cliente_con_capas: TestClient,
):
    # Arrange
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas)

    # Assert
    assert respuesta.status_code == 200
    assert set(respuesta.json()["categorias"]) == {"centro_salud", "colegio"}


@respx.mock
def test_entorno_con_categorias_devuelve_solo_la_categoria_pedida(
    cliente_con_capas: TestClient,
):
    # Arrange
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas, categorias="colegio")

    # Assert
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert set(cuerpo["categorias"]) == {"colegio"}
    assert [e["nombre"] for e in cuerpo["categorias"]["colegio"]["hasta_1000_m"]] == [
        COLEGIO_SINTETICO.nombre
    ]


@respx.mock
def test_entorno_admite_varias_categorias_separadas_por_comas(cliente_con_capas: TestClient):
    # Arrange
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas, categorias="centro_salud,colegio")

    # Assert
    assert set(respuesta.json()["categorias"]) == {"centro_salud", "colegio"}


@respx.mock
def test_entorno_categoria_pedida_sin_resultados_aparece_con_anillos_vacios(
    cliente_con_capas: TestClient,
):
    # Arrange: con radio 300 m el colegio (556 m) queda fuera
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas, categorias="colegio", radio=300)

    # Assert
    assert respuesta.status_code == 200
    assert respuesta.json()["categorias"] == {"colegio": {"hasta_500_m": [], "hasta_1000_m": []}}


@respx.mock
def test_entorno_rechaza_una_categoria_que_no_existe_en_el_catalogo(
    cliente_con_capas: TestClient,
):
    # Arrange
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas, categorias="gimnasio")

    # Assert
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "parametro_no_valido"


@respx.mock
def test_entorno_radio_por_defecto_es_1000_metros(cliente_con_capas: TestClient):
    # Arrange
    _mockear_portal()

    # Act
    cuerpo = _consultar(cliente_con_capas).json()

    # Assert
    assert cuerpo["radios_m"] == [500, 1000]
    assert [e["nombre"] for e in cuerpo["categorias"]["colegio"]["hasta_1000_m"]] == [
        COLEGIO_SINTETICO.nombre
    ]


@respx.mock
def test_entorno_radio_acota_los_anillos_al_radio_pedido(cliente_con_capas: TestClient):
    # Arrange: con radio 600 m el colegio (556 m) entra en el anillo de 1000 m, pero no en el
    # de 500 m, y el centro de salud (0 m) entra en ambos
    _mockear_portal()

    # Act
    cuerpo = _consultar(cliente_con_capas, radio=600).json()

    # Assert
    assert cuerpo["radios_m"] == [500, 600]
    assert [e["nombre"] for e in cuerpo["categorias"]["colegio"]["hasta_1000_m"]] == [
        COLEGIO_SINTETICO.nombre
    ]
    assert cuerpo["categorias"]["colegio"]["hasta_500_m"] == []


@pytest.mark.parametrize("radio", [0, 1001])
@respx.mock
def test_entorno_rechaza_un_radio_fuera_del_rango_permitido(
    cliente_con_capas: TestClient, radio: int
):
    # Arrange
    _mockear_portal()

    # Act
    respuesta = _consultar(cliente_con_capas, radio=radio)

    # Assert
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "parametro_no_valido"


# Portal junto al parque Jardines Gregorio Ordóñez (dato real de la muestra de zonas verdes).
PORTAL_PARQUE_LAT = 40.43346186779773
PORTAL_PARQUE_LON = -3.6785954778654113


@respx.mock
def test_entorno_categoria_zona_verde_devuelve_solo_parques(session: Session):
    # Arrange: un parque real junto al portal y un colegio sintético a ~556 m
    importar_contenido(session, MUESTRA_PARQUES, CAPA_ZONAS_VERDES, DESCARGADO_EN)
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-parque",
                categoria="colegio",
                nombre="Colegio sintético junto al parque",
                lat=PORTAL_PARQUE_LAT + 0.005,
                lon=PORTAL_PARQUE_LON,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=respuesta_con_portal_en(PORTAL_PARQUE_LAT, PORTAL_PARQUE_LON)
        )
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="zona_verde").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"zona_verde", "colegio"}
    assert set(con_filtro["categorias"]) == {"zona_verde"}
    nombres = [e["nombre"] for e in con_filtro["categorias"]["zona_verde"]["hasta_500_m"]]
    assert "Jardines Gregorio Ordóñez" in nombres


# Portal junto a la Casa Museo Lope de Vega (dato real de la muestra de POIs).
PORTAL_MUSEO_LAT = 40.41436862259971
PORTAL_MUSEO_LON = -3.6974667215860615


@respx.mock
def test_entorno_categoria_museo_devuelve_solo_museos(session: Session):
    # Arrange: un museo real junto al portal y un colegio sintético a ~556 m
    importar_contenido(session, MUESTRA_MUSEOS, CAPA_POIS, DESCARGADO_EN)
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-museo",
                categoria="colegio",
                nombre="Colegio sintético junto al museo",
                lat=PORTAL_MUSEO_LAT + 0.005,
                lon=PORTAL_MUSEO_LON,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=respuesta_con_portal_en(PORTAL_MUSEO_LAT, PORTAL_MUSEO_LON)
        )
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="museo").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"museo", "colegio"}
    assert set(con_filtro["categorias"]) == {"museo"}
    nombres = [e["nombre"] for e in con_filtro["categorias"]["museo"]["hasta_500_m"]]
    assert "Casa Museo Lope de Vega" in nombres


@respx.mock
def test_entorno_con_categoria_centro_salud_devuelve_solo_centros_de_salud(
    cliente_con_capas: TestClient,
):
    # Arrange: el colegio sintético está a ~556 m y el centro de salud Abrantes en el portal
    _mockear_portal()

    # Act
    cuerpo = _consultar(cliente_con_capas, categorias="centro_salud").json()

    # Assert
    assert set(cuerpo["categorias"]) == {"centro_salud"}
    nombres_500 = [e["nombre"] for e in cuerpo["categorias"]["centro_salud"]["hasta_500_m"]]
    assert "Centro de Salud Abrantes" in nombres_500


# Portal junto a la estación 1 - Metro Sol de BiciMAD (dato real de la muestra).
PORTAL_BICIMAD_LAT = 40.416465
PORTAL_BICIMAD_LON = -3.7054098


@respx.mock
def test_entorno_categoria_estacion_bicimad_devuelve_solo_estaciones(session: Session):
    # Arrange: una estación real junto al portal y un colegio sintético a ~556 m
    importar_contenido(
        session,
        (CARPETA_CAPAS / "estaciones_bicimad_muestra.geojson").read_bytes(),
        CAPA_ESTACIONES_BICIMAD,
        DESCARGADO_EN,
    )
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-bicimad",
                categoria="colegio",
                nombre="Colegio sintético junto a BiciMAD",
                lat=PORTAL_BICIMAD_LAT + 0.005,
                lon=PORTAL_BICIMAD_LON,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=respuesta_con_portal_en(PORTAL_BICIMAD_LAT, PORTAL_BICIMAD_LON)
        )
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="estacion_bicimad").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"estacion_bicimad", "colegio"}
    assert set(con_filtro["categorias"]) == {"estacion_bicimad"}
    nombres = [e["nombre"] for e in con_filtro["categorias"]["estacion_bicimad"]["hasta_500_m"]]
    assert "1 - Metro Sol" in nombres


# Portal junto a un aparcabicis municipal real (primera fila de la muestra).
PORTAL_APARCABICIS_LAT = 40.41976228
PORTAL_APARCABICIS_LON = -3.70807759


@respx.mock
def test_entorno_categoria_aparcabicis_devuelve_solo_aparcabicis(session: Session):
    # Arrange: un aparcabicis real junto al portal y un colegio sintético a ~556 m
    importar_contenido(
        session,
        (CARPETA_CAPAS / "aparcabicis_muestra.csv").read_bytes(),
        CAPA_APARCABICIS,
        DESCARGADO_EN,
    )
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-aparcabicis",
                categoria="colegio",
                nombre="Colegio sintético junto a aparcabicis",
                lat=PORTAL_APARCABICIS_LAT + 0.005,
                lon=PORTAL_APARCABICIS_LON,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=respuesta_con_portal_en(PORTAL_APARCABICIS_LAT, PORTAL_APARCABICIS_LON)
        )
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="aparcabicis").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"aparcabicis", "colegio"}
    assert set(con_filtro["categorias"]) == {"aparcabicis"}


@respx.mock
def test_entorno_categoria_bicipark_emt_devuelve_solo_biciparks(session: Session):
    # Arrange: un bicipark EMT real junto al portal y un colegio sintético a ~556 m
    importar_contenido(
        session,
        (CARPETA_CAPAS / "biciparks_emt_muestra.csv").read_bytes(),
        CAPA_BICIPARKS_EMT,
        DESCARGADO_EN,
    )
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-bicipark",
                categoria="colegio",
                nombre="Colegio sintético junto a bicipark",
                lat=40.425608 + 0.005,
                lon=-3.693698,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=respuesta_con_portal_en(40.425608, -3.693698))
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="bicipark_emt").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"bicipark_emt", "colegio"}
    assert set(con_filtro["categorias"]) == {"bicipark_emt"}


@respx.mock
def test_entorno_categoria_parada_emt_devuelve_solo_paradas(session: Session):
    # Arrange: la parada 716 real junto al portal y un colegio sintético a ~556 m
    paradas = normalizar_capa(
        (CARPETA_CAPAS / "paradas_emt_muestra.csv").read_bytes(), CAPA_PARADAS_EMT
    )
    parada = next(e for e in paradas.equipamientos if e.id_externo == "716")
    importar_contenido(
        session,
        (CARPETA_CAPAS / "paradas_emt_muestra.csv").read_bytes(),
        CAPA_PARADAS_EMT,
        DESCARGADO_EN,
    )
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-parada",
                categoria="colegio",
                nombre="Colegio sintético junto a una parada",
                lat=parada.lat + 0.005,
                lon=parada.lon,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=respuesta_con_portal_en(parada.lat, parada.lon))
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="parada_emt").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"parada_emt", "colegio"}
    assert set(con_filtro["categorias"]) == {"parada_emt"}
    nombres = [e["nombre"] for e in con_filtro["categorias"]["parada_emt"]["hasta_500_m"]]
    assert "Cartagena-López de Hoyos" in nombres


@respx.mock
def test_entorno_categoria_aparcamiento_emt_devuelve_solo_aparcamientos(session: Session):
    # Arrange: el aparcamiento 5 real junto al portal y un colegio sintético a ~556 m
    aparcamientos = normalizar_capa(
        (CARPETA_CAPAS / "aparcamientos_emt_muestra.geojson").read_bytes(), CAPA_APARCAMIENTOS_EMT
    )
    aparcamiento = next(e for e in aparcamientos.equipamientos if e.id_externo == "5")
    importar_contenido(
        session,
        (CARPETA_CAPAS / "aparcamientos_emt_muestra.geojson").read_bytes(),
        CAPA_APARCAMIENTOS_EMT,
        DESCARGADO_EN,
    )
    importar(
        session,
        [
            EquipamientoNormalizado(
                id_externo="sintetico-colegio-aparcamiento",
                categoria="colegio",
                nombre="Colegio sintético junto a un aparcamiento",
                lat=aparcamiento.lat + 0.005,
                lon=aparcamiento.lon,
            )
        ],
        CAPA_CENTROS_EDUCATIVOS.fuente,
        CAPA_CENTROS_EDUCATIVOS.licencia,
        DESCARGADO_EN,
    )
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(
            200, json=respuesta_con_portal_en(aparcamiento.lat, aparcamiento.lon)
        )
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    try:
        with TestClient(app) as cliente:
            # Act
            sin_filtro = _consultar(cliente).json()
            con_filtro = _consultar(cliente, categorias="aparcamiento_emt").json()
    finally:
        app.dependency_overrides.clear()

    # Assert
    assert set(sin_filtro["categorias"]) == {"aparcamiento_emt", "colegio"}
    assert set(con_filtro["categorias"]) == {"aparcamiento_emt"}
