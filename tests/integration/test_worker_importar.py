import asyncio
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import respx
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento
from app.services.capas import CAPA_CENTROS_EDUCATIVOS, CapaFuente
from app.workers.importar import WorkerSettings, importar_capa, importar_capa_por_clave

pytestmark = pytest.mark.integration

MUESTRA = (
    Path(__file__).resolve().parents[1] / "fixtures" / "capas" / "centros_educativos_muestra.xml"
)
URL_MUESTRA = "https://example.invalid/centros-muestra.geo"
CAPA_PRUEBA = CapaFuente(
    fuente="test-worker-importar",
    licencia="CC BY 4.0",
    url_descarga=URL_MUESTRA,
    categorias=CAPA_CENTROS_EDUCATIVOS.categorias,
)


def _borrar_fuente_prueba(engine: Engine) -> None:
    # El worker confirma en la base de test: se borran solo las filas de esta fuente.
    with Session(engine) as sesion:
        sesion.execute(delete(Equipamiento).where(Equipamiento.fuente == CAPA_PRUEBA.fuente))
        sesion.commit()


@pytest.fixture
def limpiar_fuente_prueba(engine: Engine) -> Iterator[None]:
    _borrar_fuente_prueba(engine)
    yield
    _borrar_fuente_prueba(engine)


def _contar(engine: Engine) -> int:
    with Session(engine) as sesion:
        consulta = (
            select(func.count())
            .select_from(Equipamiento)
            .where(Equipamiento.fuente == CAPA_PRUEBA.fuente)
        )
        return sesion.execute(consulta).scalar_one()


@respx.mock
def test_importar_capa_descarga_normaliza_e_importa_en_la_base_de_test(
    engine: Engine, limpiar_fuente_prueba: None
):
    # Arrange
    respx.get(URL_MUESTRA).mock(return_value=httpx.Response(200, content=MUESTRA.read_bytes()))

    # Act
    resultado = asyncio.run(importar_capa(CAPA_PRUEBA))

    # Assert
    assert resultado["procesados"] == 10
    assert resultado["descartados"] == {"sin_categoria": 3, "categoria_no_incluida": 3}
    assert _contar(engine) == 10


@respx.mock
def test_importar_capa_es_idempotente_al_repetirse(engine: Engine, limpiar_fuente_prueba: None):
    # Arrange
    respx.get(URL_MUESTRA).mock(return_value=httpx.Response(200, content=MUESTRA.read_bytes()))

    # Act
    asyncio.run(importar_capa(CAPA_PRUEBA))
    asyncio.run(importar_capa(CAPA_PRUEBA))

    # Assert
    assert _contar(engine) == 10


@respx.mock
def test_importar_capa_no_escribe_nada_si_la_descarga_falla(
    engine: Engine, limpiar_fuente_prueba: None
):
    # Arrange
    respx.get(URL_MUESTRA).mock(return_value=httpx.Response(503))

    # Act / Assert
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(importar_capa(CAPA_PRUEBA))
    assert _contar(engine) == 0


def test_worker_registra_el_trabajo_de_centros_educativos():
    # Arrange / Act / Assert
    assert importar_capa_por_clave in WorkerSettings.functions
