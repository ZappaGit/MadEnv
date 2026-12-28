from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.config import Settings

RAIZ = Path(__file__).resolve().parents[2]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if Path(__file__).parent in item.path.parents:
            item.add_marker(pytest.mark.integracion)


@pytest.fixture(scope="session")
def url_bd() -> Iterator[URL]:
    """Base de datos desechable en el servidor configurado: no toca los datos locales."""
    url = make_url(Settings().database_url)
    nombre = f"madenv_test_{uuid4().hex[:12]}"
    servidor = create_engine(
        url, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 5}
    )
    with servidor.connect() as conexion:
        conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
    try:
        yield url.set(database=nombre)
    finally:
        with servidor.connect() as conexion:
            conexion.execute(text(f'DROP DATABASE "{nombre}" WITH (FORCE)'))
        servidor.dispose()


@pytest.fixture(scope="session")
def alembic_config(url_bd: URL) -> Config:
    config = Config(RAIZ / "alembic.ini")
    config.attributes["url"] = url_bd
    return config


@pytest.fixture
def engine(url_bd: URL, alembic_config: Config) -> Iterator[Engine]:
    command.upgrade(alembic_config, "head")
    engine = create_engine(url_bd)
    yield engine
    engine.dispose()


@pytest.fixture
def sesion(engine: Engine) -> Iterator[Session]:
    """Cada test trabaja en una transacción que se deshace al terminar."""
    with Session(engine) as sesion:
        yield sesion
        sesion.rollback()
