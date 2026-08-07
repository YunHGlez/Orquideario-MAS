"""Agrega autopolinización en cruces

Revision ID: e2b8f1a6c9d4
Revises: c8a4b1d94e71
Create Date: 2026-08-07 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "e2b8f1a6c9d4"
down_revision = "c8a4b1d94e71"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("cruces") as batch_op:
        batch_op.drop_constraint(
            batch_op.f("ck_cruces_plantas_distintas"),
            type_="check",
        )
        batch_op.add_column(
            sa.Column(
                "tipo_cruce",
                sa.String(length=20),
                server_default="normal",
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            "plantas_distintas",
            "tipo_cruce = 'self' OR planta_madre_id <> planta_padre_id",
        )


def downgrade():
    with op.batch_alter_table("cruces") as batch_op:
        batch_op.drop_constraint(
            batch_op.f("ck_cruces_plantas_distintas"),
            type_="check",
        )
        batch_op.drop_column("tipo_cruce")
        batch_op.create_check_constraint(
            "plantas_distintas",
            "planta_madre_id <> planta_padre_id",
        )
