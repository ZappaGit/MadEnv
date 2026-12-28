"""Crea la tabla equipamientos.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "equipamientos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("categoria", sa.Text(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column(
            "geom",
            Geography(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column("fuente", sa.Text(), nullable=False),
        sa.Column("licencia", sa.Text(), nullable=False),
        sa.Column("descargado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_equipamientos_geom", "equipamientos", ["geom"], postgresql_using="gist"
    )


def downgrade() -> None:
    # La extensión postgis se conserva: puede existir desde antes o usarla otra tabla.
    op.drop_index("ix_equipamientos_geom", table_name="equipamientos")
    op.drop_table("equipamientos")
