from dataclasses import dataclass


@dataclass(frozen=True)
class CapaFuente:
    """Metadatos de una capa de datos abiertos: de dónde sale, con qué licencia y cómo se baja."""

    fuente: str
    licencia: str
    url_descarga: str


# Catálogo: datos.madrid.es, dataset 300614-0 "Centros educativos en Madrid".
# Licencia leída en la página del dataset el 2026-12-19. Ver docs/CAPAS.md.
CAPA_CENTROS_EDUCATIVOS = CapaFuente(
    fuente="datos.madrid.es - Centros educativos en Madrid (300614-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/300614-0-centros-educativos/resource/"
        "300614-4-centros-educativos-geo/download/300614-4-centros-educativos-geo.geo"
    ),
)
