from typing import Protocol

from app.services.direcciones import Ubicacion, normalizar


class Cliente(Protocol):
    def geocodificar(self, direccion: str) -> Ubicacion: ...


class Cache(Protocol):
    def obtener(self, clave: str) -> Ubicacion | None: ...

    def guardar(self, clave: str, ubicacion: Ubicacion) -> None: ...


class Geocodificador:
    """Resuelve direcciones con caché. Los errores no se guardan: pueden dejar de darse."""

    def __init__(self, cliente: Cliente, cache: Cache) -> None:
        self._cliente = cliente
        self._cache = cache

    def geocodificar(self, direccion: str) -> Ubicacion:
        clave = normalizar(direccion)
        ubicacion = self._cache.obtener(clave)
        if ubicacion is None:
            ubicacion = self._cliente.geocodificar(direccion)
            self._cache.guardar(clave, ubicacion)
        return ubicacion
