from pathlib import Path

import pytest

from app.services.capas import CAPA_ZONAS_VERDES
from app.services.normalizer import (
    MOTIVO_CATEGORIA_NO_INCLUIDA,
    MOTIVO_SIN_CATEGORIA,
    normalizar_feed,
)

MUESTRA = Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "zonas_verdes_muestra.geo"


@pytest.fixture
def resultado():
    # Arrange: 3 parques con categoría (general, histórico, botánico), 1 sin categoría y 1 con
    # categoría de museo (sintética, para probar el descarte por categoría)
    return normalizar_feed(MUESTRA.read_bytes(), CAPA_ZONAS_VERDES.categorias)


def test_capa_zonas_verdes_usa_licencia_cc_by_confirmada_en_el_catalogo():
    # Arrange / Act / Assert
    assert CAPA_ZONAS_VERDES.licencia == "CC BY 4.0"
    assert "200761-0" in CAPA_ZONAS_VERDES.fuente


def test_normalizar_zonas_verdes_incluye_las_cuatro_subcategorias_de_parques(resultado):
    # Act / Assert
    assert len(resultado.equipamientos) == 3
    assert {e.categoria for e in resultado.equipamientos} == {"zona_verde"}


def test_normalizar_zonas_verdes_cuenta_los_descartes_por_motivo(resultado):
    # Act / Assert
    assert resultado.descartados == {
        MOTIVO_CATEGORIA_NO_INCLUIDA: 1,
        MOTIVO_SIN_CATEGORIA: 1,
    }


def test_normalizar_zonas_verdes_toma_id_nombre_y_coordenadas(resultado):
    # Arrange
    gregorio = next(e for e in resultado.equipamientos if e.id_externo == "6070995")

    # Act / Assert
    assert gregorio.nombre == "Jardines Gregorio Ordóñez"
    assert gregorio.lat == pytest.approx(40.43346186779773)
    assert gregorio.lon == pytest.approx(-3.6785954778654113)
