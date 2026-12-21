from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import get_settings
from app.models.base import Base
from app.models.clave_api import ClaveApi  # noqa: F401 - registra la tabla en metadata
from app.models.geocode_cache import GeocodeCache  # noqa: F401 - registra la tabla en metadata

configuracion = context.config

if configuracion.config_file_name is not None:
    # Sin disable_existing_loggers=False, migrar silencia los loggers de la app que ya existen.
    fileConfig(configuracion.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def ignorar_tablas_ajenas(
    objeto: object, nombre: str | None, tipo: str, reflejado: bool, destino: object | None
) -> bool:
    # PostGIS crea spatial_ref_sys, tiger.* y topology.*: no son nuestras y no deben generar DROP.
    return not (tipo == "table" and reflejado and destino is None)


def run_migrations_offline() -> None:
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        include_object=ignorar_tablas_ajenas,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = create_engine(get_settings().database_url, poolclass=pool.NullPool)

    with motor.connect() as conexion:
        context.configure(
            connection=conexion,
            target_metadata=target_metadata,
            include_object=ignorar_tablas_ajenas,
        )

        with context.begin_transaction():
            context.run_migrations()

    motor.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
