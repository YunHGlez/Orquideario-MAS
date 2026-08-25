"""Elimina tipo de origen de plantas

Revision ID: c4e5f6a7b8d9
Revises: b7c2d9e4f1a0
Create Date: 2026-08-25 13:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "c4e5f6a7b8d9"
down_revision = "b7c2d9e4f1a0"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.drop_column("tipo_origen")


def downgrade():
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.add_column(
            sa.Column(
                "tipo_origen",
                sa.String(length=50),
                server_default="Adquirida",
                nullable=False,
            )
        )
