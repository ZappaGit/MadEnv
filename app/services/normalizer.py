"""Convierte los datos de cada fuente en registros uniformes."""

import html
import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from app.capas import Registro

# Rectángulo que contiene el municipio de Madrid, con margen.
LATITUDES = (40.30, 40.66)
LONGITUDES = (-3.90, -3.50)

RAMA_EDUCACION = "/CentrosEducacion"
TIPOS_DE_CENTRO = {
    "ColegiosPublicos": "Colegio público",
    "ColegiosPrivadosConcertados": "Colegio privado o concertado",
    "EscuelasInfantilesPublicas": "Escuela infantil pública",
    "EscuelasInfantilesPrivadasGuarderias": "Escuela infantil privada",
    "InstitutosEnseñanzaSecundaria": "Instituto de educación secundaria",
    "CentrosFormacionProfesionalPublicos": "Formación profesional pública",
    "CentrosFormacionProfesionalPrivadosConcertados": "Formación profesional privada o concertada",
    "CentrosEducacionAdultos": "Educación de personas adultas",
    "CentrosPublicosEducacionEspecial": "Educación especial pública",
    "CentrosPrivadosConcertadosEducacionEspecial": "Educación especial privada o concertada",
}
# Algunos centros llegan sin tipo; solo se aceptan si el nombre lo deja claro.
NOMBRES_DE_CENTRO = ("colegio ", "escuela infantil ")


class FormatoInesperado(Exception):
    """La fuente no tiene la estructura conocida."""


@dataclass(frozen=True)
class Normalizado:
    registros: list[Registro]
    descartados: Counter[str] = field(default_factory=Counter)


def normalizar_centros_educativos(contenido: bytes) -> Normalizado:
    """Lee el JSON de «Centros educativos en Madrid» (datos.madrid.es, 300614).

    Usa la latitud y longitud de la fuente. Sus coordenadas X/Y no son fiables: ver CAPAS.md.
    """
    try:
        datos = json.loads(contenido)
    except ValueError as error:
        raise FormatoInesperado("no es JSON") from error
    centros = datos.get("@graph") if isinstance(datos, dict) else None
    if not isinstance(centros, list) or not all(isinstance(c, dict) for c in centros):
        raise FormatoInesperado("falta la lista @graph")

    registros: dict[str, Registro] = {}
    descartados: Counter[str] = Counter()
    for centro in centros:
        id_externo = str(centro.get("id") or "")
        nombre = " ".join(html.unescape(centro.get("title") or "").split())
        coordenadas = _coordenadas(centro.get("location"))
        if not id_externo or not nombre:
            descartados["sin identificador o nombre"] += 1
        elif not _es_centro_educativo(centro.get("@type") or "", nombre):
            descartados["no es un centro educativo"] += 1
        elif coordenadas is None:
            descartados["sin coordenadas válidas"] += 1
        elif id_externo in registros:
            descartados["identificador repetido"] += 1
        else:
            tipo = TIPOS_DE_CENTRO.get((centro.get("@type") or "").rsplit("/", 1)[-1])
            registros[id_externo] = Registro(id_externo, nombre, *coordenadas, tipo=tipo)
    return Normalizado(list(registros.values()), descartados)


def _es_centro_educativo(tipo: str, nombre: str) -> bool:
    if tipo:
        return RAMA_EDUCACION in tipo
    return nombre.lower().startswith(NOMBRES_DE_CENTRO)


def _coordenadas(ubicacion: Any) -> tuple[float, float] | None:
    try:
        lat, lon = float(ubicacion["latitude"]), float(ubicacion["longitude"])
    except (KeyError, TypeError, ValueError):
        return None
    dentro = LATITUDES[0] <= lat <= LATITUDES[1] and LONGITUDES[0] <= lon <= LONGITUDES[1]
    return (lat, lon) if dentro else None
