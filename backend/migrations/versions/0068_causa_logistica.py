"""Cóndor: la causa del registro logistico admite 40 caracteres ("reabastecimiento en el mar" no entraba en 20 y
PostgreSQL rechazaba la escritura, deteniendo el paso del motor)

Revision ID: 0068
Revises: 0067
"""

import sqlalchemy as sa
from alembic import op

revision = "0068"
down_revision = "0067"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("registro_logistico") as t:
        t.alter_column("causa", existing_type=sa.String(20), type_=sa.String(40), existing_nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("registro_logistico") as t:
        t.alter_column("causa", existing_type=sa.String(40), type_=sa.String(20), existing_nullable=False)
