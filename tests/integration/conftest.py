from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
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
