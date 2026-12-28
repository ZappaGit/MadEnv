import math
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Cercano[T]:
    """Un elemento y su distancia en línea recta, en metros, al punto consultado."""

    elemento: T
    distancia_m: float


def validar_radio(radio_m: float) -> None:
    if not math.isfinite(radio_m) or radio_m <= 0:
        raise ValueError(f"El radio debe ser un número positivo de metros: {radio_m}")


def dentro_del_radio[T](cercanos: Iterable[Cercano[T]], radio_m: float) -> list[Cercano[T]]:
    """Filtra por radio (límite incluido) y ordena de más cerca a más lejos."""
    validar_radio(radio_m)
    return sorted(
        (c for c in cercanos if c.distancia_m <= radio_m),
        key=lambda c: c.distancia_m,
    )
