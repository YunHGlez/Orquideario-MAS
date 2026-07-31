"""Agrega bitácora de cambios

Revision ID: f3f4d43d66c8
Revises: 5fbca62ea010
Create Date: 2026-07-29 13:15:00
"""

from alembic import op
import sqlalchemy as sa


revision = "f3f4d43d66c8"
down_revision = "5fbca62ea010"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "bitacora",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entidad", sa.String(length=50), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=True),
        sa.Column("registro", sa.String(length=150), nullable=True),
        sa.Column("accion", sa.String(length=20), nullable=False),
        sa.Column("cambios", sa.Text(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=True),
        sa.Column(
            "fecha",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_bitacora_usuario_id_usuarios"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bitacora")),
    )
    op.create_index(op.f("ix_bitacora_accion"), "bitacora", ["accion"])
    op.create_index(op.f("ix_bitacora_entidad"), "bitacora", ["entidad"])
    op.create_index(op.f("ix_bitacora_fecha"), "bitacora", ["fecha"])
    op.create_index(op.f("ix_bitacora_registro_id"), "bitacora", ["registro_id"])
    op.create_index(op.f("ix_bitacora_usuario_id"), "bitacora", ["usuario_id"])


def downgrade():
    op.drop_index(op.f("ix_bitacora_usuario_id"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_registro_id"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_fecha"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_entidad"), table_name="bitacora")
    op.drop_index(op.f("ix_bitacora_accion"), table_name="bitacora")
    op.drop_table("bitacora")
