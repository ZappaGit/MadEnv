from collections.abc import Iterable, Set
from dataclasses import dataclass

from app.capas import Capa
from app.models import Equipamiento
from app.services.proximity import Cercano, dentro_del_radio

RADIOS_M = (500, 1000)


@dataclass(frozen=True)
class EntornoCategoria:
    categoria: str
    disponible: bool
    totales: dict[int, int]
    elementos: list[Cercano[Equipamiento]]


def agrupar(
    cercanos: Iterable[Cercano[Equipamiento]], capas: Iterable[Capa], con_datos: Set[str]
) -> list[EntornoCategoria]:
    """Agrupa por categoría. `disponible` es falso si ninguna de sus capas se ha importado."""
    por_categoria: dict[str, list[Cercano[Equipamiento]]] = {}
    disponibles = set()
    for capa in capas:
        por_categoria.setdefault(capa.categoria, [])
        if capa.id in con_datos:
            disponibles.add(capa.categoria)
    for cercano in cercanos:
        por_categoria.setdefault(cercano.elemento.categoria, []).append(cercano)
    return [
        EntornoCategoria(
            categoria=categoria,
            disponible=categoria in disponibles,
            totales={radio: len(dentro_del_radio(elementos, radio)) for radio in RADIOS_M},
            elementos=elementos,
        )
        for categoria, elementos in por_categoria.items()
    ]
