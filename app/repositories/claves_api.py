from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.clave_api import ClaveApi


def buscar_activa_por_hash(sesion: Session, hash_clave: str) -> ClaveApi | None:
    consulta = select(ClaveApi).where(ClaveApi.hash == hash_clave, ClaveApi.activa.is_(True))
    return sesion.scalars(consulta).one_or_none()


def insertar(sesion: Session, cliente: str, hash_clave: str) -> None:
    sesion.add(ClaveApi(cliente=cliente, hash=hash_clave))
    sesion.flush()
