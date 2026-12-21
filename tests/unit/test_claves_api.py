import hashlib

from app.services.claves_api import generar_clave, hash_clave

LONGITUD_MINIMA_CLAVE = 32


def test_generar_clave_devuelve_valores_distintos_y_con_entropia_suficiente():
    # Act
    claves = {generar_clave() for _ in range(20)}

    # Assert
    assert len(claves) == 20
    assert all(len(clave) >= LONGITUD_MINIMA_CLAVE for clave in claves)


def test_hash_clave_es_sha256_en_hexadecimal():
    # Arrange
    clave = "clave-de-prueba"

    # Act
    hash_obtenido = hash_clave(clave)

    # Assert
    assert hash_obtenido == hashlib.sha256(clave.encode()).hexdigest()


def test_hash_clave_no_contiene_la_clave_en_claro():
    # Arrange
    clave = generar_clave()

    # Act
    hash_obtenido = hash_clave(clave)

    # Assert
    assert clave not in hash_obtenido
    assert hash_obtenido == hash_clave(clave)
