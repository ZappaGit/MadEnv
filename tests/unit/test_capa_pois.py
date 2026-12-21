from pathlib import Path

import pytest

from app.services.capas import CAPA_POIS
from app.services.normalizer import (
    MOTIVO_CATEGORIA_NO_INCLUIDA,
    MOTIVO_SIN_CATEGORIA,
    normalizar_feed,
)

MUESTRA = Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "museos_muestra.geo"


@pytest.fixture
def resultado():
    # Arrange: 1 museo, 1 monumento, 1 entrada de otra categoría (excluida) y 1 sin categoría
    return normalizar_feed(MUESTRA.read_bytes(), CAPA_POIS.categorias)


def test_capa_pois_usa_licencia_cc_by_confirmada_en_el_catalogo():
    # Arrange / Act / Assert
    assert CAPA_POIS.licencia == "CC BY 4.0"
    assert "201132-0" in CAPA_POIS.fuente


def test_normalizar_pois_conserva_museos_y_monumentos_con_su_categoria(resultado):
    # Act
    categorias = {e.id_externo: e.categoria for e in resultado.equipamientos}

    # Assert
    assert categorias == {"4847190": "museo", "5682031": "monumento"}


def test_normalizar_pois_cuenta_los_descartes_por_motivo(resultado):
    # Act / Assert
    assert resultado.descartados == {
        MOTIVO_CATEGORIA_NO_INCLUIDA: 1,
        MOTIVO_SIN_CATEGORIA: 1,
    }


def test_normalizar_pois_toma_nombre_y_coordenadas_del_museo(resultado):
    # Arrange
    museo = next(e for e in resultado.equipamientos if e.id_externo == "4847190")

    # Act / Assert
    assert museo.nombre == "Casa Museo Lope de Vega"
    assert museo.lat == pytest.approx(40.41436862259971)
    assert museo.lon == pytest.approx(-3.6974667215860615)
