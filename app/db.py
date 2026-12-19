from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url)


def get_session() -> Iterator[Session]:
    # Confirma al terminar la petición; si hay error, la transacción se revierte al cerrar.
    with Session(get_engine()) as sesion:
        yield sesion
        sesion.commit()
