from collections.abc import Sequence
from typing import Protocol


class ConDistancia(Protocol):
    @property
    def distancia_m(self) -> float: ...


def filtrar_por_radio[T: ConDistancia](candidatos: Sequence[T], radio_m: float) -> list[T]:
    """Devuelve los candidatos a `radio_m` metros o menos, del más cercano al más lejano.

    Las distancias llegan ya calculadas por PostGIS (ADR 0002). El límite es inclusivo,
    igual que ST_DWithin.
    """
    if radio_m <= 0:
        raise ValueError(f"El radio debe ser positivo, recibido {radio_m}")
    dentro = [candidato for candidato in candidatos if candidato.distancia_m <= radio_m]
    return sorted(dentro, key=lambda candidato: candidato.distancia_m)
