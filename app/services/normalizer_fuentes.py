"""Normalizadores de fuentes que no son Atom: GeoJSON y CSV de datos.madrid.es y EMT."""

import csv
import io
import json
import math
from collections.abc import Mapping
from datetime import date
from typing import Any

from pyproj import Transformer

from app.services.capas import (
    CATEGORIA_APARCABICIS,
    CATEGORIA_APARCAMIENTO_EMT,
    CATEGORIA_BICIPARK_EMT,
    CATEGORIA_ESTACION_BICIMAD,
    CATEGORIA_PARADA_EMT,
)
from app.services.normalizer import (
    MOTIVO_COORDENADAS_NO_VALIDAS,
    EquipamientoNormalizado,
    ResultadoNormalizacion,
    acumular,
    construir_equipamiento,
)

MOTIVO_INACTIVA = "inactiva"
MOTIVO_VIRTUAL = "virtual"
MOTIVO_SIN_GEOMETRIA = "sin_geometria"
MOTIVO_FUERA_DE_VIGENCIA = "fuera_de_vigencia"

# EMT publica las paradas en UTM 30 con datum ED50 (EPSG:23030). Con ETRS89 quedarían a ~200 m de
# la ruta oficial; la comprobación está en tests/unit/test_capa_paradas_emt.py.
ED50_UTM30_A_WGS84 = Transformer.from_crs("EPSG:23030", "EPSG:4326", always_xy=True)


def normalizar_bicimad(contenido: bytes) -> ResultadoNormalizacion:
    """Estaciones de BiciMAD (GeoJSON). Las inactivas y las virtuales se cuentan, no se pierden."""
    return acumular(_bicimad_rasgo(rasgo) for rasgo in _rasgos_geojson(contenido))


def normalizar_aparcabicis(contenido: bytes) -> ResultadoNormalizacion:
    """Aparcabicis municipales: CSV ISO-8859-1 con separador `;` y coordenadas WGS84."""
    filas = _filas_csv(contenido, encoding="iso-8859-1", delimitador=";")
    return acumular(
        construir_equipamiento(
            CATEGORIA_APARCABICIS,
            fila["IDENTIFICADOR_MINT"].strip(),
            fila["DIRECCION_COMPLETA"].strip(),
            _flotante(fila["LATITUD"]),
            _flotante(fila["LONGITUD"]),
        )
        for fila in filas
    )


def normalizar_biciparks_emt(contenido: bytes) -> ResultadoNormalizacion:
    """Biciparks de EMT (CSV UTF-8 con BOM, separador `;`). Los deshabilitados se cuentan."""
    filas = _filas_csv(contenido, encoding="utf-8-sig", delimitador=";")
    return acumular(_bicipark_fila(fila) for fila in filas)


def _bicimad_rasgo(rasgo: Mapping[str, Any]) -> EquipamientoNormalizado | str:
    propiedades = rasgo.get("properties", {})
    if propiedades.get("Activate") == 0:
        return MOTIVO_INACTIVA
    if propiedades.get("IT_VIRTUAL") == 1:
        return MOTIVO_VIRTUAL
    punto = _punto_geojson(rasgo)
    if punto is None:
        return MOTIVO_SIN_GEOMETRIA
    lon, lat = punto
    return construir_equipamiento(
        CATEGORIA_ESTACION_BICIMAD,
        str(propiedades.get("Number", "")).strip(),
        str(propiedades.get("Name", "")).strip(),
        lat,
        lon,
    )


def normalizar_aparcamientos_emt(contenido: bytes) -> ResultadoNormalizacion:
    """Aparcamientos de EMT (GeoJSON de puntos, con atribución EMT)."""
    return acumular(_aparcamiento_emt_rasgo(rasgo) for rasgo in _rasgos_geojson(contenido))


def _aparcamiento_emt_rasgo(rasgo: Mapping[str, Any]) -> EquipamientoNormalizado | str:
    propiedades = rasgo.get("properties", {})
    punto = _punto_geojson(rasgo)
    if punto is None:
        return MOTIVO_SIN_GEOMETRIA
    lon, lat = punto
    return construir_equipamiento(
        CATEGORIA_APARCAMIENTO_EMT,
        str(propiedades.get("id", "")).strip(),
        str(propiedades.get("name", "")).strip(),
        lat,
        lon,
    )


def _punto_geojson(rasgo: Mapping[str, Any]) -> tuple[float, float] | None:
    """Devuelve (lon, lat) del punto. GeoJSON guarda [lon, lat]: el orden se invierte aquí, solo."""
    coordenadas = (rasgo.get("geometry") or {}).get("coordinates")
    if not coordenadas or len(coordenadas) < 2:
        return None
    return float(coordenadas[0]), float(coordenadas[1])


def _bicipark_fila(fila: Mapping[str, str]) -> EquipamientoNormalizado | str:
    if fila.get("enabled", "1").strip() == "0":
        return MOTIVO_INACTIVA
    return construir_equipamiento(
        CATEGORIA_BICIPARK_EMT,
        fila["id"].strip(),
        fila["name"].strip(),
        _flotante(fila["lat"]),
        _flotante(fila["long"]),
    )


def _rasgos_geojson(contenido: bytes) -> list[Mapping[str, Any]]:
    try:
        datos = json.loads(contenido.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("El contenido no es un GeoJSON válido.") from error
    if not isinstance(datos, dict) or not isinstance(datos.get("features"), list):
        raise ValueError("El contenido no es una colección GeoJSON.")
    features: list[Mapping[str, Any]] = datos["features"]
    return features


def _filas_csv(contenido: bytes, encoding: str, delimitador: str) -> list[dict[str, str]]:
    try:
        # Algunos CSV de EMT empiezan con una línea en blanco; sin quitarla, la cabecera se pierde.
        texto = contenido.decode(encoding).lstrip("\r\n")
    except UnicodeDecodeError as error:
        raise ValueError(f"El contenido no está en {encoding}.") from error
    return list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=delimitador))


def _flotante(texto: str) -> float:
    # Un valor vacío o no numérico se convierte en NaN, que construir_equipamiento descarta.
    try:
        return float(texto.strip())
    except ValueError:
        return float("nan")


def normalizar_paradas_emt(contenido: bytes, fecha: date) -> ResultadoNormalizacion:
    """Paradas de EMT (CSV, una fila por línea, sentido y tramo).

    Solo cuentan los trayectos vigentes en `fecha`; cada parada se importa una vez aunque
    aparezca en varias líneas. Los trayectos caducados se cuentan como `fuera_de_vigencia`.
    """
    filas = _filas_csv(contenido, encoding="utf-8", delimitador=",")
    vigentes = [fila for fila in filas if _vigente(fila, fecha)]
    primera_por_parada: dict[str, dict[str, str]] = {}
    for fila in vigentes:
        primera_por_parada.setdefault(fila["parada"].strip(), fila)
    resultado = acumular(_parada_emt(fila) for fila in primera_por_parada.values())
    fuera = len(filas) - len(vigentes)
    if fuera:
        descartados = {**resultado.descartados, MOTIVO_FUERA_DE_VIGENCIA: fuera}
        return ResultadoNormalizacion(resultado.equipamientos, descartados)
    return resultado


def _vigente(fila: Mapping[str, str], fecha: date) -> bool:
    inicio = date.fromisoformat(fila["dateIni"][:10])
    fin = date.fromisoformat(fila["dateEnd"][:10])
    return inicio <= fecha <= fin


def _parada_emt(fila: Mapping[str, str]) -> EquipamientoNormalizado | str:
    try:
        x, y = float(fila["posX"]), float(fila["posY"])
    except ValueError:
        return MOTIVO_COORDENADAS_NO_VALIDAS
    if not (math.isfinite(x) and math.isfinite(y)):
        return MOTIVO_COORDENADAS_NO_VALIDAS
    lon, lat = ED50_UTM30_A_WGS84.transform(x, y)
    return construir_equipamiento(
        CATEGORIA_PARADA_EMT,
        fila["parada"].strip(),
        fila["descparada"].strip(),
        lat,
        lon,
    )
