from pathlib import Path

import pytest

from app.services.capas import CAPA_CENTROS_SALUD
from app.services.normalizer import (
    MOTIVO_CATEGORIA_NO_INCLUIDA,
    MOTIVO_SIN_CATEGORIA,
    normalizar_feed,
)

MUESTRA = Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "centros_salud_muestra.geo"


@pytest.fixture
def resultado():
    # Arrange: la muestra tiene 2 centros de salud, 1 hospital (excluido) y 1 sin categoría
    return normalizar_feed(MUESTRA.read_bytes(), CAPA_CENTROS_SALUD.categorias)


def test_capa_centros_salud_usa_licencia_cc_by_confirmada_en_el_catalogo():
    # Arrange / Act / Assert
    assert CAPA_CENTROS_SALUD.licencia == "CC BY 4.0"
    assert "212769-0" in CAPA_CENTROS_SALUD.fuente


def test_normalizar_centros_salud_conserva_solo_centros_de_salud(resultado):
    # Act / Assert
    assert len(resultado.equipamientos) == 2
    assert {e.categoria for e in resultado.equipamientos} == {"centro_salud"}


def test_normalizar_centros_salud_cuenta_los_descartes_por_motivo(resultado):
    # Act / Assert
    assert resultado.descartados == {
        MOTIVO_CATEGORIA_NO_INCLUIDA: 1,
        MOTIVO_SIN_CATEGORIA: 1,
    }


def test_normalizar_centros_salud_toma_id_nombre_y_coordenadas(resultado):
    # Arrange
    abrantes = next(e for e in resultado.equipamientos if e.id_externo == "8984")

    # Act / Assert
    assert abrantes.nombre == "Centro de Salud Abrantes"
    assert abrantes.lat == pytest.approx(40.381081043385464)
    assert abrantes.lon == pytest.approx(-3.727450083546552)
