from typing import Any

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import Settings
from app.models import Base


def incluir_objeto(objeto: Any, nombre: str | None, tipo: str, *_: Any) -> bool:
    """Ignora la tabla interna de PostGIS al comparar el modelo con la base de datos."""
    return not (tipo == "table" and nombre == "spatial_ref_sys")


# Los tests pasan su propia URL en attributes; en el resto de casos manda DATABASE_URL.
url = context.config.attributes.get("url") or Settings().database_url
opciones: dict[str, Any] = {
    "target_metadata": Base.metadata,
    "include_object": incluir_objeto,
}

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, **opciones)
    with context.begin_transaction():
        context.run_migrations()
else:
    # Solo el esquema public: la imagen de PostGIS añade tiger al search_path y, sin esto,
    # autogenerate propondría borrar sus tablas.
    engine = create_engine(
        url,
        poolclass=pool.NullPool,
        connect_args={"options": "-c search_path=public"},
    )
    with engine.connect() as conexion:
        context.configure(connection=conexion, **opciones)
        with context.begin_transaction():
            context.run_migrations()
