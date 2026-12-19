from datetime import UTC, datetime

import pytest
from geoalchemy2 import WKTElement
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento
from app.repositories.equipamientos import buscar_en_radio

pytestmark = pytest.mark.integration

# Puerta del Sol. 0,0030 grados de latitud ≈ 334 m; 0,0100 ≈ 1,1 km.
SOL_LAT = 40.4168
SOL_LON = -3.7038
CERCA = SOL_LAT + 0.0030
LEJOS = SOL_LAT + 0.0100


def insertar(session: Session, *, categoria: str, nombre: str, lat: float, lon: float) -> None:
    session.add(
        Equipamiento(
            categoria=categoria,
            nombre=nombre,
            id_externo=nombre,
            geom=WKTElement(f"POINT({lon} {lat})", srid=4326),
            fuente="test",
            licencia="test",
            descargado_en=datetime(2026, 12, 18, tzinfo=UTC),
        )
    )
    session.flush()


def test_buscar_en_radio_devuelve_solo_los_equipamientos_dentro_del_radio(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="cerca", lat=CERCA, lon=SOL_LON)
    insertar(session, categoria="colegio", nombre="lejos", lat=LEJOS, lon=SOL_LON)

    # Act
    resultado = buscar_en_radio(session, SOL_LAT, SOL_LON, 500, "colegio")

    # Assert
    assert [e.nombre for e in resultado] == ["cerca"]


def test_buscar_en_radio_incluye_el_punto_en_el_limite_con_margen_de_milimetros(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="limite", lat=CERCA, lon=SOL_LON)
    distancia_exacta = buscar_en_radio(session, SOL_LAT, SOL_LON, 5000, "colegio")[0].distancia_m

    # Act
    # ST_DWithin sobre geography no compara exactamente contra ST_Distance: con radio igual a la
    # distancia exacta devuelve false (discrepancia ~1 µm). Por eso el límite se prueba con margen.
    en_limite = buscar_en_radio(session, SOL_LAT, SOL_LON, distancia_exacta + 0.001, "colegio")
    justo_fuera = buscar_en_radio(session, SOL_LAT, SOL_LON, distancia_exacta - 0.01, "colegio")

    # Assert
    assert [e.nombre for e in en_limite] == ["limite"]
    assert justo_fuera == []


def test_buscar_en_radio_devuelve_lista_vacia_sin_equipamientos_en_radio(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="lejos", lat=LEJOS, lon=SOL_LON)

    # Act
    resultado = buscar_en_radio(session, SOL_LAT, SOL_LON, 500, "colegio")

    # Assert
    assert resultado == []


def test_buscar_en_radio_filtra_por_categoria_entre_varias(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="un_colegio", lat=CERCA, lon=SOL_LON)
    insertar(session, categoria="centro_salud", nombre="un_centro", lat=CERCA, lon=SOL_LON)

    # Act
    colegios = buscar_en_radio(session, SOL_LAT, SOL_LON, 500, "colegio")
    centros = buscar_en_radio(session, SOL_LAT, SOL_LON, 500, "centro_salud")

    # Assert
    assert [e.nombre for e in colegios] == ["un_colegio"]
    assert [e.nombre for e in centros] == ["un_centro"]


def test_buscar_en_radio_ordena_por_distancia_y_devuelve_metros(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="medio", lat=SOL_LAT + 0.0020, lon=SOL_LON)
    insertar(session, categoria="colegio", nombre="cerca", lat=SOL_LAT + 0.0005, lon=SOL_LON)
    insertar(session, categoria="colegio", nombre="lejos", lat=SOL_LAT + 0.0040, lon=SOL_LON)

    # Act
    resultado = buscar_en_radio(session, SOL_LAT, SOL_LON, 1000, "colegio")

    # Assert
    assert [e.nombre for e in resultado] == ["cerca", "medio", "lejos"]
    distancias = [e.distancia_m for e in resultado]
    assert distancias == sorted(distancias)
    # 0,0005 grados de latitud ≈ 56 m: confirma que la distancia viene en metros.
    assert 50 < distancias[0] < 65


def test_indice_gist_existe_sobre_geom(session: Session):
    # Act
    definiciones = session.scalars(
        text("SELECT indexdef FROM pg_indexes WHERE tablename = 'equipamientos'")
    ).all()

    # Assert
    assert any("USING gist" in definicion and "(geom)" in definicion for definicion in definiciones)


def test_buscar_en_radio_sin_categoria_devuelve_todas_las_categorias(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="un_colegio", lat=CERCA, lon=SOL_LON)
    insertar(session, categoria="centro_salud", nombre="un_centro", lat=CERCA, lon=SOL_LON)

    # Act
    resultado = buscar_en_radio(session, SOL_LAT, SOL_LON, 500)

    # Assert
    assert sorted(e.categoria for e in resultado) == ["centro_salud", "colegio"]


def test_buscar_en_radio_devuelve_fuente_licencia_y_fecha_de_descarga(session: Session):
    # Arrange
    insertar(session, categoria="colegio", nombre="cerca", lat=CERCA, lon=SOL_LON)

    # Act
    resultado = buscar_en_radio(session, SOL_LAT, SOL_LON, 500, "colegio")

    # Assert
    assert resultado[0].fuente == "test"
    assert resultado[0].licencia == "test"
    assert resultado[0].descargado_en == datetime(2026, 12, 18, tzinfo=UTC)
