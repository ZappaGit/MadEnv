import re
import unicodedata

# La Ñ es una letra distinta de la N (PEÑA != PENA): se conserva al quitar tildes.
LETRAS_QUE_NO_SE_NORMALIZAN = "ñÑ"
ESPACIOS = re.compile(r"\s+")


def normalizar_direccion(direccion: str) -> str:
    """Forma canónica para comparar y cachear: mayúsculas, sin tildes, espacios colapsados."""
    sin_tildes = "".join(_quitar_tilde(caracter) for caracter in direccion)
    sin_comas = sin_tildes.replace(",", " ").upper()
    return ESPACIOS.sub(" ", sin_comas).strip()


def _quitar_tilde(caracter: str) -> str:
    if caracter in LETRAS_QUE_NO_SE_NORMALIZAN:
        return caracter
    descompuesto = unicodedata.normalize("NFD", caracter)
    return "".join(parte for parte in descompuesto if not unicodedata.combining(parte))
