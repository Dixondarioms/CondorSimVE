"""Cóndor: mantenimiento de las aeronaves (horas de vuelo, taller de las bases)

Revision ID: 0065
Revises: 0064
"""

import sqlalchemy as sa
from alembic import op

revision = "0065"
down_revision = "0064"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("unidades") as t:
        t.add_column(sa.Column("horas_vuelo", sa.Float(), nullable=False, server_default="0"))
        t.add_column(sa.Column("mant_hasta", sa.Float(), nullable=True))
        t.add_column(sa.Column("mant_motivo", sa.String(length=12), nullable=True))
        t.add_column(sa.Column("taller_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("unidades") as t:
        t.drop_column("taller_json")
        t.drop_column("mant_motivo")
        t.drop_column("mant_hasta")
        t.drop_column("horas_vuelo")
