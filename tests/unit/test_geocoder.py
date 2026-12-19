import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from app.services.direcciones import normalizar_direccion
from app.services.geocoder import (
    URL_CARTOCIUDAD_CANDIDATES,
    Coordenadas,
    DireccionAmbigua,
    DireccionNoEncontrada,
    ErrorProveedor,
    FueraDeMadrid,
    clasificar_candidatos,
    geocodificar,
)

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
def cliente() -> httpx.Client:
    return httpx.Client()


@respx.mock
def test_geocodificar_devuelve_el_portal_exacto_con_sus_coordenadas(cliente: httpx.Client):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_madrid.json"))
    )

    # Act
    coordenadas = geocodificar("calle mayor 1 madrid", cliente, CacheEnMemoria())

    # Assert
    assert coordenadas.direccion == "CALLE MAYOR 1, Madrid"
    assert coordenadas.lat == pytest.approx(40.416461059323886)
    assert coordenadas.lon == pytest.approx(-3.7046584169537073)


@respx.mock
def test_geocodificar_lanza_ambigua_con_candidatos_si_falta_el_numero(cliente: httpx.Client):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_sin_numero.json"))
    )

    # Act / Assert
    with pytest.raises(DireccionAmbigua) as error:
        geocodificar("calle mayor madrid", cliente, CacheEnMemoria())
    assert error.value.candidatos
    assert error.value.sugerencia


@respx.mock
def test_geocodificar_lanza_no_encontrada_si_el_proveedor_devuelve_lista_vacia(
    cliente: httpx.Client,
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("sin_resultados.json"))
    )

    # Act / Assert
    with pytest.raises(DireccionNoEncontrada):
        geocodificar("xqzvbnwq kjhsdf", cliente, CacheEnMemoria())


@respx.mock
def test_geocodificar_lanza_fuera_de_madrid_si_todos_los_candidatos_son_de_otro_municipio(
    cliente: httpx.Client,
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_getafe.json"))
    )

    # Act / Assert
    with pytest.raises(FueraDeMadrid):
        geocodificar("calle mayor 1 getafe", cliente, CacheEnMemoria())


@respx.mock
def test_geocodificar_lanza_error_proveedor_si_hay_timeout(cliente: httpx.Client):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(side_effect=httpx.ReadTimeout("tiempo agotado"))

    # Act / Assert
    with pytest.raises(ErrorProveedor):
        geocodificar("calle mayor 1 madrid", cliente, CacheEnMemoria())


@respx.mock
def test_geocodificar_lanza_error_proveedor_si_hay_error_de_conexion(cliente: httpx.Client):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(side_effect=httpx.ConnectError("sin red"))

    # Act / Assert
    with pytest.raises(ErrorProveedor):
        geocodificar("calle mayor 1 madrid", cliente, CacheEnMemoria())


@pytest.mark.parametrize("estado", [500, 502, 503])
@respx.mock
def test_geocodificar_lanza_error_proveedor_ante_5xx(cliente: httpx.Client, estado: int):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(estado))

    # Act / Assert
    with pytest.raises(ErrorProveedor):
        geocodificar("calle mayor 1 madrid", cliente, CacheEnMemoria())


@respx.mock
def test_geocodificar_lanza_error_proveedor_si_la_respuesta_no_es_json_valido(
    cliente: httpx.Client,
):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, text="<html>mantenimiento</html>")
    )

    # Act / Assert
    with pytest.raises(ErrorProveedor):
        geocodificar("calle mayor 1 madrid", cliente, CacheEnMemoria())


@respx.mock
def test_geocodificar_no_guarda_en_cache_los_errores_del_proveedor(cliente: httpx.Client):
    # Arrange
    cache = CacheEnMemoria()
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(503))

    # Act
    with pytest.raises(ErrorProveedor):
        geocodificar("calle mayor 1 madrid", cliente, cache)

    # Assert
    assert cache.datos == {}


@respx.mock
def test_geocodificar_no_llama_a_la_red_si_la_direccion_ya_esta_en_cache(cliente: httpx.Client):
    # Arrange
    cache = CacheEnMemoria()
    ruta = respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(
        return_value=httpx.Response(200, json=cargar_fixture("calle_mayor_1_madrid.json"))
    )
    primera = geocodificar("calle mayor 1 madrid", cliente, cache)

    # Act
    segunda = geocodificar("  CALLE   MAYOR 1 MADRID ", cliente, cache)

    # Assert
    assert segunda == primera
    assert ruta.call_count == 1


def test_clasificar_candidatos_reconoce_la_direccion_exacta_aunque_no_se_escriba_madrid():
    # Arrange
    candidatos = cargar_fixture("calle_mayor_1_madrid.json")

    # Act
    coordenadas = clasificar_candidatos(normalizar_direccion("Calle Mayor 1"), candidatos)

    # Assert
    assert coordenadas.id_cartociudad == "13.PV.MUN_280790145199"


def test_clasificar_acepta_la_consulta_sin_tipo_de_via():
    # Arrange
    candidatos = cargar_fixture("calle_mayor_1_madrid.json")

    # Act
    coordenadas = clasificar_candidatos(normalizar_direccion("Mayor 1"), candidatos)

    # Assert
    assert coordenadas.direccion == "CALLE MAYOR 1, Madrid"


def test_clasificar_acepta_la_abreviatura_c_barra():
    # Arrange
    candidatos = cargar_fixture("calle_mayor_1_madrid.json")

    # Act
    coordenadas = clasificar_candidatos(normalizar_direccion("C/ Mayor 1 Madrid"), candidatos)

    # Assert
    assert coordenadas.direccion == "CALLE MAYOR 1, Madrid"


def test_clasificar_sigue_ambigua_si_el_nombre_coincide_con_plaza_y_calle():
    # Arrange
    candidatos = cargar_fixture("mayor_1_madrid_sin_via.json")

    # Act / Assert
    with pytest.raises(DireccionAmbigua):
        clasificar_candidatos(normalizar_direccion("Mayor 1"), candidatos)


def test_clasificar_acepta_gran_via_sin_tipo_de_via_y_no_confunde_las_avenidas():
    # Arrange
    candidatos = cargar_fixture("gran_via_1_madrid.json")

    # Act
    coordenadas = clasificar_candidatos(normalizar_direccion("Gran Vía 1"), candidatos)

    # Assert
    assert coordenadas.direccion == "CALLE GRAN VIA 1, Madrid"


def test_clasificar_respeta_el_tipo_de_via_escrito_por_el_usuario():
    # Arrange
    candidatos = cargar_fixture("mayor_1_madrid_sin_via.json")

    # Act
    coordenadas = clasificar_candidatos(normalizar_direccion("calle mayor 1 madrid"), candidatos)

    # Assert
    assert coordenadas.direccion == "CALLE MAYOR 1, Madrid"
