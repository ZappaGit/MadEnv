from alembic import command
from sqlalchemy import inspect, text


def test_la_migracion_crea_la_tabla_con_geography_e_indice_gist(engine):
    with engine.connect() as conexion:
        tipo = conexion.scalar(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid = 'equipamientos'::regclass AND attname = 'geom'"
            )
        )
        indices = conexion.scalars(
            text("SELECT indexdef FROM pg_indexes WHERE tablename = 'equipamientos'")
        ).all()

    assert tipo == "geography(Point,4326)"
    assert sum("USING gist (geom)" in indice for indice in indices) == 1


def test_la_migracion_es_reversible(engine, alembic_config):
    command.downgrade(alembic_config, "base")
    assert not inspect(engine).has_table("equipamientos")

    command.upgrade(alembic_config, "head")
    assert inspect(engine).has_table("equipamientos")


def test_el_modelo_y_las_migraciones_coinciden(engine, alembic_config):
    command.check(alembic_config)


def test_alembic_ignora_tablas_de_otros_esquemas_visibles_por_search_path(engine, alembic_config):
    """La imagen de PostGIS expone así las tablas de tiger; no debe proponer borrarlas."""
    bd = engine.url.database
    with engine.begin() as conexion:
        conexion.execute(text("CREATE SCHEMA ajeno CREATE TABLE tabla_ajena (id int)"))
        conexion.execute(text(f'ALTER DATABASE "{bd}" SET search_path = public, ajeno'))
    try:
        command.check(alembic_config)
    finally:
        with engine.begin() as conexion:
            conexion.execute(text(f'ALTER DATABASE "{bd}" RESET search_path'))
            conexion.execute(text("DROP SCHEMA ajeno CASCADE"))
