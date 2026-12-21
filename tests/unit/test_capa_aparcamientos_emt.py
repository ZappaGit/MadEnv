from pathlib import Path

import pytest

from app.services.capas import CAPA_APARCAMIENTOS_EMT
from app.services.importacion import normalizar_capa
from app.services.normalizer import MOTIVO_COORDENADAS_NO_VALIDAS
from app.services.normalizer_fuentes import MOTIVO_SIN_GEOMETRIA

MUESTRA = (
    Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "aparcamientos_emt_muestra.geojson"
)


@pytest.fixture
def resultado():
    # Arrange: 3 aparcamientos reales y 1 sintético sin geometría
    return normalizar_capa(MUESTRA.read_bytes(), CAPA_APARCAMIENTOS_EMT)


def test_capa_aparcamientos_emt_declara_las_condiciones_de_emt_con_atribucion():
    # Arrange / Act / Assert
    assert "Powered by EMT de Madrid" in CAPA_APARCAMIENTOS_EMT.licencia
    assert len(CAPA_APARCAMIENTOS_EMT.licencia) <= 255
    assert "900033-0" in CAPA_APARCAMIENTOS_EMT.fuente


def test_normalizar_aparcamientos_emt_conserva_los_de_geometria_valida(resultado):
    # Act / Assert
    assert len(resultado.equipamientos) == 3
    assert {e.categoria for e in resultado.equipamientos} == {"aparcamiento_emt"}


def test_normalizar_aparcamientos_emt_cuenta_el_que_no_tiene_geometria(resultado):
    # Act / Assert
    assert resultado.descartados == {MOTIVO_SIN_GEOMETRIA: 1}
    assert MOTIVO_COORDENADAS_NO_VALIDAS not in resultado.descartados


def test_normalizar_aparcamientos_emt_toma_nombre_y_coordenadas_en_orden_lat_lon(resultado):
    # Arrange: Nuestra Señora del Recuerdo, primer aparcamiento de la muestra
    aparcamiento = next(e for e in resultado.equipamientos if e.id_externo == "5")

    # Act / Assert
    assert aparcamiento.nombre == "Nuestra Señora del Recuerdo"
    assert aparcamiento.lat == pytest.approx(40.472181)
    assert aparcamiento.lon == pytest.approx(-3.67916)
