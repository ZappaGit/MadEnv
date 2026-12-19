import pytest

from app.services.direcciones import normalizar_direccion


def test_normalizar_direccion_pasa_a_mayusculas_y_colapsa_espacios():
    # Arrange
    direccion = "  calle   MAYOR 1,  madrid "

    # Act
    resultado = normalizar_direccion(direccion)

    # Assert
    assert resultado == "CALLE MAYOR 1 MADRID"


def test_normalizar_direccion_quita_tildes():
    # Arrange
    direccion = "Calle Alcalá 5, Madrid"

    # Act
    resultado = normalizar_direccion(direccion)

    # Assert
    assert resultado == "CALLE ALCALA 5 MADRID"


def test_normalizar_direccion_trata_la_coma_como_un_espacio():
    # Arrange
    con_coma = "Calle Mayor 1, Madrid"
    sin_coma = "calle mayor 1 madrid"

    # Act
    resultado_con = normalizar_direccion(con_coma)
    resultado_sin = normalizar_direccion(sin_coma)

    # Assert
    assert resultado_con == resultado_sin == "CALLE MAYOR 1 MADRID"


def test_normalizar_direccion_conserva_la_enie():
    # Arrange
    con_enie = "Calle Peña 3"
    sin_enie = "Calle Pena 3"

    # Act
    resultado_con = normalizar_direccion(con_enie)
    resultado_sin = normalizar_direccion(sin_enie)

    # Assert
    assert resultado_con == "CALLE PEÑA 3"
    assert resultado_con != resultado_sin


@pytest.mark.parametrize("vacia", ["", "   "])
def test_normalizar_direccion_devuelve_cadena_vacia_si_no_hay_contenido(vacia: str):
    # Arrange / Act
    resultado = normalizar_direccion(vacia)

    # Assert
    assert resultado == ""
