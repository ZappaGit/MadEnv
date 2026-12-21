from collections.abc import Iterator
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.api.seguridad import exigir_clave_api
from app.db import get_session
from app.main import app
from app.services.cache_geocodificacion import obtener_cache
from app.services.geocoder import URL_CARTOCIUDAD_CANDIDATES

OPERATION_IDS_ESPERADOS = {"buscar_entorno", "geocodificar", "listar_capas", "comprobar_estado"}


class CacheNula:
    def obtener(self, clave: str) -> None:
        return None

    def guardar(self, clave: str, coordenadas: object) -> None:
        return None


@pytest.fixture
def cliente_sin_base_de_datos() -> Iterator[TestClient]:
    # Estas pruebas no tocan la base: validación, rutas, errores de proveedor y OpenAPI.
    app.dependency_overrides[get_session] = lambda: None
    app.dependency_overrides[exigir_clave_api] = lambda: None
    app.dependency_overrides[obtener_cache] = CacheNula
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def _operaciones(esquema_openapi: dict[str, Any]) -> list[dict[str, Any]]:
    return [operacion for ruta in esquema_openapi["paths"].values() for operacion in ruta.values()]


def test_todo_error_emitido_en_runtime_incluye_sugerencia(cliente_sin_base_de_datos: TestClient):
    # Arrange: una petición por cada causa de error que puede llegar al cliente
    peticiones = [
        ("get", "/entorno", {"direccion": ""}),  # 422 parámetro no válido
        ("get", "/entorno", {"direccion": "x", "categorias": "no_existe"}),  # 422 categoría
        ("get", "/geocodificar", {"direccion": ""}),  # 422 parámetro no válido
        ("get", "/ruta_inexistente", {}),  # 404
        ("post", "/health", {}),  # 405
    ]

    for metodo, ruta, parametros in peticiones:
        # Act
        respuesta = getattr(cliente_sin_base_de_datos, metodo)(ruta, params=parametros)

        # Assert
        cuerpo = respuesta.json()
        assert isinstance(cuerpo.get("sugerencia"), str), (metodo, ruta, cuerpo)
        assert cuerpo["sugerencia"].strip(), (metodo, ruta)
        assert "detail" not in cuerpo


@respx.mock
def test_error_de_proveedor_502_incluye_sugerencia(cliente_sin_base_de_datos: TestClient):
    # Arrange
    respx.get(URL_CARTOCIUDAD_CANDIDATES).mock(return_value=httpx.Response(500))

    # Act
    respuesta = cliente_sin_base_de_datos.get("/geocodificar", params={"direccion": "calle x 1"})

    # Assert
    assert respuesta.status_code == 502
    assert respuesta.json()["sugerencia"]


def test_todo_error_documentado_en_openapi_exige_sugerencia():
    # Arrange
    esquema = app.openapi()
    componente_error = esquema["components"]["schemas"]["ErrorRespuesta"]

    # Act
    errores_documentados = [
        (operacion["operationId"], codigo, respuesta)
        for operacion in _operaciones(esquema)
        for codigo, respuesta in operacion["responses"].items()
        if codigo.startswith(("4", "5"))
    ]

    # Assert
    assert errores_documentados, "debe haber errores documentados"
    for operation_id, codigo, respuesta in errores_documentados:
        contenido = respuesta.get("content", {}).get("application/json", {})
        referencia = contenido.get("schema", {}).get("$ref", "")
        assert referencia.endswith("/ErrorRespuesta"), (operation_id, codigo)
    assert "sugerencia" in componente_error["required"]


def test_operation_ids_son_explicitos_y_estables():
    # Arrange
    esquema = app.openapi()

    # Act
    operation_ids = {operacion["operationId"] for operacion in _operaciones(esquema)}

    # Assert
    assert operation_ids == OPERATION_IDS_ESPERADOS


def test_cada_operacion_tiene_descripcion_de_cuando_usarla():
    # Arrange
    esquema = app.openapi()
    minimo_caracteres = 40

    # Act
    descripciones = {
        operacion["operationId"]: operacion.get("description", "")
        for operacion in _operaciones(esquema)
    }

    # Assert
    for operation_id, descripcion in descripciones.items():
        assert len(descripcion) >= minimo_caracteres, operation_id


def test_capas_lista_el_catalogo_con_licencia_y_categorias(cliente_sin_base_de_datos: TestClient):
    # Act
    respuesta = cliente_sin_base_de_datos.get("/capas")

    # Assert
    assert respuesta.status_code == 200
    capas = respuesta.json()
    claves = {capa["clave"] for capa in capas}
    assert {"centros_educativos", "centros_salud", "paradas_emt"} <= claves
    for capa in capas:
        assert capa["fuente"]
        assert capa["licencia"]
        assert capa["categorias"], capa["clave"]


def test_llms_txt_describe_operaciones_mcp_y_openapi(cliente_sin_base_de_datos: TestClient):
    # Act
    respuesta = cliente_sin_base_de_datos.get("/llms.txt")

    # Assert
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/plain")
    texto = respuesta.text
    for operation_id in OPERATION_IDS_ESPERADOS:
        assert operation_id in texto
    assert "/mcp" in texto
    assert "/openapi.json" in texto


def test_openapi_json_se_publica_sin_clave(cliente_sin_base_de_datos: TestClient):
    # Act
    respuesta = cliente_sin_base_de_datos.get("/openapi.json")

    # Assert
    assert respuesta.status_code == 200
    assert respuesta.json()["info"]["title"] == "MadEnv"
