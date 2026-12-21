import hashlib
import secrets
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.repositories.claves_api import buscar_activa_por_hash, insertar

BYTES_DE_ENTROPIA = 32


@dataclass(frozen=True)
class ClienteAutorizado:
    cliente: str
    hash: str


def generar_clave() -> str:
    return secrets.token_urlsafe(BYTES_DE_ENTROPIA)


def hash_clave(clave: str) -> str:
    # SHA-256 basta: la clave tiene entropía alta, así que no hace falta un hash lento.
    return hashlib.sha256(clave.encode()).hexdigest()


def crear_clave(sesion: Session, cliente: str) -> str:
    """Crea una clave para el cliente. Se devuelve una sola vez; en la base solo queda el hash."""
    clave = generar_clave()
    insertar(sesion, cliente, hash_clave(clave))
    return clave


def validar_clave(sesion: Session, clave: str) -> ClienteAutorizado | None:
    registro = buscar_activa_por_hash(sesion, hash_clave(clave))
    if registro is None:
        return None
    return ClienteAutorizado(cliente=registro.cliente, hash=registro.hash)
