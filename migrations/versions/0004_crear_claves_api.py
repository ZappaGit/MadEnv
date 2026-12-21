"""Crea la tabla claves_api: claves de acceso de agentes, guardadas solo como hash SHA-256.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "claves_api",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cliente", sa.String(length=100), nullable=False),
        sa.Column("hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("activa", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("claves_api")
