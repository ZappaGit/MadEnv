from collections.abc import Mapping
from dataclasses import dataclass, field

URI_CATEGORIAS_CENTROS_EDUCACION = (
    "https://datos.madrid.es/egob/kos/entidadesYorganismos/CentrosEducacion/"
)


@dataclass(frozen=True)
class CapaFuente:
    """Metadatos de una capa de datos abiertos: de dónde sale, con qué licencia y cómo se baja.

    `categorias` mapea la URI de categoría del feed a la categoría interna que se guarda.
    Lo que no esté en el mapa se descarta y se cuenta por motivo.
    """

    fuente: str
    licencia: str
    url_descarga: str
    # Atom: URI de categoría del feed -> categoría interna.
    categorias: Mapping[str, str] = field(default_factory=dict)
    # Formatos sin URI de categoría (GeoJSON, CSV): nombre del normalizador y categoría que produce.
    normalizador: str = "atom"
    categoria_fija: str | None = None


# Catálogo: datos.madrid.es, dataset 300614-0 "Centros educativos en Madrid".
# Licencia leída en la página del dataset el 2026-12-19. Ver docs/CAPAS.md.
CAPA_CENTROS_EDUCATIVOS = CapaFuente(
    fuente="datos.madrid.es - Centros educativos en Madrid (300614-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/300614-0-centros-educativos/resource/"
        "300614-4-centros-educativos-geo/download/300614-4-centros-educativos-geo.geo"
    ),
    categorias={
        f"{URI_CATEGORIAS_CENTROS_EDUCACION}ColegiosPublicos": "colegio",
        f"{URI_CATEGORIAS_CENTROS_EDUCACION}ColegiosPrivadosConcertados": "colegio",
    },
)

URI_CATEGORIAS_CENTROS_ATENCION_MEDICA = (
    "https://datos.madrid.es/egob/kos/entidadesYorganismos/CentrosAtencionMedica/"
)

# Catálogo: datos.madrid.es, dataset 212769-0 "Sedes. Centros de atención médica".
# Solo se incluyen los centros de salud (atención primaria); hospitales, salud mental,
# prevención y drogodependencias se descartan y se cuentan. Ver docs/capas/centros-salud.md.
CAPA_CENTROS_SALUD = CapaFuente(
    fuente="datos.madrid.es - Sedes. Centros de atención médica (212769-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/212769-0-atencion-medica/resource/"
        "212769-4-atencion-medica-geo/download/212769-0-atencion-medica.geo"
    ),
    categorias={
        f"{URI_CATEGORIAS_CENTROS_ATENCION_MEDICA}CentrosSalud": "centro_salud",
    },
)

URI_CATEGORIAS_PARQUES_JARDINES = (
    "https://datos.madrid.es/egob/kos/entidadesYorganismos/ParquesJardines"
)

# Catálogo: datos.madrid.es, dataset 200761-0 "Principales parques y jardines municipales".
# Solo los parques y jardines municipales de este catálogo; las zonas verdes del inventario
# (300153-0) son otro dataset y no se mezclan aquí. Ver docs/capas/zonas-verdes.md.
CAPA_ZONAS_VERDES = CapaFuente(
    fuente="datos.madrid.es - Principales parques y jardines municipales (200761-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/200761-0-parques-jardines/resource/"
        "200761-1-parques-jardines-geo/download/200761-0-parques-jardines.geo"
    ),
    categorias={
        URI_CATEGORIAS_PARQUES_JARDINES: "zona_verde",
        f"{URI_CATEGORIAS_PARQUES_JARDINES}/ParquesHistoricos": "zona_verde",
        f"{URI_CATEGORIAS_PARQUES_JARDINES}/ParquesForestales": "zona_verde",
        f"{URI_CATEGORIAS_PARQUES_JARDINES}/ColeccionesBotanicas": "zona_verde",
    },
)

URI_CATEGORIAS_EQUIPAMIENTOS_CULTURALES = "https://datos.madrid.es/egob/kos/entidadesYorganismos/"

# Catálogo: datos.madrid.es, dataset 201132-0 "Museos de la ciudad de Madrid".
# Decisión de la Fase 4: los POIs de esta capa son museos y monumentos/edificios artísticos.
# Otras categorías del mismo dataset (bibliotecas patrimoniales, fundaciones, planetarios…)
# quedan fuera y se cuentan. Ver docs/capas/pois.md.
CAPA_POIS = CapaFuente(
    fuente="datos.madrid.es - Museos de la ciudad de Madrid (201132-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/201132-0-museos/resource/"
        "201132-0-museos-geo/download/201132-0-museos.geo"
    ),
    categorias={
        f"{URI_CATEGORIAS_EQUIPAMIENTOS_CULTURALES}Museos": "museo",
        f"{URI_CATEGORIAS_EQUIPAMIENTOS_CULTURALES}MonumentosEdificiosArtisticos": "monumento",
    },
)

CATEGORIA_ESTACION_BICIMAD = "estacion_bicimad"
CATEGORIA_APARCABICIS = "aparcabicis"
CATEGORIA_BICIPARK_EMT = "bicipark_emt"
CATEGORIA_PARADA_EMT = "parada_emt"
CATEGORIA_APARCAMIENTO_EMT = "aparcamiento_emt"

# Catálogo: datos.madrid.es, dataset 208327-0 "Estaciones de Bicimad". Licencia CC BY 4.0 en
# los metadatos del dataset (CKAN, 2026-12-21). El GeoJSON se descarga desde datos.emtmadrid.es.
CAPA_ESTACIONES_BICIMAD = CapaFuente(
    fuente="datos.madrid.es - Estaciones de Bicimad (208327-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.emtmadrid.es/dataset/5fcc0945-2cbd-46c3-801a-6a83f4167c11/resource/"
        "20fb191f-7568-4fb7-a1b6-c2c9afabf654/download/bicimadstations.geojson"
    ),
    normalizador="bicimad",
    categoria_fija=CATEGORIA_ESTACION_BICIMAD,
)

LICENCIA_EMT = (
    "Condiciones generales de EMT Madrid (reutilización permitida; "
    "atribución obligatoria: Powered by EMT de Madrid)"
)

# Catálogo: datos.madrid.es, dataset 205099-0 "Bici. Aparcabicis" (CKAN, 2026-12-21).
CAPA_APARCABICIS = CapaFuente(
    fuente="datos.madrid.es - Bici. Aparcabicis (205099-0)",
    licencia="CC BY 4.0",
    url_descarga=(
        "https://datos.madrid.es/dataset/205099-0-aparca-bicis/resource/"
        "205099-22-aparca-bicis-csv/download/205099-22-aparca-bicis-csv.csv"
    ),
    normalizador="aparcabicis",
    categoria_fija=CATEGORIA_APARCABICIS,
)

# Catálogo de EMT Madrid (datos.emtmadrid.es): biciparks con cierre (dataset 526874-0).
CAPA_BICIPARKS_EMT = CapaFuente(
    fuente="EMT Madrid - Aparcabicicletas EMT (526874-0)",
    licencia=LICENCIA_EMT,
    url_descarga=(
        "https://datos.emtmadrid.es/dataset/ebae8103-7045-4388-9304-804a67c7d049/resource/"
        "dc6be157-14f4-4dcb-8206-0766187aae40/download/biciparkstations.csv"
    ),
    normalizador="biciparks_emt",
    categoria_fija=CATEGORIA_BICIPARK_EMT,
)

# Catálogo de EMT Madrid: paradas de autobús (dataset 900023-0). Ver LICENCIA_EMT.
CAPA_PARADAS_EMT = CapaFuente(
    fuente="EMT Madrid - Paradas de EMT (900023-0)",
    licencia=LICENCIA_EMT,
    url_descarga=(
        "https://datos.emtmadrid.es/dataset/7b4a2c0a-eece-4a5a-9094-bf9444824d86/resource/"
        "4f0736a9-865c-428f-8719-128c805baa2e/download/stopsemt.csv"
    ),
    normalizador="paradas_emt",
    categoria_fija=CATEGORIA_PARADA_EMT,
)

# Catálogo de EMT Madrid: aparcamientos de EMT, incluidos los disuasorios (dataset 900033-0).
CAPA_APARCAMIENTOS_EMT = CapaFuente(
    fuente="EMT Madrid - Aparcamientos EMT (900033-0)",
    licencia=LICENCIA_EMT,
    url_descarga=(
        "https://datos.emtmadrid.es/dataset/0f3310f5-c4b5-4727-8183-6de7b8e44c91/resource/"
        "7e17d10a-4ed6-4ce9-ae45-04e5918f06f4/download/parkings.geojson"
    ),
    normalizador="aparcamientos_emt",
    categoria_fija=CATEGORIA_APARCAMIENTO_EMT,
)

# Clave estable de cada capa: es lo que usan el worker y el parámetro `categorias` de la API.
CAPAS: dict[str, CapaFuente] = {
    "centros_educativos": CAPA_CENTROS_EDUCATIVOS,
    "centros_salud": CAPA_CENTROS_SALUD,
    "zonas_verdes": CAPA_ZONAS_VERDES,
    "pois": CAPA_POIS,
    "estaciones_bicimad": CAPA_ESTACIONES_BICIMAD,
    "aparcabicis": CAPA_APARCABICIS,
    "biciparks_emt": CAPA_BICIPARKS_EMT,
    "paradas_emt": CAPA_PARADAS_EMT,
    "aparcamientos_emt": CAPA_APARCAMIENTOS_EMT,
}


def categorias_de_capa(capa: CapaFuente) -> frozenset[str]:
    """Categorías internas que produce una capa: las de su mapa y la fija, si la tiene."""
    categorias = set(capa.categorias.values())
    if capa.categoria_fija:
        categorias.add(capa.categoria_fija)
    return frozenset(categorias)


def categorias_del_catalogo() -> frozenset[str]:
    """Categorías internas que puede devolver la API: las de todas las capas registradas."""
    return frozenset().union(*(categorias_de_capa(capa) for capa in CAPAS.values()))
