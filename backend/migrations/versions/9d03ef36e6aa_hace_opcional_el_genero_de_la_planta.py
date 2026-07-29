"""Hace opcional el género de la planta

Revision ID: 9d03ef36e6aa
Revises: ddafe11bcf64
Create Date: 2026-07-28 23:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "9d03ef36e6aa"
down_revision = "ddafe11bcf64"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.alter_column(
            "genero_id",
            existing_type=sa.Integer(),
            nullable=True,
        )


def downgrade():
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.alter_column(
            "genero_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
