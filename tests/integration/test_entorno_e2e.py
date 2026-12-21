from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from app.api.seguridad import CABECERA_CLAVE
from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.normalizer import EquipamientoNormalizado

# Marcador e2e: arranca uvicorn como subproceso contra entorno_test y Redis /15.
pytestmark = [pytest.mark.integration, pytest.mark.e2e]

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
MUESTRA = RAIZ_PROYECTO / "tests" / "fixtures" / "capas" / "centros_educativos_muestra.xml"
DESCARGADO_EN = datetime(2026, 12, 19, tzinfo=UTC)
DIRECCION = "calle mayor 1 madrid"
CLAVE_CACHE = "CALLE MAYOR 1 MADRID"
CLIENTE_E2E = "e2e-agente"
SEGUNDOS_ESPERA_ARRANQUE = 15.0


def test_entorno_por_http_sin_clave_devuelve_401(servidor: str, datos_e2e: EquipamientoNormalizado):
    # Act
    respuesta = httpx.get(f"{servidor}/entorno", params={"direccion": DIRECCION}, timeout=10)

    # Assert
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "clave_api_requerida"


def test_entorno_por_http_devuelve_el_colegio_importado_con_su_procedencia(
    servidor: str, datos_e2e: EquipamientoNormalizado, clave_e2e: str
):
    # Act
    respuesta = httpx.get(
        f"{servidor}/entorno",
        params={"direccion": DIRECCION},
        headers={CABECERA_CLAVE: clave_e2e},
        timeout=10,
    )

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
