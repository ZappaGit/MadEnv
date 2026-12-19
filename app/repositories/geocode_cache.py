from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.geocode_cache import GeocodeCache
from app.services.geocoder import Coordenadas


class CachePostgres:
    """Caché persistente sobre la tabla geocode_cache. La clave ya viene normalizada."""

    def __init__(self, sesion: Session) -> None:
        self._sesion = sesion

    def obtener(self, clave: str) -> Coordenadas | None:
        fila = self._sesion.get(GeocodeCache, clave)
        if fila is None:
            return None
        return Coordenadas(
            lat=fila.lat,
            lon=fila.lon,
            direccion=fila.direccion,
            id_cartociudad=fila.id_cartociudad,
        )

    def guardar(self, clave: str, coordenadas: Coordenadas) -> None:
        sentencia = (
            insert(GeocodeCache)
            .values(
                clave=clave,
                lat=coordenadas.lat,
                lon=coordenadas.lon,
                direccion=coordenadas.direccion,
                id_cartociudad=coordenadas.id_cartociudad,
            )
            .on_conflict_do_nothing(index_elements=["clave"])
        )
        self._sesion.execute(sentencia)
