import json
from copy import deepcopy
from pathlib import Path

import pytest

from app.services.normalizer import FormatoInesperado, normalizar_centros_educativos

MUESTRA = Path(__file__).parents[1] / "fixtures" / "capas" / "centros-educativos.json"


@pytest.fixture
def datos():
    return json.loads(MUESTRA.read_text())


def normalizar(datos):
    return normalizar_centros_educativos(json.dumps(datos).encode())


def test_conserva_los_centros_educativos_con_identificador_y_tipo(datos):
    registros = {r.nombre: r for r in normalizar(datos).registros}

    publico = next(r for r in registros.values() if r.tipo == "Colegio público")
    assert publico.id_externo.isdigit()
    assert {r.tipo for r in registros.values()} == {
        "Colegio público",
        "Colegio privado o concertado",
        "Escuela infantil pública",
        "Instituto de educación secundaria",
        None,
    }


def test_usa_la_latitud_y_longitud_de_la_fuente(datos):
    original = datos["@graph"][0]
    registro = normalizar(datos).registros[0]

    assert (registro.lat, registro.lon) == (
        original["location"]["latitude"],
        original["location"]["longitude"],
    )


def test_descarta_lo_que_no_es_un_centro_educativo(datos):
    resultado = normalizar(datos)

    nombres = " ".join(r.nombre for r in resultado.registros)
    assert "Debod" not in nombres and "Fundación Instituto San José" not in nombres
    assert resultado.descartados["no es un centro educativo"] == 3


def test_descarta_y_cuenta_los_centros_sin_coordenadas(datos):
    resultado = normalizar(datos)

    assert "Escuela Ideo" not in [r.nombre for r in resultado.registros]
    assert resultado.descartados["sin coordenadas válidas"] == 2


def test_conserva_un_colegio_sin_tipo_y_limpia_el_nombre(datos):
    nombres = [r.nombre for r in normalizar(datos).registros]

    assert "Colegio Ingenio" in nombres  # la fuente trae dos espacios y ningún tipo
    assert "Colegio Stella Maris & Prep School" in nombres  # la fuente trae &amp;


@pytest.mark.parametrize(
    "ubicacion",
    [
        {"latitude": None, "longitude": -3.7},
        {"latitude": 0, "longitude": 0},
        {"latitude": -3.7, "longitude": 40.4},
        {"latitude": 41.38, "longitude": 2.17},
        {},
    ],
)
def test_descarta_coordenadas_nulas_o_fuera_de_madrid(datos, ubicacion):
    datos["@graph"] = datos["@graph"][:2]
    datos["@graph"][0]["location"] = ubicacion

    resultado = normalizar(datos)

    assert len(resultado.registros) == 1
    assert resultado.descartados["sin coordenadas válidas"] == 1


def test_un_identificador_repetido_se_conserva_una_vez(datos):
    datos["@graph"] = [datos["@graph"][0], deepcopy(datos["@graph"][0])]

    resultado = normalizar(datos)

    assert len(resultado.registros) == 1
    assert resultado.descartados["identificador repetido"] == 1


@pytest.mark.parametrize("sin", ["id", "title"])
def test_descarta_registros_sin_identificador_o_nombre(datos, sin):
    datos["@graph"] = datos["@graph"][:2]
    datos["@graph"][0][sin] = None

    assert normalizar(datos).descartados["sin identificador o nombre"] == 1


@pytest.mark.parametrize("contenido", [b"<html></html>", b"[]", b"{}", b'{"@graph": {}}', b"\xe1"])
def test_un_formato_inesperado_es_un_error(contenido):
    with pytest.raises(FormatoInesperado):
        normalizar_centros_educativos(contenido)
