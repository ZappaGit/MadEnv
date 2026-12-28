import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Ubicacion:
    direccion: str
    lat: float
    lon: float


def normalizar(direccion: str) -> str:
    """Clave de búsqueda: mayúsculas, sin tildes y con espacios y comas uniformes.

    Conserva la Ñ, que distingue nombres de calle (Peña y Pena).
    """
    letras = []
    for letra in unicodedata.normalize("NFC", direccion.upper()):
        if letra != "Ñ":
            letra = "".join(
                c for c in unicodedata.normalize("NFD", letra) if not unicodedata.combining(c)
            )
        letras.append(letra)
    partes = (" ".join(parte.split()) for parte in "".join(letras).split(","))
    return ", ".join(parte for parte in partes if parte)


ABREVIATURAS = {
    "C": "CALLE",
    "CL": "CALLE",
    "AV": "AVENIDA",
    "AVD": "AVENIDA",
    "AVDA": "AVENIDA",
    "PZA": "PLAZA",
    "PL": "PLAZA",
    "PZ": "PLAZA",
    "Pº": "PASEO",
    "PSO": "PASEO",
    "CTRA": "CARRETERA",
    "GTA": "GLORIETA",
    "RDA": "RONDA",
    "TRVA": "TRAVESIA",
    "CNO": "CAMINO",
}
CONECTORES = {"DE", "DEL", "LA", "LAS", "LOS", "EL"}
MARCAS_DE_NUMERO = {"N", "Nº", "NUM", "NUMERO"}
# Palabras que indican una vivienda dentro del portal, no un lugar.
INTERIOR = {
    "ATICO", "BAJO", "BIS", "BLOQUE", "CENTRO", "DCHA", "DERECHA", "DUPLICADO", "ESC",
    "ESCALERA", "EXTERIOR", "INTERIOR", "IZDA", "IZQ", "IZQUIERDA", "LOCAL", "PISO",
    "PLANTA", "PORTAL", "PUERTA",
}  # fmt: skip

_CODIGO_POSTAL = re.compile(r"(?:0[1-9]|[1-4]\d|5[0-2])\d{3}")
_NUMERO = re.compile(r"(\d+)([A-Z]?)")


@dataclass(frozen=True)
class DireccionAnalizada:
    via: tuple[str, ...]
    numero: int
    resto: tuple[str, ...]
    codigo_postal: str | None

    @property
    def lugar(self) -> str:
        """Texto tras el número que parece un lugar: ni piso, ni puerta, ni «Madrid»."""
        palabras = list(self.resto)
        while palabras and palabras[-1] in {"MADRID", "ESPAÑA"}:
            palabras.pop()
        nombres = [p for p in palabras if p.isalpha() and len(p) > 2 and p not in INTERIOR]
        return " ".join(palabras) if set(nombres) - CONECTORES else ""


def palabras(texto: str) -> list[str]:
    return re.findall(r"\w+", texto)


def nombre_comparable(partes: Iterable[str]) -> tuple[str, ...]:
    """Nombre sin conectores: el callejero omite «de la» en «Paseo de la Castellana»."""
    return tuple(p for p in partes if p not in CONECTORES)


def analizar(direccion: str) -> DireccionAnalizada | None:
    """Separa calle, número y resto. Devuelve None si falta la calle o el número."""
    segmentos = [palabras(s) for s in normalizar(direccion).split(",")]
    codigo_postal = None
    for segmento in segmentos:
        for palabra in list(segmento):
            if _CODIGO_POSTAL.fullmatch(palabra):
                codigo_postal = palabra
                segmento.remove(palabra)

    via: list[str] = []
    for i, segmento in enumerate(segmentos):
        # El último número del segmento; «2 de Mayo» forma parte del nombre.
        for j in range(len(segmento) - 1, -1, -1):
            encontrado = _NUMERO.fullmatch(segmento[j])
            if encontrado is None or segmento[j + 1 : j + 2] == ["DE"]:
                continue
            via += segmento[:j]
            if via and via[-1] in MARCAS_DE_NUMERO:
                via.pop()
            if not via:
                return None
            via[0] = ABREVIATURAS.get(via[0], via[0])
            letra = [encontrado[2]] if encontrado[2] else []
            resto = letra + segmento[j + 1 :] + [p for s in segmentos[i + 1 :] for p in s]
            return DireccionAnalizada(tuple(via), int(encontrado[1]), tuple(resto), codigo_postal)
        via += segmento
    return None
