import math
from collections import Counter
from dataclasses import dataclass
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree as XmlSeguro
from defusedxml.common import DefusedXmlException

ESPACIO_ATOM = "{http://www.w3.org/2005/Atom}"
ESPACIO_GEO = "{http://www.w3.org/2003/01/geo/wgs84_pos#}"

URI_CATEGORIAS_CENTROS = "https://datos.madrid.es/egob/kos/entidadesYorganismos/CentrosEducacion/"
# Única fuente de verdad de qué entradas entran en la capa y con qué categoría interna.
# Para ampliar la capa basta con añadir aquí una URI (ver docs/CAPAS.md).
CATEGORIAS_INCLUIDAS: dict[str, str] = {
    f"{URI_CATEGORIAS_CENTROS}ColegiosPublicos": "colegio",
    f"{URI_CATEGORIAS_CENTROS}ColegiosPrivadosConcertados": "colegio",
}

# Caja envolvente de la Comunidad de Madrid con margen: sirve para detectar coordenadas
# vacías, cero o intercambiadas, no para decidir si un centro es "de Madrid" municipal.
LAT_MINIMA_VALIDA = 40.0
LAT_MAXIMA_VALIDA = 41.0
LON_MINIMA_VALIDA = -4.5
LON_MAXIMA_VALIDA = -3.0

MOTIVO_SIN_CATEGORIA = "sin_categoria"
MOTIVO_CATEGORIA_NO_INCLUIDA = "categoria_no_incluida"
MOTIVO_SIN_NOMBRE = "sin_nombre"
MOTIVO_SIN_ID = "sin_id"
MOTIVO_COORDENADAS_NO_VALIDAS = "coordenadas_no_validas"
MOTIVO_DUPLICADO = "duplicado"


@dataclass(frozen=True)
class EquipamientoNormalizado:
    id_externo: str
    categoria: str
    nombre: str
    lat: float
    lon: float


@dataclass(frozen=True)
class ResultadoNormalizacion:
    equipamientos: list[EquipamientoNormalizado]
    descartados: dict[str, int]


def normalizar_feed(contenido: bytes) -> ResultadoNormalizacion:
    """Convierte un feed Atom de centros en equipamientos listos para importar.

    Cada entrada descartada se cuenta por motivo: nada desaparece en silencio.
    """
    raiz = _parsear(contenido)
    descartados: Counter[str] = Counter()
    ids_vistos: set[str] = set()
    equipamientos: list[EquipamientoNormalizado] = []
    for entrada in raiz.findall(f"{ESPACIO_ATOM}entry"):
        resultado = _normalizar_entrada(entrada)
        if isinstance(resultado, str):
            descartados[resultado] += 1
        elif resultado.id_externo in ids_vistos:
            descartados[MOTIVO_DUPLICADO] += 1
        else:
            ids_vistos.add(resultado.id_externo)
            equipamientos.append(resultado)
    return ResultadoNormalizacion(equipamientos=equipamientos, descartados=dict(descartados))


def _parsear(contenido: bytes) -> Element:
    try:
        raiz: Element = XmlSeguro.fromstring(contenido)
        return raiz
    except (ParseError, DefusedXmlException) as error:
        raise ValueError("El contenido no es un feed Atom válido.") from error


def _normalizar_entrada(entrada: Element) -> EquipamientoNormalizado | str:
    categorias = [c.get("term", "") for c in entrada.findall(f"{ESPACIO_ATOM}category")]
    if not categorias:
        return MOTIVO_SIN_CATEGORIA
    categoria = next(
        (CATEGORIAS_INCLUIDAS[c] for c in categorias if c in CATEGORIAS_INCLUIDAS), None
    )
    if categoria is None:
        return MOTIVO_CATEGORIA_NO_INCLUIDA
    nombre = _texto(entrada, f"{ESPACIO_ATOM}title")
    if not nombre:
        return MOTIVO_SIN_NOMBRE
    id_externo = _texto(entrada, f"{ESPACIO_ATOM}id")
    if not id_externo:
        return MOTIVO_SIN_ID
    coordenadas = _coordenadas(entrada)
    if coordenadas is None:
        return MOTIVO_COORDENADAS_NO_VALIDAS
    lat, lon = coordenadas
    return EquipamientoNormalizado(
        id_externo=id_externo,
        categoria=categoria,
        nombre=nombre,
        lat=lat,
        lon=lon,
    )


def _texto(entrada: Element, etiqueta: str) -> str:
    elemento = entrada.find(etiqueta)
    if elemento is None or elemento.text is None:
        return ""
    return elemento.text.strip()


def _coordenadas(entrada: Element) -> tuple[float, float] | None:
    # Se leen geo:lat y geo:long; georss:point usa otro separador (\xa0) y se ignora.
    lat = _numero(_texto(entrada, f"{ESPACIO_GEO}lat"))
    lon = _numero(_texto(entrada, f"{ESPACIO_GEO}long"))
    if lat is None or lon is None:
        return None
    if not (LAT_MINIMA_VALIDA <= lat <= LAT_MAXIMA_VALIDA):
        return None
    if not (LON_MINIMA_VALIDA <= lon <= LON_MAXIMA_VALIDA):
        return None
    return lat, lon


def _numero(texto: str) -> float | None:
    try:
        valor = float(texto)
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None
