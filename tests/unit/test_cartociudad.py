import json
from pathlib import Path

import httpx
import pytest
import respx

from app.services.cartociudad import URL_CANDIDATOS, ClienteCartoCiudad
from app.services.errores import (
    DireccionAmbigua,
    DireccionIncompleta,
    DireccionNoEncontrada,
    FueraDeMadrid,
    GeocodificadorNoDisponible,
)

MUESTRAS = Path(__file__).parents[1] / "fixtures" / "cartociudad"

# Texto que debe llegar a CartoCiudad -> respuesta real guardada.
RESPUESTAS = {
    "CALLE DE ALCALA 50": "alcala_50",
    "CALLE ALCALA 50": "alcala_50",
    "ALCALLA 50": "alcalla_50",
    "PASEO DE LA CASTELLANA 100": "castellana_100",
    "ORIENTE 3": "oriente_3",
    "PLAZA ORIENTE 3": "oriente_3",
    "CALLE MAYOR 5": "mayor_5",
    "CALLE INVENTADISIMA XYZZY 9999": "xyzzy_9999",
    "ALCORCON": "alcorcon",
}


@pytest.fixture
def red():
    """CartoCiudad simulado. Una petición sin muestra asociada hace fallar el test."""

    def responder(peticion: httpx.Request) -> httpx.Response:
        muestra = RESPUESTAS[peticion.url.params["q"]]
        return httpx.Response(200, json=json.loads((MUESTRAS / f"{muestra}.json").read_text()))

    with respx.mock as simulador:
        simulador.get(URL_CANDIDATOS).mock(side_effect=responder)
        yield simulador


@pytest.fixture
def cliente():
    with httpx.Client() as http:
        yield ClienteCartoCiudad(http)


@pytest.mark.parametrize(
    "direccion",
    [
        "Calle de Alcalá, 50, Madrid",
        "calle de alcala 50",
        "C/ Alcalá, 50",
        "Calle Alcalá nº 50",
        "Calle Alcalá 50, 28014 Madrid",
        "Calle Alcalá 50, 3º B, 28014 Madrid, España",
        "Calle Alcalá 50, piso 3 puerta izquierda",
    ],
)
def test_resuelve_una_direccion_escrita_de_varias_formas(red, cliente, direccion):
    ubicacion = cliente.geocodificar(direccion)

    assert ubicacion.direccion == "CALLE ALCALA 50, Madrid"
    assert (ubicacion.lat, ubicacion.lon) == pytest.approx((40.41938, -3.69158), abs=1e-5)


def test_pide_solo_resultados_de_madrid(red, cliente):
    cliente.geocodificar("Calle Alcalá 50")

    assert red.calls.last.request.url.params["municipio_filter"] == "Madrid"


def test_entre_portales_con_y_sin_letra_elige_el_pedido(red, cliente):
    assert cliente.geocodificar("Pº de la Castellana 100").direccion == (
        "PASEO CASTELLANA 100, Madrid"
    )
    assert cliente.geocodificar("Pº de la Castellana 100 A").direccion == (
        "PASEO CASTELLANA 100 A, Madrid"
    )
    assert cliente.geocodificar("Pº de la Castellana 100A").direccion == (
        "PASEO CASTELLANA 100 A, Madrid"
    )


def test_ambigua_si_hay_dos_vias_con_ese_nombre(red, cliente):
    with pytest.raises(DireccionAmbigua) as error:
        cliente.geocodificar("Oriente 3")

    assert error.value.candidatos == ["PLAZA ORIENTE 3, Madrid", "CALLE ORIENTE 3, Madrid"]
    assert error.value.sugerencia


def test_indicar_el_tipo_de_via_resuelve_la_ambiguedad(red, cliente):
    assert cliente.geocodificar("Pza. Oriente 3").direccion == "PLAZA ORIENTE 3, Madrid"


def test_inexistente_sin_parecidos(red, cliente):
    with pytest.raises(DireccionNoEncontrada) as error:
        cliente.geocodificar("Calle Inventadísima Xyzzy 9999")

    assert error.value.candidatos == []


def test_un_nombre_solo_parecido_se_sugiere_pero_no_se_acepta(red, cliente):
    with pytest.raises(DireccionNoEncontrada) as error:
        cliente.geocodificar("Alcalla 50")

    assert error.value.candidatos[0] == "CALLE ALCALA 50, Madrid"


def test_un_codigo_postal_que_no_corresponde_no_se_acepta(red, cliente):
    with pytest.raises(DireccionNoEncontrada):
        cliente.geocodificar("Calle Alcalá 50, 28045")


def test_fuera_de_madrid_aunque_la_calle_exista_en_madrid(red, cliente):
    with pytest.raises(FueraDeMadrid):
        cliente.geocodificar("Calle Mayor 5, Alcorcón")


def test_fuera_de_madrid_con_la_provincia_detras(red, cliente):
    with pytest.raises(FueraDeMadrid):
        cliente.geocodificar("Calle Mayor 5, 28921 Alcorcón (Madrid)")


def test_un_lugar_no_reconocido_no_se_ignora(cliente):
    """«Alcorcom» no es un municipio: ignorarlo daría una calle de Madrid por error."""
    mayor = json.loads((MUESTRAS / "mayor_5.json").read_text())
    with respx.mock as red:
        red.get(URL_CANDIDATOS, params={"q": "CALLE MAYOR 5"}).respond(json=mayor)
        red.get(URL_CANDIDATOS, params={"q": "ALCORCOM"}).respond(json=[])
        with pytest.raises(DireccionNoEncontrada):
            cliente.geocodificar("Calle Mayor 5, Alcorcom")


@pytest.mark.parametrize("direccion", ["", " , ", "Calle Mayor, Madrid", "Calle Mayor, 28013", "5"])
def test_incompleta_sin_calle_o_numero_no_llama_a_la_red(direccion, cliente):
    with respx.mock, pytest.raises(DireccionIncompleta) as error:
        cliente.geocodificar(direccion)

    assert "número" in error.value.sugerencia


@pytest.mark.parametrize(
    "fallo",
    [
        {"side_effect": httpx.ReadTimeout("lento")},
        {"side_effect": httpx.ConnectError("sin red")},
        {"return_value": httpx.Response(500)},
        {"return_value": httpx.Response(503)},
        {"return_value": httpx.Response(429)},
        {"return_value": httpx.Response(302, headers={"location": "https://example.com"})},
        {"return_value": httpx.Response(200, text="<html>mantenimiento</html>")},
        {"return_value": httpx.Response(200, json={"error": "formato inesperado"})},
        {"return_value": httpx.Response(200, json=[{"sin": "campos"}])},
    ],
)
def test_un_fallo_de_cartociudad_no_se_confunde_con_direccion_inexistente(fallo, cliente):
    with respx.mock as red:
        red.get(URL_CANDIDATOS).mock(**fallo)
        with pytest.raises(GeocodificadorNoDisponible):
            cliente.geocodificar("Calle Alcalá 50")
