"""Catálogo de capas: qué se importa, de dónde y con qué licencia. Fichas en docs/CAPAS.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Capa:
    id: str
    categoria: str
    fuente: str
    licencia: str
    url: str


@dataclass(frozen=True)
class Registro:
    """Elemento de una capa ya normalizado, con coordenadas WGS84."""

    id_externo: str
    nombre: str
    lat: float
    lon: float
    tipo: str | None = None


CAPAS = {
    capa.id: capa
    for capa in [
        Capa(
            id="centros-educativos",
            categoria="educacion",
            fuente="Ayuntamiento de Madrid, Centros educativos en Madrid (datos.madrid.es)",
            licencia="CC BY 4.0",
            url=(
                "https://datos.madrid.es/dataset/300614-0-centros-educativos/resource/"
                "300614-5-centros-educativos-json/download/300614-0-centros-educativos.json"
            ),
        ),
    ]
}
