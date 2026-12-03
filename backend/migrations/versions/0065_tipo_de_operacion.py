"""Cóndor conjunto: tipo de operación y plan de responsabilidades de los componentes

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
    with op.batch_alter_table("escenarios") as t:
        t.add_column(sa.Column("tipo_operacion", sa.String(length=30), nullable=False, server_default=""))
        t.add_column(sa.Column("plan_operacion_json", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("escenarios") as t:
        t.drop_column("plan_operacion_json")
        t.drop_column("tipo_operacion")
