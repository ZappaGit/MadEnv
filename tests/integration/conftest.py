import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import httpx
import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, delete, insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.clave_api import ClaveApi
from app.models.equipamiento import Equipamiento
from app.models.geocode_cache import GeocodeCache
from app.services.cache_redis import PREFIJO_CLAVE, get_cliente_redis
from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.claves_api import crear_clave
from app.services.importacion import importar_contenido
from app.services.normalizer import EquipamientoNormalizado, normalizar_feed

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
MUESTRA = RAIZ_PROYECTO / "tests" / "fixtures" / "capas" / "centros_educativos_muestra.xml"
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION = "calle mayor 1 madrid"
CLAVE_CACHE = "CALLE MAYOR 1 MADRID"
CLIENTE_E2E = "e2e-agente"
SEGUNDOS_ESPERA_ARRANQUE = 15.0


def _puerto_libre() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _esperar_arranque(url: str) -> None:
    limite = time.monotonic() + SEGUNDOS_ESPERA_ARRANQUE
    while time.monotonic() < limite:
        try:
            if httpx.get(f"{url}/health", timeout=1.0).status_code == 200:
                return
        except httpx.TransportError:
            time.sleep(0.2)
    raise RuntimeError("uvicorn no respondió a /health a tiempo")


@pytest.fixture
def servidor() -> Iterator[str]:
    puerto = _puerto_libre()
    proceso = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(puerto),
            "--log-level",
            "warning",
        ],
        cwd=RAIZ_PROYECTO,
        env=os.environ.copy(),
    )
    url = f"http://127.0.0.1:{puerto}"
    try:
        _esperar_arranque(url)
        yield url
    finally:
        proceso.terminate()
        proceso.wait(timeout=10)


def _limpiar(engine: Engine) -> None:
    with Session(engine) as sesion:
        sesion.execute(
            delete(Equipamiento).where(Equipamiento.fuente == CAPA_CENTROS_EDUCATIVOS.fuente)
        )
        sesion.execute(delete(GeocodeCache).where(GeocodeCache.clave == CLAVE_CACHE))
        sesion.commit()
    get_cliente_redis().delete(PREFIJO_CLAVE + CLAVE_CACHE)


def _limpiar_claves(engine: Engine) -> None:
    with Session(engine) as sesion:
        sesion.execute(delete(ClaveApi).where(ClaveApi.cliente == CLIENTE_E2E))
        sesion.commit()


@pytest.fixture
def clave_e2e(engine: Engine) -> Iterator[str]:
    """Clave real en la base de test: el servidor de la prueba la valida contra ella."""
    _limpiar_claves(engine)
    with Session(engine) as sesion:
        clave = crear_clave(sesion, CLIENTE_E2E)
        sesion.commit()
    try:
        yield clave
    finally:
        _limpiar_claves(engine)


@pytest.fixture
def datos_e2e(engine: Engine) -> Iterator[EquipamientoNormalizado]:
    """Importa la muestra y siembra la caché de Postgres: el test no llama a CartoCiudad."""
    contenido = MUESTRA.read_bytes()
    colegio = normalizar_feed(contenido, CAPA_CENTROS_EDUCATIVOS.categorias).equipamientos[0]
    _limpiar(engine)
    with Session(engine) as sesion:
        importar_contenido(sesion, contenido, CAPA_CENTROS_EDUCATIVOS, DESCARGADO_EN)
        sesion.execute(
            insert(GeocodeCache).values(
                clave=CLAVE_CACHE,
                lat=colegio.lat,
                lon=colegio.lon,
                direccion="CALLE MAYOR 1, Madrid",
                id_cartociudad="e2e",
            )
        )
        sesion.commit()
    try:
        yield colegio
    finally:
        _limpiar(engine)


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
