from fastapi.testclient import TestClient

from app.main import app


def test_health_devuelve_200_y_estado_ok():
    cliente = TestClient(app)

    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}
