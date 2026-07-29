"""Agrega auditoría a taxonomía

Revision ID: 5fbca62ea010
Revises: 9d03ef36e6aa
Create Date: 2026-07-29 08:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "5fbca62ea010"
down_revision = "9d03ef36e6aa"
branch_labels = None
depends_on = None


def _add_audit(table):
    with op.batch_alter_table(table) as batch_op:
        batch_op.add_column(sa.Column("creado_por", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("modificado_por", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "fecha_creacion",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "fecha_modificacion",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            )
        )
        batch_op.create_foreign_key(
            f"fk_{table}_creado_por_usuarios",
            "usuarios",
            ["creado_por"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            f"fk_{table}_modificado_por_usuarios",
            "usuarios",
            ["modificado_por"],
            ["id"],
            ondelete="SET NULL",
        )


def _drop_audit(table):
    with op.batch_alter_table(table) as batch_op:
        batch_op.drop_constraint(
            f"fk_{table}_modificado_por_usuarios", type_="foreignkey"
        )
        batch_op.drop_constraint(f"fk_{table}_creado_por_usuarios", type_="foreignkey")
        batch_op.drop_column("fecha_modificacion")
        batch_op.drop_column("fecha_creacion")
        batch_op.drop_column("modificado_por")
        batch_op.drop_column("creado_por")


def upgrade():
    _add_audit("generos")
    _add_audit("especies")


def downgrade():
    _drop_audit("especies")
    _drop_audit("generos")
