"""Permite progenitores externos en cruces

Revision ID: c8a4b1d94e71
Revises: f3f4d43d66c8
Create Date: 2026-07-30 09:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "c8a4b1d94e71"
down_revision = "f3f4d43d66c8"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("cruces") as batch_op:
        batch_op.alter_column(
            "planta_madre_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.alter_column(
            "planta_padre_id", existing_type=sa.Integer(), nullable=True
        )
        for name, length in (
            ("madre_externa_genero", 100),
            ("madre_externa_especie", 100),
            ("madre_externa_hibrido", 180),
            ("madre_externa_cultivar", 150),
            ("madre_externa_codigo", 100),
            ("madre_externa_procedencia", 200),
            ("padre_externo_genero", 100),
            ("padre_externo_especie", 100),
            ("padre_externo_hibrido", 180),
            ("padre_externo_cultivar", 150),
            ("padre_externo_codigo", 100),
            ("padre_externo_procedencia", 200),
        ):
            batch_op.add_column(sa.Column(name, sa.String(length=length)))
        batch_op.add_column(sa.Column("madre_externa_descripcion", sa.Text()))
        batch_op.add_column(sa.Column("padre_externo_descripcion", sa.Text()))


def downgrade():
    with op.batch_alter_table("cruces") as batch_op:
        for name in (
            "padre_externo_descripcion",
            "madre_externa_descripcion",
            "padre_externo_procedencia",
            "padre_externo_codigo",
            "padre_externo_cultivar",
            "padre_externo_hibrido",
            "padre_externo_especie",
            "padre_externo_genero",
            "madre_externa_procedencia",
            "madre_externa_codigo",
            "madre_externa_cultivar",
            "madre_externa_hibrido",
            "madre_externa_especie",
            "madre_externa_genero",
        ):
            batch_op.drop_column(name)
        batch_op.alter_column(
            "planta_padre_id", existing_type=sa.Integer(), nullable=False
        )
        batch_op.alter_column(
            "planta_madre_id", existing_type=sa.Integer(), nullable=False
        )
