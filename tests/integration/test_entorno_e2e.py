import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from sqlalchemy import Engine, delete, insert
from sqlalchemy.orm import Session

from app.models.equipamiento import Equipamiento
from app.models.geocode_cache import GeocodeCache
from app.services.cache_redis import PREFIJO_CLAVE, get_cliente_redis
from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.importacion import importar_contenido
from app.services.normalizer import EquipamientoNormalizado, normalizar_feed

# Marcador e2e: arranca uvicorn como subproceso contra entorno_test y Redis /15.
pytestmark = [pytest.mark.integration, pytest.mark.e2e]

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
MUESTRA = RAIZ_PROYECTO / "tests" / "fixtures" / "capas" / "centros_educativos_muestra.xml"
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION = "calle mayor 1 madrid"
CLAVE_CACHE = "CALLE MAYOR 1 MADRID"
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


@pytest.fixture
def datos_e2e(engine: Engine) -> Iterator[EquipamientoNormalizado]:
    """Importa la muestra y siembra la caché de Postgres: el test no llama a CartoCiudad."""
    contenido = MUESTRA.read_bytes()
    colegio = normalizar_feed(contenido).equipamientos[0]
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


def test_entorno_por_http_devuelve_el_colegio_importado_con_su_procedencia(
    servidor: str, datos_e2e: EquipamientoNormalizado
):
    # Act
    respuesta = httpx.get(f"{servidor}/entorno", params={"direccion": DIRECCION}, timeout=10)

    # Assert
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    cercanos = cuerpo["categorias"]["colegio"]["hasta_500_m"]
    colegio = next(e for e in cercanos if e["nombre"] == datos_e2e.nombre)
    assert colegio["distancia_m"] < 1
    assert colegio["fuente"] == CAPA_CENTROS_EDUCATIVOS.fuente
    assert colegio["licencia"] == CAPA_CENTROS_EDUCATIVOS.licencia
    assert colegio["descargado_en"].startswith("2026-12-19")
    assert "no un ranking de admisión" in cuerpo["aviso"]
