"""Añade a cada equipamiento su capa, el identificador de la fuente y el tipo.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Sin valor por defecto: hasta esta versión no había importador que llenara la tabla.
    op.add_column("equipamientos", sa.Column("capa", sa.Text(), nullable=False))
    op.add_column("equipamientos", sa.Column("id_externo", sa.Text(), nullable=False))
    op.add_column("equipamientos", sa.Column("tipo", sa.Text(), nullable=True))
    op.create_unique_constraint(
        "uq_equipamientos_capa_id_externo", "equipamientos", ["capa", "id_externo"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_equipamientos_capa_id_externo", "equipamientos")
    op.drop_column("equipamientos", "tipo")
    op.drop_column("equipamientos", "id_externo")
    op.drop_column("equipamientos", "capa")
