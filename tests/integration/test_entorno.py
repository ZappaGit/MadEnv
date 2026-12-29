from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.capas import CAPAS, Registro
from app.dependencias import obtener_geocodificador, obtener_sesion
from app.main import app
from app.repositories.equipamientos import sincronizar_capa
from app.services.direcciones import Ubicacion
from app.services.errores import DireccionNoEncontrada

LAT, LON = 40.4169, -3.7035
EDUCACION = CAPAS["centros-educativos"]


class GeocodificadorFijo:
    def geocodificar(self, direccion: str) -> Ubicacion:
        if direccion == "no existe":
            raise DireccionNoEncontrada
        return Ubicacion("CALLE PRUEBA 1, Madrid", LAT, LON)


@pytest.fixture
def api(sesion):
    app.dependency_overrides[obtener_geocodificador] = GeocodificadorFijo
    app.dependency_overrides[obtener_sesion] = lambda: sesion
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def colegios(sesion):
    sincronizar_capa(
        sesion,
        EDUCACION,
        [
            Registro("3", "Lejos", LAT + 0.02, LON),
            Registro("2", "A 890 m", LAT + 0.008, LON),
            Registro("1", "A 111 m", LAT + 0.001, LON, tipo="Colegio público"),
        ],
        datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_contrato_de_la_respuesta(api, colegios):
    respuesta = api.get("/entorno", params={"direccion": "Calle Prueba 1"})

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["ubicacion"] == {
        "direccion": "CALLE PRUEBA 1, Madrid",
        "lat": LAT,
        "lon": LON,
        "fuente": "CartoCiudad (IGN)",
    }
    [educacion] = cuerpo["categorias"]
    assert educacion["categoria"] == "educacion"
    assert educacion["disponible"] is True
    assert educacion["totales"] == {"500": 1, "1000": 2}
    assert educacion["elementos"][0] == {
        "nombre": "A 111 m",
        "tipo": "Colegio público",
        "distancia_m": pytest.approx(111, abs=1),
        "fuente": EDUCACION.fuente,
        "licencia": EDUCACION.licencia,
        "descargado_en": "2026-01-01T00:00:00Z",
    }
    assert [e["nombre"] for e in educacion["elementos"]] == ["A 111 m", "A 890 m"]


def test_todo_elemento_lleva_fuente_licencia_y_fecha(api, colegios):
    cuerpo = api.get("/entorno", params={"direccion": "Calle Prueba 1"}).json()

    elementos = [e for c in cuerpo["categorias"] for e in c["elementos"]]
    assert elementos
    assert all(e["fuente"] and e["licencia"] and e["descargado_en"] for e in elementos)


def test_avisa_de_linea_recta_y_de_que_no_es_un_ranking(api, colegios):
    avisos = " ".join(api.get("/entorno", params={"direccion": "x 1"}).json()["avisos"]).lower()

    assert "línea recta" in avisos
    assert "admisión" in avisos and "ranking" in avisos


def test_distingue_una_capa_sin_importar_de_una_zona_sin_colegios(api, sesion):
    [sin_importar] = api.get("/entorno", params={"direccion": "x 1"}).json()["categorias"]
    assert (sin_importar["disponible"], sin_importar["elementos"]) == (False, [])

    lejos = [Registro("1", "Lejos", LAT + 1, LON)]
    sincronizar_capa(sesion, EDUCACION, lejos, datetime(2026, 1, 1, tzinfo=UTC))
    [vacia] = api.get("/entorno", params={"direccion": "x 1"}).json()["categorias"]
    assert (vacia["disponible"], vacia["totales"]) == (True, {"500": 0, "1000": 0})


def test_los_errores_de_direccion_son_los_de_geocodificar(api):
    respuesta = api.get("/entorno", params={"direccion": "no existe"})

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "direccion_no_encontrada"


def test_openapi_incluye_un_ejemplo(api):
    esquema = api.get("/openapi.json").json()["components"]["schemas"]["RespuestaEntorno"]

    assert esquema["examples"]
