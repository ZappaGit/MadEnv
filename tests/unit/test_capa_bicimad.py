import json
from pathlib import Path

import pytest

from app.services.capas import CAPA_ESTACIONES_BICIMAD
from app.services.importacion import normalizar_capa
from app.services.normalizer import MOTIVO_COORDENADAS_NO_VALIDAS
from app.services.normalizer_fuentes import MOTIVO_INACTIVA, MOTIVO_VIRTUAL

MUESTRA = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "capas"
    / "estaciones_bicimad_muestra.geojson"
)


@pytest.fixture
def resultado():
    # Arrange: 2 estaciones activas, 1 inactiva y 1 virtual (datos reales de la fuente)
    return normalizar_capa(MUESTRA.read_bytes(), CAPA_ESTACIONES_BICIMAD)


def test_capa_bicimad_usa_licencia_cc_by_y_el_dataset_208327():
    # Arrange / Act / Assert
    assert CAPA_ESTACIONES_BICIMAD.licencia == "CC BY 4.0"
    assert "208327-0" in CAPA_ESTACIONES_BICIMAD.fuente


def test_normalizar_bicimad_conserva_solo_las_estaciones_activas_y_fisicas(resultado):
    # Act / Assert
    assert [e.id_externo for e in resultado.equipamientos] == ["1", "10"]
    assert {e.categoria for e in resultado.equipamientos} == {"estacion_bicimad"}


def test_normalizar_bicimad_cuenta_las_inactivas_y_virtuales_por_motivo(resultado):
    # Act / Assert
    assert resultado.descartados == {MOTIVO_INACTIVA: 1, MOTIVO_VIRTUAL: 1}


def test_normalizar_bicimad_toma_nombre_y_coordenadas_en_orden_lat_lon(resultado):
    # Arrange: el GeoJSON trae [lon, lat]; si se leyeran al revés, la estación caería fuera de caja
    metro_sol = next(e for e in resultado.equipamientos if e.id_externo == "1")

    # Act / Assert
    assert metro_sol.nombre == "1 - Metro Sol"
    assert metro_sol.lat == pytest.approx(40.416465)
    assert metro_sol.lon == pytest.approx(-3.7054098)


def test_normalizar_bicimad_descarta_coordenadas_intercambiadas():
    # Arrange: la misma estación con [lat, lon] en vez de [lon, lat]
    datos = json.loads(MUESTRA.read_text(encoding="utf-8"))
    rasgo = datos["features"][0]
    rasgo["geometry"]["coordinates"] = list(reversed(rasgo["geometry"]["coordinates"]))
    contenido = json.dumps(datos).encode("utf-8")

    # Act
    resultado = normalizar_capa(contenido, CAPA_ESTACIONES_BICIMAD)

    # Assert
    assert MOTIVO_COORDENADAS_NO_VALIDAS in resultado.descartados
