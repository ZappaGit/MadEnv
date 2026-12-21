from pathlib import Path

import pytest

from app.services.capas import CAPA_BICIPARKS_EMT
from app.services.importacion import normalizar_capa
from app.services.normalizer_fuentes import MOTIVO_INACTIVA

MUESTRA = Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "biciparks_emt_muestra.csv"


@pytest.fixture
def resultado():
    # Arrange: 2 biciparks habilitados y 1 deshabilitado (sintético: en la fuente todos lo están)
    return normalizar_capa(MUESTRA.read_bytes(), CAPA_BICIPARKS_EMT)


def test_capa_biciparks_emt_declara_las_condiciones_de_emt_con_atribucion():
    # Arrange / Act / Assert
    assert "Powered by EMT de Madrid" in CAPA_BICIPARKS_EMT.licencia
    assert len(CAPA_BICIPARKS_EMT.licencia) <= 255
    assert "526874-0" in CAPA_BICIPARKS_EMT.fuente


def test_normalizar_biciparks_emt_conserva_solo_los_habilitados(resultado):
    # Act / Assert
    assert [e.id_externo for e in resultado.equipamientos] == ["67", "25"]
    assert {e.categoria for e in resultado.equipamientos} == {"bicipark_emt"}


def test_normalizar_biciparks_emt_cuenta_los_deshabilitados(resultado):
    # Act / Assert
    assert resultado.descartados == {MOTIVO_INACTIVA: 1}


def test_normalizar_biciparks_emt_toma_nombre_y_coordenadas_con_bom(resultado):
    # Arrange: el archivo empieza con BOM UTF-8; sin utf-8-sig la primera columna saldría mal
    villa_de_paris = next(e for e in resultado.equipamientos if e.id_externo == "67")

    # Act / Assert
    assert villa_de_paris.nombre == "Bicipark Villa de Paris"
    assert villa_de_paris.lat == pytest.approx(40.425608)
    assert villa_de_paris.lon == pytest.approx(-3.693698)
