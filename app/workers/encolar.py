import asyncio

from arq import create_pool
from arq.connections import RedisSettings

from app.config import get_settings
from app.workers.importar import NOMBRE_TRABAJO_CENTROS


async def encolar_importacion_centros() -> str:
    pool = await create_pool(RedisSettings.from_dsn(get_settings().redis_url))
    try:
        trabajo = await pool.enqueue_job(NOMBRE_TRABAJO_CENTROS)
    finally:
        await pool.aclose()
    if trabajo is None:
        raise RuntimeError("Redis no aceptó el trabajo de importación")
    return trabajo.job_id


if __name__ == "__main__":
    print(asyncio.run(encolar_importacion_centros()))
