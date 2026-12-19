"""Añade id_externo y la clave única (fuente, id_externo) para importar de forma idempotente.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# La migración exige una tabla vacía o sin filas previas: la capa se carga después con el job.
# Si hubiera filas sin id_externo, la columna NOT NULL fallaría y no se perdería ningún dato.


def upgrade() -> None:
    op.add_column(
        "equipamientos",
        sa.Column("id_externo", sa.String(length=64), nullable=False),
    )
    op.create_unique_constraint(
        "uq_equipamientos_fuente_id_externo",
        "equipamientos",
        ["fuente", "id_externo"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_equipamientos_fuente_id_externo", "equipamientos", type_="unique")
    op.drop_column("equipamientos", "id_externo")
