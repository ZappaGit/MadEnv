from dataclasses import dataclass

import pytest

from app.services.proximity import filtrar_por_radio


@dataclass(frozen=True)
class CandidatoStub:
    nombre: str
    distancia_m: float


def test_filtrar_por_radio_descarta_los_que_quedan_fuera():
    # Arrange
    candidatos = [
        CandidatoStub("dentro", 300.0),
        CandidatoStub("fuera", 1200.0),
    ]

    # Act
    resultado = filtrar_por_radio(candidatos, radio_m=500.0)

    # Assert
    assert [c.nombre for c in resultado] == ["dentro"]


def test_filtrar_por_radio_incluye_el_limite_exacto():
    # Arrange
    candidatos = [CandidatoStub("en_el_limite", 500.0)]

    # Act
    resultado = filtrar_por_radio(candidatos, radio_m=500.0)

    # Assert
    assert [c.nombre for c in resultado] == ["en_el_limite"]


def test_filtrar_por_radio_ordena_por_distancia_ascendente():
    # Arrange
    candidatos = [
        CandidatoStub("lejos", 450.0),
        CandidatoStub("cerca", 50.0),
        CandidatoStub("medio", 200.0),
    ]

    # Act
    resultado = filtrar_por_radio(candidatos, radio_m=500.0)

    # Assert
    assert [c.nombre for c in resultado] == ["cerca", "medio", "lejos"]


def test_filtrar_por_radio_devuelve_lista_vacia_si_nada_esta_en_radio():
    # Arrange
    candidatos = [CandidatoStub("lejos", 2000.0)]

    # Act
    resultado = filtrar_por_radio(candidatos, radio_m=500.0)

    # Assert
    assert resultado == []


def test_filtrar_por_radio_no_modifica_la_lista_original():
    # Arrange
    candidatos = [CandidatoStub("b", 300.0), CandidatoStub("a", 100.0)]
    copia_original = list(candidatos)

    # Act
    filtrar_por_radio(candidatos, radio_m=500.0)

    # Assert
    assert candidatos == copia_original


@pytest.mark.parametrize("radio_invalido", [0.0, -1.0])
def test_filtrar_por_radio_rechaza_radio_no_positivo(radio_invalido: float):
    # Arrange
    candidatos = [CandidatoStub("a", 10.0)]

    # Act / Assert
    with pytest.raises(ValueError):
        filtrar_por_radio(candidatos, radio_m=radio_invalido)
