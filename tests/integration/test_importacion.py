from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento
from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.importacion import importar
from app.services.normalizer import normalizar_feed

pytestmark = pytest.mark.integration

CARPETA_CAPAS = Path(__file__).resolve().parents[1] / "fixtures" / "capas"
FUENTE_PRUEBA = "test-importacion"
LICENCIA_PRUEBA = "CC BY 4.0"
PRIMERA_CARGA = datetime(2026, 12, 18, tzinfo=UTC)
SEGUNDA_CARGA = datetime(2026, 12, 19, tzinfo=UTC)
TOTAL_COLEGIOS_MUESTRA = 10


def equipamientos_de_la_muestra():
    return normalizar_feed(
        (CARPETA_CAPAS / "centros_educativos_muestra.xml").read_bytes(),
        CAPA_CENTROS_EDUCATIVOS.categorias,
    )


def contar_filas(session: Session) -> int:
    consulta = (
        select(func.count()).select_from(Equipamiento).where(Equipamiento.fuente == FUENTE_PRUEBA)
    )
    return session.execute(consulta).scalar_one()


def test_importar_inserta_todos_los_equipamientos_normalizados(session: Session):
    # Arrange
    equipamientos = equipamientos_de_la_muestra().equipamientos

    # Act
    importar(session, equipamientos, FUENTE_PRUEBA, LICENCIA_PRUEBA, PRIMERA_CARGA)

    # Assert
    assert contar_filas(session) == TOTAL_COLEGIOS_MUESTRA


def test_reimportar_la_misma_carga_no_duplica_filas(session: Session):
    # Arrange
    equipamientos = equipamientos_de_la_muestra().equipamientos
    importar(session, equipamientos, FUENTE_PRUEBA, LICENCIA_PRUEBA, PRIMERA_CARGA)

    # Act
    importar(session, equipamientos, FUENTE_PRUEBA, LICENCIA_PRUEBA, SEGUNDA_CARGA)

    # Assert
    assert contar_filas(session) == TOTAL_COLEGIOS_MUESTRA


def test_reimportar_actualiza_nombre_y_fecha_de_las_filas_modificadas(session: Session):
    # Arrange: la misma entrada con otro nombre en la segunda descarga
    equipamientos = equipamientos_de_la_muestra().equipamientos
    importar(session, equipamientos, FUENTE_PRUEBA, LICENCIA_PRUEBA, PRIMERA_CARGA)
    modificado = replace(equipamientos[0], nombre="NOMBRE NUEVO DEL CENTRO")
    cambios = [modificado, *equipamientos[1:]]

    # Act
    importar(session, cambios, FUENTE_PRUEBA, LICENCIA_PRUEBA, SEGUNDA_CARGA)

    # Assert
    fila = session.execute(
        select(Equipamiento).where(
            Equipamiento.fuente == FUENTE_PRUEBA,
            Equipamiento.id_externo == modificado.id_externo,
        )
    ).scalar_one()
    assert fila.nombre == "NOMBRE NUEVO DEL CENTRO"
    assert fila.descargado_en == SEGUNDA_CARGA
    assert contar_filas(session) == TOTAL_COLEGIOS_MUESTRA


def test_importar_guarda_fuente_licencia_categoria_y_coordenadas(session: Session):
    # Arrange
    equipamiento = equipamientos_de_la_muestra().equipamientos[0]

    # Act
    importar(session, [equipamiento], FUENTE_PRUEBA, LICENCIA_PRUEBA, PRIMERA_CARGA)

    # Assert
    registro = session.execute(
        text(
            "SELECT fuente, licencia, categoria, ST_Y(geom::geometry) AS lat, "
            "ST_X(geom::geometry) AS lon FROM equipamientos "
            "WHERE fuente = :fuente AND id_externo = :id_externo"
        ),
        {"fuente": FUENTE_PRUEBA, "id_externo": equipamiento.id_externo},
    ).one()
    assert registro.fuente == FUENTE_PRUEBA
    assert registro.licencia == LICENCIA_PRUEBA
    assert registro.categoria == "colegio"
    assert registro.lat == pytest.approx(equipamiento.lat)
    assert registro.lon == pytest.approx(equipamiento.lon)


def test_importar_lista_vacia_no_modifica_la_tabla(session: Session):
    # Arrange
    importar(
        session,
        equipamientos_de_la_muestra().equipamientos,
        FUENTE_PRUEBA,
        LICENCIA_PRUEBA,
        PRIMERA_CARGA,
    )

    # Act
    resumen = importar(session, [], FUENTE_PRUEBA, LICENCIA_PRUEBA, SEGUNDA_CARGA)

    # Assert
    assert resumen.procesados == 0
    assert contar_filas(session) == TOTAL_COLEGIOS_MUESTRA
