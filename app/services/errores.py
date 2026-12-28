from collections.abc import Sequence


class ErrorGeocodificacion(Exception):
    """Error con un código estable y una sugerencia para quien hace la consulta."""

    codigo: str
    mensaje: str
    sugerencia: str

    def __init__(self, candidatos: Sequence[str] = ()) -> None:
        super().__init__(self.mensaje)
        self.candidatos = list(candidatos)


class DireccionIncompleta(ErrorGeocodificacion):
    codigo = "direccion_incompleta"
    mensaje = "Falta el nombre de la calle o el número."
    sugerencia = "Escribe la calle y el número, por ejemplo: Calle de Alcalá 50."


class DireccionAmbigua(ErrorGeocodificacion):
    codigo = "direccion_ambigua"
    mensaje = "Hay varias direcciones posibles."
    sugerencia = "Repite la consulta con uno de los candidatos."


class DireccionNoEncontrada(ErrorGeocodificacion):
    codigo = "direccion_no_encontrada"
    mensaje = "No se ha encontrado esa dirección en Madrid."
    sugerencia = (
        "Revisa la calle, el número y el código postal, "
        "deja solo esos datos o usa uno de los candidatos, si los hay."
    )


class FueraDeMadrid(ErrorGeocodificacion):
    codigo = "fuera_de_madrid"
    mensaje = "La dirección no es de Madrid capital."
    sugerencia = "El servicio solo cubre el municipio de Madrid."


class GeocodificadorNoDisponible(ErrorGeocodificacion):
    codigo = "geocodificador_no_disponible"
    mensaje = "El servicio de geocodificación no responde correctamente."
    sugerencia = "Vuelve a intentarlo dentro de unos minutos."
