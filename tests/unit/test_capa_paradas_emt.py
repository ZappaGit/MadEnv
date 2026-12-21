import csv
import io
import re
from datetime import date
from pathlib import Path

import pytest
from pyproj import Transformer

from app.services.capas import CAPA_PARADAS_EMT
from app.services.importacion import normalizar_capa
from app.services.normalizer_fuentes import MOTIVO_FUERA_DE_VIGENCIA, normalizar_paradas_emt

CARPETA = Path(__file__).resolve().parents[1] / "fixtures" / "capas"
MUESTRA = (CARPETA / "paradas_emt_muestra.csv").read_bytes()
RUTA_REFERENCIA = (CARPETA / "ruta_emt_referencia.kml").read_text(encoding="utf-8")
FECHA_MUESTRA = date(2026, 12, 21)
PARADAS_MEDIDAS = ("716", "2304", "2307")
TOLERANCIA_RUTA_M = 25.0

A_METROS = Transformer.from_crs("EPSG:4326", "EPSG:25830", always_xy=True)


def _distancia_a_ruta_m(lon: float, lat: float) -> float:
    """Distancia mínima, en metros, desde un punto a los vértices de la ruta de referencia."""
    x, y = A_METROS.transform(lon, lat)
    vertices = []
    for bloque in re.findall(r"<coordinates>(.*?)</coordinates>", RUTA_REFERENCIA, re.S):
        for par in bloque.split():
            lon_v, lat_v = map(float, par.split(",")[:2])
            vertices.append(A_METROS.transform(lon_v, lat_v))
    return min(((x - vx) ** 2 + (y - vy) ** 2) ** 0.5 for vx, vy in vertices)


@pytest.fixture
def resultado():
    return normalizar_capa(MUESTRA, CAPA_PARADAS_EMT)


def test_capa_paradas_emt_usa_las_condiciones_de_emt_con_atribucion():
    # Arrange / Act / Assert
    assert "Powered by EMT de Madrid" in CAPA_PARADAS_EMT.licencia
    assert len(CAPA_PARADAS_EMT.licencia) <= 255
    assert "900023-0" in CAPA_PARADAS_EMT.fuente


def test_normalizar_paradas_emt_agrupa_cada_parada_una_sola_vez(resultado):
    # Arrange: la parada 4514 aparece en 6 filas (una por línea y sentido)

    # Act
    ids = sorted(e.id_externo for e in resultado.equipamientos)

    # Assert
    assert ids == ["2304", "2307", "4514", "716"]
    assert {e.categoria for e in resultado.equipamientos} == {"parada_emt"}
    assert MOTIVO_FUERA_DE_VIGENCIA not in resultado.descartados


def test_normalizar_paradas_emt_quita_el_relleno_del_nombre(resultado):
    # Arrange: el campo descparada viene con espacios a la derecha
    parada = next(e for e in resultado.equipamientos if e.id_externo == "716")

    # Act / Assert
    assert parada.nombre == "Cartagena-López de Hoyos"


@pytest.mark.parametrize("parada", PARADAS_MEDIDAS)
def test_normalizar_paradas_emt_coincide_con_la_ruta_oficial_en_datum_ed50(resultado, parada: str):
    # Arrange: la ruta de referencia del KML de EMT (línea 001) pasa junto a estas paradas
    equipamiento = next(e for e in resultado.equipamientos if e.id_externo == parada)

    # Act
    distancia = _distancia_a_ruta_m(equipamiento.lon, equipamiento.lat)

    # Assert
    assert distancia <= TOLERANCIA_RUTA_M


@pytest.mark.parametrize("parada", PARADAS_MEDIDAS)
def test_interpretar_las_coordenadas_como_etrs89_se_aleja_de_la_ruta(parada: str):
    # Arrange: prueba de la decisión. Leer las coordenadas como ETRS89 (EPSG:25830) en vez de
    # ED50 desplaza cada parada varias decenas de metros; el test falla si alguien lo cambia.
    etrs89 = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)
    filas = list(csv.reader(io.StringIO(MUESTRA.decode("utf-8").lstrip("\r\n"))))
    campos = next(f for f in filas if f[6] == parada)

    # Act
    lon, lat = etrs89.transform(float(campos[12]), float(campos[13]))

    # Assert
    assert _distancia_a_ruta_m(lon, lat) > TOLERANCIA_RUTA_M


def test_normalizar_paradas_emt_descarta_filas_fuera_de_vigencia_y_las_cuenta():
    # Arrange: una fila de la parada 4514 con fin de vigencia en 2026-12-01
    lineas = MUESTRA.decode("utf-8").split("\r\n")
    indice = next(i for i, linea in enumerate(lineas) if ",4514," in linea)
    lineas[indice] = lineas[indice].replace("2999-12-31 23:59:59", "2026-12-01 23:59:59", 1)
    contenido = "\r\n".join(lineas).encode("utf-8")

    # Act
    resultado = normalizar_paradas_emt(contenido, FECHA_MUESTRA)

    # Assert
    assert resultado.descartados == {MOTIVO_FUERA_DE_VIGENCIA: 1}
    assert "4514" in {e.id_externo for e in resultado.equipamientos}
