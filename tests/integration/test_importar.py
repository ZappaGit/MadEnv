import json
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import sessionmaker

from app.capas import CAPAS
from app.dependencias import obtener_geocodificador, obtener_sesion
from app.main import app
from app.models import Equipamiento
from app.repositories.equipamientos import ImportacionSospechosa
from app.services.cartociudad import URL_CANDIDATOS, ClienteCartoCiudad
from app.services.geocoder import Geocodificador
from app.services.normalizer import FormatoInesperado
from app.workers.importar import WorkerSettings, importar_capa

MUESTRAS = Path(__file__).parents[1] / "fixtures"
CAPA = CAPAS["centros-educativos"]


@pytest.fixture
def sesiones(engine):
    yield sessionmaker(engine)
    with engine.begin() as conexion:
        conexion.execute(text("TRUNCATE equipamientos, geocode_cache"))


@pytest.fixture
def http():
    with httpx.Client() as cliente:
        yield cliente


@pytest.fixture
def fuente():
    with respx.mock as red:
        ruta = red.get(CAPA.url)
        ruta.respond(content=(MUESTRAS / "capas" / "centros-educativos.json").read_bytes())
        yield ruta


def contar(sesiones):
    with sesiones() as sesion:
        return sesion.scalar(select(func.count()).select_from(Equipamiento))


def test_importa_y_reimportar_no_duplica(sesiones, http, fuente):
    primero = importar_capa(CAPA, sesiones, http)
    segundo = importar_capa(CAPA, sesiones, http)

    assert primero.recibidos == segundo.recibidos == contar(sesiones) == 7
    with sesiones() as sesion:
        assert sesion.scalar(select(func.count()).where(Equipamiento.tipo.is_not(None))) >= 4


@pytest.mark.parametrize(
    ("respuesta", "error"),
    [
        (httpx.Response(503), httpx.HTTPStatusError),
        (httpx.Response(200, text="<html>mantenimiento</html>"), FormatoInesperado),
        (httpx.Response(200, json={"@graph": []}), ImportacionSospechosa),
    ],
)
def test_una_descarga_fallida_no_cambia_nada(sesiones, http, fuente, respuesta, error):
    importar_capa(CAPA, sesiones, http)
    fuente.mock(return_value=respuesta)

    with pytest.raises(error):
        importar_capa(CAPA, sesiones, http)

    assert contar(sesiones) == 7


def test_el_worker_programa_la_importacion():
    assert WorkerSettings.cron_jobs
    assert WorkerSettings.functions


def test_de_la_fuente_a_la_respuesta(sesiones, http, fuente, cache):
    """Recorrido completo: importar, geocodificar y consultar el entorno."""
    importar_capa(CAPA, sesiones, http)
    [colegio] = [
        c
        for c in json.loads((MUESTRAS / "capas" / "centros-educativos.json").read_text())["@graph"]
        if c["title"] == "Colegio  Ingenio"
    ]
    portal = json.loads((MUESTRAS / "cartociudad" / "alcala_50.json").read_text())
    portal[0]["lat"] = colegio["location"]["latitude"] + 0.001
    portal[0]["lng"] = colegio["location"]["longitude"]
    respx.get(URL_CANDIDATOS).respond(json=portal)
    app.dependency_overrides[obtener_geocodificador] = lambda: Geocodificador(
        ClienteCartoCiudad(http), cache
    )

    def sesion():
        with sesiones() as s:
            yield s

    app.dependency_overrides[obtener_sesion] = sesion
    try:
        cuerpo = TestClient(app).get("/entorno", params={"direccion": "Calle Alcalá 50"}).json()
    finally:
        app.dependency_overrides.clear()

    [educacion] = cuerpo["categorias"]
    cercano = educacion["elementos"][0]
    assert cercano["nombre"] == "Colegio Ingenio"
    assert cercano["distancia_m"] == pytest.approx(111, abs=1)
    assert cercano["licencia"] == "CC BY 4.0"
