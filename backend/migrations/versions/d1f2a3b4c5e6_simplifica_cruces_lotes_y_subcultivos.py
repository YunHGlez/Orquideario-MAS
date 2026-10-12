"""Simplifica cruces, lotes y subcultivos

Elimina el estado de los cruces; la etapa y las cantidades inicial/actual de
los lotes; y las cantidades de frascos y descartada de los subcultivos. Los
lotes ganan cantidad_frascos, que se inicializa con el número de frascos del
último subcultivo que lo tenga registrado.

Revision ID: d1f2a3b4c5e6
Revises: c4e5f6a7b8d9
Create Date: 2026-10-12 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "d1f2a3b4c5e6"
down_revision = "c4e5f6a7b8d9"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("lotes") as batch_op:
        batch_op.add_column(sa.Column("cantidad_frascos", sa.Integer(), nullable=True))

    op.execute(
        """
        UPDATE lotes SET cantidad_frascos = (
            SELECT s.numero_frascos FROM subcultivos AS s
            WHERE s.lote_id = lotes.id AND s.numero_frascos IS NOT NULL
            ORDER BY s.numero_subcultivo DESC
            LIMIT 1
        )
        """
    )

    with op.batch_alter_table("lotes") as batch_op:
        batch_op.drop_column("cantidad_inicial")
        batch_op.drop_column("cantidad_actual")
        batch_op.drop_column("etapa_actual")

    with op.batch_alter_table("subcultivos") as batch_op:
        batch_op.drop_column("cantidad_descartada")
        batch_op.drop_column("numero_frascos")

    with op.batch_alter_table("cruces") as batch_op:
        batch_op.drop_column("estado")


def downgrade():
    with op.batch_alter_table("cruces") as batch_op:
        batch_op.add_column(
            sa.Column(
                "estado",
                sa.String(length=50),
                server_default="Planificado",
                nullable=False,
            )
        )

    with op.batch_alter_table("subcultivos") as batch_op:
        batch_op.add_column(sa.Column("numero_frascos", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("cantidad_descartada", sa.Integer(), nullable=True)
        )

    with op.batch_alter_table("lotes") as batch_op:
        batch_op.add_column(
            sa.Column("etapa_actual", sa.String(length=100), nullable=True)
        )
        batch_op.add_column(sa.Column("cantidad_actual", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("cantidad_inicial", sa.Integer(), nullable=True))
        batch_op.drop_column("cantidad_frascos")
