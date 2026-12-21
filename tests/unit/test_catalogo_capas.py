import asyncio

import pytest

from app.services.capas import CAPAS, categorias_del_catalogo
from app.workers.importar import importar_capa_por_clave


def test_catalogo_registra_las_capas_de_la_fase_4():
    # Act / Assert
    assert set(CAPAS) == {
        "centros_educativos",
        "centros_salud",
        "zonas_verdes",
        "pois",
        "estaciones_bicimad",
        "aparcabicis",
        "biciparks_emt",
        "paradas_emt",
        "aparcamientos_emt",
    }


def test_categorias_del_catalogo_reune_las_categorias_de_todas_las_capas():
    # Act / Assert
    assert categorias_del_catalogo() == {
        "colegio",
        "centro_salud",
        "zona_verde",
        "museo",
        "monumento",
        "estacion_bicimad",
        "aparcabicis",
        "bicipark_emt",
        "parada_emt",
        "aparcamiento_emt",
    }


def test_cada_capa_declara_una_fuente_y_una_licencia_no_vacias():
    # Act / Assert
    for clave, capa in CAPAS.items():
        assert capa.fuente, clave
        assert capa.licencia, clave
        assert capa.categorias or capa.categoria_fija, clave


def test_importar_capa_por_clave_rechaza_una_capa_que_no_esta_en_el_catalogo():
    # Act / Assert
    with pytest.raises(ValueError, match="gimnasios"):
        asyncio.run(importar_capa_por_clave({}, "gimnasios"))
