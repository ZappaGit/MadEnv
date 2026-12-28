import pytest

from app.services.direcciones import normalizar


@pytest.mark.parametrize(
    "variante",
    [
        "Calle de Alcalá, 50",
        "calle de alcala, 50",
        "  CALLE   DE\tALCALÁ ,50 ",
        "Calle de Alcala\u0301, 50",  # tilde como carácter combinado
    ],
)
def test_las_variantes_de_una_direccion_comparten_clave(variante):
    assert normalizar(variante) == "CALLE DE ALCALA, 50"


def test_conserva_la_enie_porque_distingue_calles():
    assert normalizar("calle peña") == "CALLE PEÑA"
    assert normalizar("calle pen\u0303a") == "CALLE PEÑA"


def test_direcciones_distintas_tienen_claves_distintas():
    assert normalizar("Calle Alcalá 5") != normalizar("Calle Alcalá 50")


def test_una_direccion_en_blanco_queda_vacia():
    assert normalizar(" \n , ") == ""
