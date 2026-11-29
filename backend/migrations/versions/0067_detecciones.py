"""Cóndor: detecciones (quien detecto a quien y cuando) para el informe y la repeticion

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
    with op.batch_alter_table("fotogramas") as t:
        t.add_column(sa.Column("detecciones_json", sa.Text(), nullable=True))
    op.create_table(
        "detecciones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("escenario_id", sa.Integer(), sa.ForeignKey("escenarios.id"), nullable=False),
        sa.Column("bando", sa.String(10), nullable=False),
        sa.Column("blanco_id", sa.Integer(), nullable=False),
        sa.Column("sensor_id", sa.Integer(), nullable=True),
        sa.Column("medio", sa.String(12), nullable=False, server_default="sensor"),
        sa.Column("desde", sa.Float(), nullable=False),
        sa.Column("hasta", sa.Float(), nullable=True),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
    )
    op.create_index("ix_detecciones_escenario_id", "detecciones", ["escenario_id"])


def downgrade() -> None:
    op.drop_index("ix_detecciones_escenario_id", "detecciones")
    op.drop_table("detecciones")
    with op.batch_alter_table("fotogramas") as t:
        t.drop_column("detecciones_json")
