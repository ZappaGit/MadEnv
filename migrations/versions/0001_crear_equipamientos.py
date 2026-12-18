"""Crea la tabla equipamientos con índice GIST sobre geom.

Revision ID: 0001
Revises:
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # La extensión se crea aquí para que la migración funcione en un Postgres limpio (p. ej. RDS).
    # El downgrade no la elimina: otros objetos podrían depender de ella.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "equipamientos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("categoria", sa.String(length=64), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column(
            "geom",
            Geography(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column("fuente", sa.String(length=255), nullable=False),
        sa.Column("licencia", sa.String(length=255), nullable=False),
        sa.Column("descargado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_equipamientos_categoria", "equipamientos", ["categoria"])
    op.create_index("ix_equipamientos_geom", "equipamientos", ["geom"], postgresql_using="gist")


def downgrade() -> None:
    op.drop_index("ix_equipamientos_geom", table_name="equipamientos")
    op.drop_index("ix_equipamientos_categoria", table_name="equipamientos")
    op.drop_table("equipamientos")
