import logging
import re
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.services.direcciones import normalizar_direccion

logger = logging.getLogger(__name__)

URL_CARTOCIUDAD_CANDIDATES = "https://www.cartociudad.es/geocoder/api/geocoder/candidates"
TIMEOUT_CARTOCIUDAD_S = 5.0
CODIGO_INE_MADRID = "28079"
TIPO_PORTAL = "portal"
MAX_CANDIDATOS_SUGERIDOS = 5
SUFIJO_MADRID = re.compile(r"\s*MADRID$")
TIPO_DE_VIA = re.compile(
    r"^(?P<tipo>C/|C\.|(?:CALLE|C|AVENIDA|AVDA|AV|PASEO|PLAZA|PZA|CAMINO|CARRETERA|CTRA"
    r"|TRAVESIA|RONDA|GLORIETA|BULEVAR|PASAJE|URBANIZACION|URB)(?=\s))\s*"
)
TIPOS_CANONICOS = {
    "C/": "CALLE",
    "C.": "CALLE",
    "C": "CALLE",
    "AV": "AVENIDA",
    "AVDA": "AVENIDA",
    "PZA": "PLAZA",
    "CTRA": "CARRETERA",
    "URB": "URBANIZACION",
}


@dataclass(frozen=True)
class Coordenadas:
    lat: float
    lon: float
    direccion: str
    id_cartociudad: str


@dataclass(frozen=True)
class CandidatoSugerido:
    direccion: str
    tipo: str


class ErrorGeocodificacion(Exception):
    codigo: str = "error_geocodificacion"
    estado_http: int = 422
    # Todo error lleva sugerencia: un agente debe poder actuar sin adivinar qué hacer.
    sugerencia_por_defecto: str = "Revise la dirección y vuelva a intentarlo."

    def __init__(
        self,
        mensaje: str,
        sugerencia: str | None = None,
        candidatos: tuple[CandidatoSugerido, ...] = (),
    ) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.sugerencia = sugerencia or self.sugerencia_por_defecto
        self.candidatos = candidatos


class DireccionNoEncontrada(ErrorGeocodificacion):
    codigo = "direccion_no_encontrada"
    estado_http = 422
    sugerencia_por_defecto = "Revise la escritura de la vía y el número."


class FueraDeMadrid(ErrorGeocodificacion):
    codigo = "fuera_de_madrid"
    estado_http = 422
    sugerencia_por_defecto = (
        "Indique una dirección del municipio de Madrid; otros municipios no están disponibles."
    )


class DireccionAmbigua(ErrorGeocodificacion):
    codigo = "direccion_ambigua"
    estado_http = 422
    sugerencia_por_defecto = "Indique el número de portal o elija una de las direcciones sugeridas."


class ErrorProveedor(ErrorGeocodificacion):
    codigo = "proveedor_no_disponible"
    estado_http = 502
    sugerencia_por_defecto = "El servicio de direcciones no responde. Reintente en unos minutos."


class CacheGeocodificacion(Protocol):
    def obtener(self, clave: str) -> Coordenadas | None: ...

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None: ...


def geocodificar(direccion: str, cliente: httpx.Client, cache: CacheGeocodificacion) -> Coordenadas:
    clave = normalizar_direccion(direccion)
    en_cache = cache.obtener(clave)
    if en_cache is not None:
        return en_cache
    candidatos = consultar_candidatos(cliente, direccion)
    coordenadas = clasificar_candidatos(clave, candidatos)
    cache.guardar(clave, coordenadas)
    return coordenadas


def consultar_candidatos(cliente: httpx.Client, direccion: str) -> list[dict[str, Any]]:
    try:
        respuesta = cliente.get(
            URL_CARTOCIUDAD_CANDIDATES, params={"q": direccion}, timeout=TIMEOUT_CARTOCIUDAD_S
        )
        respuesta.raise_for_status()
        datos: Any = respuesta.json()
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("Fallo consultando CartoCiudad: %s", error)
        raise ErrorProveedor("No se pudo consultar el servicio de direcciones.") from error
    if not isinstance(datos, list) or not all(isinstance(c, dict) for c in datos):
        logger.warning("Respuesta inesperada de CartoCiudad: %s", type(datos).__name__)
        raise ErrorProveedor("El servicio de direcciones devolvió una respuesta no válida.")
    return datos


def clasificar_candidatos(
    direccion_normalizada: str, candidatos: list[dict[str, Any]]
) -> Coordenadas:
    """Decide el resultado a partir de la lista sin filtrar por municipio.

    Filtrar por municipio en la petición haría indistinguibles "fuera de Madrid" e
    "inexistente", así que la clasificación se hace aquí sobre el resultado completo.
    """
    if not candidatos:
        raise DireccionNoEncontrada(
            "No encontramos ninguna dirección con ese texto.",
            sugerencia="Revise la escritura de la vía y el número.",
        )
    en_madrid = [c for c in candidatos if c.get("muniCode") == CODIGO_INE_MADRID]
    if not en_madrid:
        raise FueraDeMadrid("La dirección no está en el municipio de Madrid.")
    consulta = _separar_via(direccion_normalizada)
    exactos = [c for c in en_madrid if _coincide_con_consulta(c, consulta)]
    if len(exactos) == 1:
        return _a_coordenadas(exactos[0])
    raise DireccionAmbigua(
        "La dirección no identifica un único portal de Madrid.",
        sugerencia="Indique el número de portal o elija una de las direcciones sugeridas.",
        candidatos=tuple(
            CandidatoSugerido(direccion=str(c.get("address", "")), tipo=str(c.get("type", "")))
            for c in en_madrid[:MAX_CANDIDATOS_SUGERIDOS]
        ),
    )


@dataclass(frozen=True)
class Via:
    """Dirección partida en tipo de vía (canónico, vacío si no se indica) y nombre con número."""

    tipo: str
    nombre: str


def _separar_via(direccion_normalizada: str) -> Via:
    sin_sufijo = SUFIJO_MADRID.sub("", direccion_normalizada)
    coincidencia = TIPO_DE_VIA.match(sin_sufijo)
    if coincidencia is None:
        return Via(tipo="", nombre=sin_sufijo)
    tipo = coincidencia.group("tipo")
    return Via(tipo=TIPOS_CANONICOS.get(tipo, tipo), nombre=sin_sufijo[coincidencia.end() :])


def _coincide_con_consulta(candidato: dict[str, Any], consulta: Via) -> bool:
    """Coincide si el nombre y el número son iguales y el tipo, si la consulta lo indica."""
    if candidato.get("type") != TIPO_PORTAL:
        return False
    via_candidato = _separar_via(normalizar_direccion(str(candidato.get("address", ""))))
    if via_candidato.nombre != consulta.nombre:
        return False
    return consulta.tipo in ("", via_candidato.tipo)


def _a_coordenadas(candidato: dict[str, Any]) -> Coordenadas:
    try:
        return Coordenadas(
            lat=float(candidato["lat"]),
            lon=float(candidato["lng"]),
            direccion=str(candidato["address"]),
            id_cartociudad=str(candidato["id"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        logger.warning("Candidato de CartoCiudad sin coordenadas válidas: %s", error)
        raise ErrorProveedor("El servicio de direcciones devolvió un portal incompleto.") from error
