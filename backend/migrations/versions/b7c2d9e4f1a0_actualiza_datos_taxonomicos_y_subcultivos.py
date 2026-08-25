"""Actualiza datos taxonómicos y subcultivos

Revision ID: b7c2d9e4f1a0
Revises: e2b8f1a6c9d4
Create Date: 2026-08-25 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "b7c2d9e4f1a0"
down_revision = "e2b8f1a6c9d4"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    null_genus_count = connection.scalar(
        sa.text("SELECT COUNT(*) FROM plantas WHERE genero_id IS NULL")
    )
    if null_genus_count:
        connection.execute(
            sa.text(
                "INSERT INTO generos (nombre) "
                "SELECT :nombre WHERE NOT EXISTS "
                "(SELECT 1 FROM generos WHERE nombre = :nombre)"
            ),
            {"nombre": "Sin identificar"},
        )
        fallback_genus_id = connection.scalar(
            sa.text("SELECT id FROM generos WHERE nombre = :nombre"),
            {"nombre": "Sin identificar"},
        )
        connection.execute(
            sa.text(
                "UPDATE plantas SET genero_id = :genero_id "
                "WHERE genero_id IS NULL"
            ),
            {"genero_id": fallback_genus_id},
        )

    with op.batch_alter_table("plantas") as batch_op:
        batch_op.add_column(sa.Column("subespecie", sa.String(length=100)))
        batch_op.add_column(sa.Column("forma", sa.String(length=100)))
        batch_op.add_column(sa.Column("mote", sa.String(length=150)))
        batch_op.add_column(sa.Column("colector", sa.String(length=150)))
        batch_op.add_column(sa.Column("numero_colecta", sa.String(length=100)))
        batch_op.alter_column(
            "genero_id",
            existing_type=sa.Integer(),
            nullable=False,
        )


def downgrade():
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.alter_column(
            "genero_id",
            existing_type=sa.Integer(),
            nullable=True,
        )
        batch_op.drop_column("numero_colecta")
        batch_op.drop_column("colector")
        batch_op.drop_column("mote")
        batch_op.drop_column("forma")
        batch_op.drop_column("subespecie")
