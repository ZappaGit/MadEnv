import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

import httpx
from arq.connections import RedisSettings
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.services.capas import CAPAS, CapaFuente
from app.services.importacion import ResumenImportacion, importar_contenido

logger = logging.getLogger(__name__)

TIMEOUT_DESCARGA_S = 60.0
NOMBRE_TRABAJO_IMPORTAR = "importar_capa_por_clave"


async def importar_capa_por_clave(ctx: dict[str, Any], clave: str) -> dict[str, Any]:
    """Trabajo de arq: descarga una capa del catálogo y la importa de forma idempotente."""
    if clave not in CAPAS:
        raise ValueError(f"Capa desconocida: {clave}")
    return await importar_capa(CAPAS[clave])


async def importar_capa(capa: CapaFuente) -> dict[str, Any]:
    descargado_en = datetime.now(UTC)
    contenido = await _descargar(capa)
    resumen = await asyncio.to_thread(_persistir, contenido, capa, descargado_en)
    logger.info(
        "Importada %s: %d equipamientos, descartados %s",
        capa.fuente,
        resumen.procesados,
        resumen.descartados,
    )
    return _a_dict(resumen, descargado_en)


async def _descargar(capa: CapaFuente) -> bytes:
    async with httpx.AsyncClient(timeout=TIMEOUT_DESCARGA_S) as cliente:
        respuesta = await cliente.get(capa.url_descarga)
        respuesta.raise_for_status()
        return respuesta.content


def _persistir(contenido: bytes, capa: CapaFuente, descargado_en: datetime) -> ResumenImportacion:
    with Session(get_engine()) as sesion:
        resumen = importar_contenido(sesion, contenido, capa, descargado_en)
        sesion.commit()
    return resumen


def _a_dict(resumen: ResumenImportacion, descargado_en: datetime) -> dict[str, Any]:
    return {
        "procesados": resumen.procesados,
        "descartados": resumen.descartados,
        "descargado_en": descargado_en.isoformat(),
    }


class WorkerSettings:
    functions = [importar_capa_por_clave]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
