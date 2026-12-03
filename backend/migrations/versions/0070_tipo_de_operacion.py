"""Cóndor conjunto: tipo de operación y plan de responsabilidades de los componentes

Revision ID: 0070
Revises: 0069
"""

import sqlalchemy as sa
from alembic import op

revision = "0070"
down_revision = "0069"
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
