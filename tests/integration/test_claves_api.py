import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.cli import ejecutar
from app.models.clave_api import ClaveApi
from app.services.claves_api import crear_clave, hash_clave, validar_clave

pytestmark = pytest.mark.integration


def test_crear_clave_guarda_solo_el_hash(session: Session):
    # Act
    clave = crear_clave(session, "agente-prueba")

    # Assert
    filas = session.scalars(select(ClaveApi).where(ClaveApi.cliente == "agente-prueba")).all()
    assert len(filas) == 1
    assert filas[0].hash == hash_clave(clave)
    assert clave not in filas[0].hash


def test_validar_clave_acepta_una_clave_activa(session: Session):
    # Arrange
    clave = crear_clave(session, "agente-prueba")

    # Act
    autorizado = validar_clave(session, clave)

    # Assert
    assert autorizado is not None
    assert autorizado.cliente == "agente-prueba"
    assert autorizado.hash == hash_clave(clave)


def test_validar_clave_rechaza_una_clave_desactivada(session: Session):
    # Arrange
    clave = crear_clave(session, "agente-prueba")
    session.execute(update(ClaveApi).where(ClaveApi.hash == hash_clave(clave)).values(activa=False))

    # Act
    autorizado = validar_clave(session, clave)

    # Assert
    assert autorizado is None


def test_validar_clave_rechaza_una_clave_desconocida(session: Session):
    # Act
    autorizado = validar_clave(session, "clave-que-nunca-existio")

    # Assert
    assert autorizado is None


def test_cli_crear_clave_devuelve_una_clave_que_la_api_acepta(session: Session):
    # Act
    salida = ejecutar(["crear-clave", "agente-cli"], session)

    # Assert
    autorizado = validar_clave(session, salida.strip())
    assert autorizado is not None
    assert autorizado.cliente == "agente-cli"
