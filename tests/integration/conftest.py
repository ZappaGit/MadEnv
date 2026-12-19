from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
NOMBRE_BASE_TEST = "entorno_test"
URL_ADMINISTRACION = "postgresql://entorno:entorno@localhost:5432/entorno"


def _crear_base_test_si_falta() -> None:
    # CREATE DATABASE no se puede ejecutar dentro de una transacción: conexión en autocommit.
    with psycopg.connect(URL_ADMINISTRACION, autocommit=True) as conexion:
        existe = conexion.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (NOMBRE_BASE_TEST,)
        ).fetchone()
        if existe is None:
            conexion.execute(f'CREATE DATABASE "{NOMBRE_BASE_TEST}"')


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    _crear_base_test_si_falta()
    assert get_settings().database_url.endswith(f"/{NOMBRE_BASE_TEST}")
    engine = create_engine(get_settings().database_url)
    configuracion = Config(str(RAIZ_PROYECTO / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ_PROYECTO / "migrations"))
    command.upgrade(configuracion, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    # Cada test corre dentro de una transacción que se revierte al final: aislamiento sin truncar.
    connection = engine.connect()
    transaccion = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        transaccion.rollback()
        session.close()
        connection.close()
