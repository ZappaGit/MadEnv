from pathlib import Path

import pytest

from app.services.capas import CAPA_APARCABICIS
from app.services.importacion import normalizar_capa
from app.services.normalizer import MOTIVO_COORDENADAS_NO_VALIDAS

MUESTRA = Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "aparcabicis_muestra.csv"


@pytest.fixture
def resultado():
    # Arrange: 3 aparcabicis reales y 1 fila sintética sin coordenadas
    return normalizar_capa(MUESTRA.read_bytes(), CAPA_APARCABICIS)


def test_capa_aparcabicis_usa_licencia_cc_by_y_el_dataset_205099():
    # Arrange / Act / Assert
    assert CAPA_APARCABICIS.licencia == "CC BY 4.0"
    assert "205099-0" in CAPA_APARCABICIS.fuente


def test_normalizar_aparcabicis_conserva_las_filas_con_coordenadas_validas(resultado):
    # Act / Assert
    assert len(resultado.equipamientos) == 3
    assert {e.categoria for e in resultado.equipamientos} == {"aparcabicis"}


def test_normalizar_aparcabicis_cuenta_la_fila_sin_coordenadas(resultado):
    # Act / Assert
    assert resultado.descartados == {MOTIVO_COORDENADAS_NO_VALIDAS: 1}


def test_normalizar_aparcabicis_lee_latin1_y_separador_punto_y_coma(resultado):
    # Arrange: la fila 1 tiene su dirección completa con acentos reales de la fuente
    fila = next(e for e in resultado.equipamientos if e.id_externo == "457803")

    # Act / Assert
    assert fila.nombre == "PLAZA DE SANTO DOMINGO 19"
    assert fila.lat == pytest.approx(40.41976228)
    assert fila.lon == pytest.approx(-3.70807759)
