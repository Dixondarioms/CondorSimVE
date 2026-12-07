"""Clases de abastecimiento (I a X): lo que lleva cada unidad, las existencias de las bases y la mezcla de los convoyes

Revision ID: 0073
Revises: 0072
"""

import sqlalchemy as sa
from alembic import op

revision = "0073"
down_revision = "0072"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("unidades") as t:
        t.add_column(sa.Column("clases_json", sa.Text(), nullable=True))
        t.add_column(sa.Column("existencias_clases_json", sa.Text(), nullable=True))
        t.add_column(sa.Column("mezcla_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("unidades") as t:
        t.drop_column("mezcla_json")
        t.drop_column("existencias_clases_json")
        t.drop_column("clases_json")
