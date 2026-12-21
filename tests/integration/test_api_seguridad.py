from collections.abc import Iterator

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.seguridad import CABECERA_CLAVE, obtener_limitador
from app.db import get_session
from app.main import app
from app.services.cache_geocodificacion import obtener_cache
from app.services.claves_api import crear_clave
from app.services.limite_peticiones import LimitadorPeticiones
from tests.integration.test_api_entorno import CacheEnMemoria

pytestmark = pytest.mark.integration

LIMITE_DE_PRUEBA = 2
INSTANTE_FIJO = 1_000.0


@pytest.fixture
def cliente_protegido(session: Session) -> Iterator[TestClient]:
    # La validación real de la clave y del límite se ejecuta: solo se cambian la base y Redis.
    # Un único limitador para toda la prueba: los contadores deben acumularse entre peticiones.
    limitador = LimitadorPeticiones(
        fakeredis.FakeRedis(), limite=LIMITE_DE_PRUEBA, ventana_s=60, reloj=lambda: INSTANTE_FIJO
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[obtener_cache] = CacheEnMemoria
    app.dependency_overrides[obtener_limitador] = lambda: limitador
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()


def test_peticion_sin_clave_recibe_401_con_sugerencia(cliente_protegido: TestClient):
    # Act
    respuesta = cliente_protegido.get("/capas")

    # Assert
    assert respuesta.status_code == 401
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "clave_api_requerida"
    assert cuerpo["sugerencia"]


def test_clave_desconocida_recibe_401(cliente_protegido: TestClient):
    # Act
    respuesta = cliente_protegido.get("/capas", headers={CABECERA_CLAVE: "inventada"})

    # Assert
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "clave_api_no_valida"


def test_clave_valida_accede_al_catalogo(cliente_protegido: TestClient, session: Session):
    # Arrange
    clave = crear_clave(session, "agente-prueba")

    # Act
    respuesta = cliente_protegido.get("/capas", headers={CABECERA_CLAVE: clave})

    # Assert
    assert respuesta.status_code == 200


def test_entorno_y_geocodificar_tambien_exigen_clave(cliente_protegido: TestClient):
    # Act
    respuestas = [
        cliente_protegido.get("/entorno", params={"direccion": "calle mayor 1 madrid"}),
        cliente_protegido.get("/geocodificar", params={"direccion": "calle mayor 1 madrid"}),
    ]

    # Assert
    assert [r.status_code for r in respuestas] == [401, 401]


def test_superar_el_limite_por_clave_devuelve_429_con_retry_after(
    cliente_protegido: TestClient, session: Session
):
    # Arrange
    clave = crear_clave(session, "agente-prueba")
    cabeceras = {CABECERA_CLAVE: clave}
    for _ in range(LIMITE_DE_PRUEBA):
        cliente_protegido.get("/capas", headers=cabeceras)

    # Act
    respuesta = cliente_protegido.get("/capas", headers=cabeceras)

    # Assert
    assert respuesta.status_code == 429
    assert int(respuesta.headers["Retry-After"]) >= 1
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "limite_superado"
    assert cuerpo["sugerencia"]


def test_el_limite_es_independiente_por_clave(cliente_protegido: TestClient, session: Session):
    # Arrange
    clave_agotada = crear_clave(session, "agente-agotado")
    clave_nueva = crear_clave(session, "agente-nuevo")
    for _ in range(LIMITE_DE_PRUEBA + 1):
        cliente_protegido.get("/capas", headers={CABECERA_CLAVE: clave_agotada})

    # Act
    respuesta = cliente_protegido.get("/capas", headers={CABECERA_CLAVE: clave_nueva})

    # Assert
    assert respuesta.status_code == 200


@pytest.mark.parametrize("ruta", ["/health", "/openapi.json", "/llms.txt"])
def test_rutas_de_descubrimiento_no_piden_clave(cliente_protegido: TestClient, ruta: str):
    # Act
    respuesta = cliente_protegido.get(ruta)

    # Assert
    assert respuesta.status_code == 200


def test_openapi_documenta_la_cabecera_de_clave_y_los_errores_de_acceso(
    cliente_protegido: TestClient,
):
    # Act
    esquema = cliente_protegido.get("/openapi.json").json()

    # Assert
    esquemas_seguridad = esquema["components"]["securitySchemes"]
    assert any(s.get("name") == CABECERA_CLAVE for s in esquemas_seguridad.values())
    operacion = esquema["paths"]["/capas"]["get"]
    assert {"401", "429"} <= set(operacion["responses"])
