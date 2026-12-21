import re
from pathlib import Path

import pytest

from app.services.capas import CAPA_CENTROS_EDUCATIVOS
from app.services.normalizer import (
    MOTIVO_CATEGORIA_NO_INCLUIDA,
    MOTIVO_COORDENADAS_NO_VALIDAS,
    MOTIVO_DUPLICADO,
    MOTIVO_SIN_CATEGORIA,
    MOTIVO_SIN_NOMBRE,
    normalizar_feed,
)

CARPETA_CAPAS = Path(__file__).resolve().parents[1] / "fixtures" / "capas"
MUESTRA = (CARPETA_CAPAS / "centros_educativos_muestra.xml").read_bytes()
BLOQUES_MUESTRA = re.findall(rb"<entry>.*?</entry>", MUESTRA, flags=re.S)
PRIMER_PUBLICO = BLOQUES_MUESTRA[0]
CATEGORIAS_COLEGIOS = CAPA_CENTROS_EDUCATIVOS.categorias


def feed_con_entradas(*entradas: bytes) -> bytes:
    cabecera = MUESTRA[: MUESTRA.index(b"<entry>")]
    return cabecera + b"\n".join(entradas) + b"\n</feed>\n"


def test_normalizar_feed_conserva_solo_colegios_de_la_muestra_real():
    # Arrange / Act
    resultado = normalizar_feed(MUESTRA, CATEGORIAS_COLEGIOS)

    # Assert
    assert len(resultado.equipamientos) == 10
    assert {e.categoria for e in resultado.equipamientos} == {"colegio"}


def test_normalizar_feed_cuenta_cada_entrada_descartada_por_motivo():
    # Arrange / Act
    resultado = normalizar_feed(MUESTRA, CATEGORIAS_COLEGIOS)

    # Assert
    assert resultado.descartados == {
        MOTIVO_CATEGORIA_NO_INCLUIDA: 3,
        MOTIVO_SIN_CATEGORIA: 3,
    }


def test_normalizar_feed_toma_id_nombre_y_coordenadas_de_la_entrada():
    # Arrange / Act
    primero = normalizar_feed(feed_con_entradas(PRIMER_PUBLICO), CATEGORIAS_COLEGIOS).equipamientos[
        0
    ]

    # Assert
    assert primero.id_externo == "176850"
    assert primero.nombre == "CEIPSO Adolfo Suárez"
    assert primero.lat == pytest.approx(40.48860266655876)
    assert primero.lon == pytest.approx(-3.6525544243312855)


def test_normalizar_feed_descarta_la_segunda_aparicion_de_un_id_duplicado():
    # Arrange: duplicado sintético construido a partir de una entrada real
    contenido = feed_con_entradas(PRIMER_PUBLICO, PRIMER_PUBLICO)

    # Act
    resultado = normalizar_feed(contenido, CATEGORIAS_COLEGIOS)

    # Assert
    assert len(resultado.equipamientos) == 1
    assert resultado.descartados[MOTIVO_DUPLICADO] == 1


@pytest.mark.parametrize(
    ("sustitucion", "motivo"),
    [
        (
            (b"<geo:lat>40.48860266655876</geo:lat>", b"<geo:lat>99.0</geo:lat>"),
            MOTIVO_COORDENADAS_NO_VALIDAS,
        ),
        (
            (b"<geo:lat>40.48860266655876</geo:lat>", b"<geo:lat>no es un numero</geo:lat>"),
            MOTIVO_COORDENADAS_NO_VALIDAS,
        ),
        (
            (b"<geo:long>-3.6525544243312855</geo:long>", b""),
            MOTIVO_COORDENADAS_NO_VALIDAS,
        ),
        (
            ("<title>CEIPSO Adolfo Suárez</title>".encode(), b"<title>   </title>"),
            MOTIVO_SIN_NOMBRE,
        ),
    ],
)
def test_normalizar_feed_descarta_entradas_con_campos_invalidos(
    sustitucion: tuple[bytes, bytes], motivo: str
):
    # Arrange: variantes sintéticas de una entrada real con un campo estropeado
    antes, despues = sustitucion
    entrada_rota = PRIMER_PUBLICO.replace(antes, despues)

    # Act
    resultado = normalizar_feed(feed_con_entradas(entrada_rota), CATEGORIAS_COLEGIOS)

    # Assert
    assert resultado.equipamientos == []
    assert resultado.descartados == {motivo: 1}


def test_normalizar_feed_lanza_error_si_el_contenido_no_es_xml():
    # Arrange
    contenido = b"<html>error"

    # Act / Assert
    with pytest.raises(ValueError):
        normalizar_feed(contenido, CATEGORIAS_COLEGIOS)


def test_normalizar_feed_rechaza_xml_con_entidades_externas():
    # Arrange: el parser debe ser seguro frente a entidades externas (XXE)
    contenido = (
        b'<?xml version="1.0"?><!DOCTYPE feed [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>&x;</title></entry></feed>'
    )

    # Act / Assert
    with pytest.raises(ValueError):
        normalizar_feed(contenido, CATEGORIAS_COLEGIOS)
