from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from app.models import Equipamiento
from app.repositories.equipamientos import buscar_en_radio

# Puerta del Sol. Un grado de latitud son unos 111 km: 0,001 grados, unos 111 m.
LAT, LON = 40.4169, -3.7035


@pytest.fixture
def crear(sesion):
    def _crear(nombre: str, lat: float, lon: float = LON, categoria: str = "educacion") -> None:
        sesion.add(
            Equipamiento(
                capa="prueba",
                id_externo=nombre,
                categoria=categoria,
                nombre=nombre,
                geom=f"SRID=4326;POINT({lon} {lat})",
                fuente="Prueba",
                licencia="Prueba",
                descargado_en=datetime(2026, 1, 1, tzinfo=UTC),
            )
        )
        sesion.flush()

    return _crear


def nombres(cercanos) -> list[str]:
    return [c.elemento.nombre for c in cercanos]


def test_devuelve_solo_lo_que_esta_dentro_del_radio_ordenado_por_distancia(sesion, crear):
    crear("lejos", LAT + 0.02)
    crear("medio", LAT + 0.003)
    crear("cerca", LAT + 0.001)

    assert nombres(buscar_en_radio(sesion, LAT, LON, 500)) == ["cerca", "medio"]


def test_la_distancia_son_metros_reales_en_ambos_ejes(sesion, crear):
    crear("norte", LAT + 0.001)
    crear("este", LAT, LON + 0.001)

    distancias = {
        c.elemento.nombre: c.distancia_m for c in buscar_en_radio(sesion, LAT, LON, 500)
    }

    # A la latitud de Madrid un grado de longitud mide menos que uno de latitud.
    assert distancias["norte"] == pytest.approx(111.0, abs=0.5)
    assert distancias["este"] == pytest.approx(84.9, abs=0.5)


def test_un_punto_exactamente_en_el_limite_se_incluye(sesion, crear):
    crear("limite", LAT + 0.003)
    distancia = sesion.scalar(
        text(
            "SELECT ST_Distance(geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography) "
            "FROM equipamientos"
        ),
        {"lat": LAT, "lon": LON},
    )

    assert nombres(buscar_en_radio(sesion, LAT, LON, distancia)) == ["limite"]
    assert buscar_en_radio(sesion, LAT, LON, distancia - 0.01) == []


def test_sin_resultados_devuelve_lista_vacia(sesion, crear):
    crear("lejos", LAT + 1)

    assert buscar_en_radio(sesion, LAT, LON, 1000) == []


def test_filtra_por_categoria_y_sin_ella_devuelve_todas(sesion, crear):
    crear("colegio", LAT + 0.001, categoria="educacion")
    crear("parque", LAT + 0.002, categoria="zona_verde")

    assert nombres(buscar_en_radio(sesion, LAT, LON, 500, "zona_verde")) == ["parque"]
    assert nombres(buscar_en_radio(sesion, LAT, LON, 500, "salud")) == []
    assert nombres(buscar_en_radio(sesion, LAT, LON, 500)) == ["colegio", "parque"]


def test_a_igual_distancia_el_orden_es_estable(sesion, crear):
    for nombre in ("uno", "dos", "tres"):
        crear(nombre, LAT + 0.001)

    assert nombres(buscar_en_radio(sesion, LAT, LON, 500)) == ["uno", "dos", "tres"]


def test_rechaza_un_radio_no_valido(sesion):
    with pytest.raises(ValueError, match="radio"):
        buscar_en_radio(sesion, LAT, LON, 0)
