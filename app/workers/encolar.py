import asyncio
import sys

from arq import create_pool
from arq.connections import RedisSettings

from app.config import get_settings
from app.services.capas import CAPAS
from app.workers.importar import NOMBRE_TRABAJO_IMPORTAR


async def encolar_importacion(clave: str) -> str:
    pool = await create_pool(RedisSettings.from_dsn(get_settings().redis_url))
    try:
        trabajo = await pool.enqueue_job(NOMBRE_TRABAJO_IMPORTAR, clave)
    finally:
        await pool.aclose()
    if trabajo is None:
        raise RuntimeError(f"Redis no aceptó el trabajo de importación de {clave}")
    return trabajo.job_id


async def encolar_todas() -> dict[str, str]:
    return {clave: await encolar_importacion(clave) for clave in CAPAS}


if __name__ == "__main__":
    # Sin argumentos encola todas las capas; con claves, solo esas (ver app/services/capas.py).
    claves = sys.argv[1:]
    if claves:
        for clave in claves:
            print(clave, asyncio.run(encolar_importacion(clave)))
    else:
        for clave, job_id in asyncio.run(encolar_todas()).items():
            print(clave, job_id)
