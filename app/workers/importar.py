"""Importación de capas. Como worker: `arq app.workers.importar.WorkerSettings`.

A mano, todas las capas o las indicadas: `python -m app.workers.importar [capa ...]`.
"""

import asyncio
import logging
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, ClassVar

import httpx
from arq import cron
from arq.connections import RedisSettings
from sqlalchemy.orm import Session, sessionmaker

from app.capas import CAPAS, Capa
from app.config import Settings
from app.dependencias import fabrica_de_sesiones
from app.repositories.equipamientos import ResumenImportacion, sincronizar_capa
from app.services.normalizer import Normalizado, normalizar_centros_educativos

log = logging.getLogger(__name__)

ESPERA_DESCARGA_S = 60.0
NORMALIZADORES: dict[str, Callable[[bytes], Normalizado]] = {
    "centros-educativos": normalizar_centros_educativos,
}


def importar_capa(
    capa: Capa, sesiones: sessionmaker[Session], http: httpx.Client
) -> ResumenImportacion:
    """Descarga, normaliza y guarda una capa. Si algo falla, los datos anteriores se conservan."""
    respuesta = http.get(capa.url)
    respuesta.raise_for_status()
    descargado_en = datetime.now(UTC)
    normalizado = NORMALIZADORES[capa.id](respuesta.content)
    with sesiones.begin() as sesion:
        resumen = sincronizar_capa(sesion, capa, normalizado.registros, descargado_en)
    log.info(
        "Capa %s: %d guardados, %d retirados, descartados: %s",
        capa.id,
        resumen.recibidos,
        resumen.retirados,
        dict(normalizado.descartados),
    )
    return resumen


def importar(capas: list[str]) -> bool:
    """Importa cada capa por separado: el fallo de una no impide las demás."""
    correcto = True
    with httpx.Client(timeout=ESPERA_DESCARGA_S, follow_redirects=True) as http:
        for capa in capas:
            try:
                importar_capa(CAPAS[capa], fabrica_de_sesiones(), http)
            except Exception:
                log.exception("Ha fallado la importación de la capa %s", capa)
                correcto = False
    return correcto


async def importar_todo(ctx: dict[Any, Any], *args: Any, **kwargs: Any) -> bool:
    return await asyncio.to_thread(importar, list(CAPAS))


class WorkerSettings:
    functions: ClassVar = [importar_todo]
    # A diario, tras la actualización nocturna de la fuente, y al arrancar el worker.
    cron_jobs: ClassVar = [cron(importar_todo, hour=4, minute=17, run_at_startup=True)]
    redis_settings = RedisSettings.from_dsn(Settings().redis_url)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pedidas = sys.argv[1:] or list(CAPAS)
    if desconocidas := set(pedidas) - set(CAPAS):
        sys.exit(f"Capas desconocidas: {', '.join(sorted(desconocidas))}")
    sys.exit(0 if importar(pedidas) else 1)
