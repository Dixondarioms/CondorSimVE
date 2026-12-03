"""Cóndor conjunto: perfil del adversario (Estado real, país imaginario o actor no estatal) y su nombre

Revision ID: 0067
Revises: 0066
"""

import sqlalchemy as sa
from alembic import op

revision = "0067"
down_revision = "0066"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("escenarios") as t:
        t.add_column(sa.Column("perfil_rojo", sa.String(length=12), nullable=False, server_default=""))
        t.add_column(sa.Column("nombre_rojo", sa.String(length=80), nullable=False, server_default=""))


def downgrade() -> None:
    with op.batch_alter_table("escenarios") as t:
        t.drop_column("nombre_rojo")
        t.drop_column("perfil_rojo")
