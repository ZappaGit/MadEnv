import json
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.dependencias import obtener_geocodificador
from app.main import app
from app.services.cartociudad import URL_CANDIDATOS, ClienteCartoCiudad
from app.services.geocoder import Geocodificador

MUESTRAS = Path(__file__).parents[1] / "fixtures" / "cartociudad"


def muestra(nombre: str) -> httpx.Response:
    return httpx.Response(200, json=json.loads((MUESTRAS / f"{nombre}.json").read_text()))


@pytest.fixture
def red():
    with respx.mock as simulador:
        yield simulador.get(URL_CANDIDATOS)


@pytest.fixture
def api(cache):
    with httpx.Client() as http:
        geocodificador = Geocodificador(ClienteCartoCiudad(http), cache)
        app.dependency_overrides[obtener_geocodificador] = lambda: geocodificador
        yield TestClient(app)
        app.dependency_overrides.clear()


def pedir(api, direccion):
    return api.get("/geocodificar", params={"direccion": direccion})


def test_devuelve_la_ubicacion(api, red):
    red.mock(return_value=muestra("alcala_50"))

    respuesta = pedir(api, "Calle de Alcalá 50")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "direccion": "CALLE ALCALA 50, Madrid",
        "lat": pytest.approx(40.41938, abs=1e-5),
        "lon": pytest.approx(-3.69158, abs=1e-5),
        "fuente": "CartoCiudad (IGN)",
    }


def test_la_segunda_llamada_no_sale_a_la_red(api, red):
    red.mock(return_value=muestra("alcala_50"))

    primera = pedir(api, "Calle de Alcalá 50")
    segunda = pedir(api, "  CALLE DE ALCALA 50")

    assert segunda.json() == primera.json()
    assert red.call_count == 1


def test_sin_redis_la_segunda_llamada_la_responde_postgres(api, red, redis, prefijo):
    red.mock(return_value=muestra("alcala_50"))

    pedir(api, "Calle de Alcalá 50")
    for clave in redis.scan_iter(f"{prefijo}*"):
        redis.delete(clave)

    assert pedir(api, "Calle de Alcalá 50").status_code == 200
    assert red.call_count == 1


def test_los_errores_no_se_guardan_en_cache(api, red, sesiones):
    red.mock(side_effect=[httpx.Response(503), muestra("alcala_50")])

    assert pedir(api, "Calle de Alcalá 50").status_code == 502
    with sesiones() as sesion:
        assert sesion.scalar(text("SELECT count(*) FROM geocode_cache")) == 0
    assert pedir(api, "Calle de Alcalá 50").status_code == 200


@pytest.mark.parametrize(
    ("direccion", "nombre", "estado", "codigo"),
    [
        ("Oriente 3", "oriente_3", 422, "direccion_ambigua"),
        ("Calle Inventadísima Xyzzy 9999", "xyzzy_9999", 422, "direccion_no_encontrada"),
        ("Calle Mayor 5, Alcorcón", "alcorcon", 422, "fuera_de_madrid"),
        ("Calle Mayor", "xyzzy_9999", 422, "direccion_incompleta"),
    ],
)
def test_mapa_de_errores_de_la_direccion(api, red, direccion, nombre, estado, codigo):
    red.mock(return_value=muestra(nombre))

    respuesta = pedir(api, direccion)

    assert respuesta.status_code == estado
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == codigo
    assert cuerpo["sugerencia"]
    assert isinstance(cuerpo["candidatos"], list)


def test_la_respuesta_ambigua_incluye_los_candidatos(api, red):
    red.mock(return_value=muestra("oriente_3"))

    assert pedir(api, "Oriente 3").json()["candidatos"] == [
        "PLAZA ORIENTE 3, Madrid",
        "CALLE ORIENTE 3, Madrid",
    ]


@pytest.mark.parametrize("fallo", [httpx.ReadTimeout("lento"), httpx.Response(500)])
def test_un_fallo_de_cartociudad_es_502(api, red, fallo):
    red.mock(side_effect=[fallo])

    respuesta = pedir(api, "Calle de Alcalá 50")

    assert respuesta.status_code == 502
    assert respuesta.json()["codigo"] == "geocodificador_no_disponible"
    assert respuesta.json()["sugerencia"]


def test_rechaza_un_texto_demasiado_largo(api, red):
    assert pedir(api, "a" * 201).status_code == 422
    assert red.call_count == 0
