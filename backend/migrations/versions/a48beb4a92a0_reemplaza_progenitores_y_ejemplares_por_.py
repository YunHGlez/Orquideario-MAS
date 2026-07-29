"""Reemplaza progenitores y ejemplares por plantas y subcultivos.

Esta revisión conserva usuarios, roles, géneros y especies. Las tablas del
dominio experimental anterior se reemplazan porque sus conceptos no tienen una
correspondencia inequívoca con el nuevo modelo.

Revision ID: a48beb4a92a0
Revises: 41186e44bc1c
"""

from datetime import date, datetime

from alembic import op
import sqlalchemy as sa


revision = "a48beb4a92a0"
down_revision = "41186e44bc1c"
branch_labels = None
depends_on = None


def _audit_columns():
    return [
        sa.Column("creado_por", sa.Integer(), nullable=True),
        sa.Column("modificado_por", sa.Integer(), nullable=True),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "fecha_modificacion",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
    ]


def _audit_constraints(table):
    return [
        sa.ForeignKeyConstraint(
            ["creado_por"],
            ["usuarios.id"],
            name=op.f(f"fk_{table}_creado_por_usuarios"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["modificado_por"],
            ["usuarios.id"],
            name=op.f(f"fk_{table}_modificado_por_usuarios"),
            ondelete="SET NULL",
        ),
    ]


def _as_date(value):
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _as_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def upgrade():
    connection = op.get_bind()
    legacy_parents = connection.execute(
        sa.text(
            """
            SELECT p.*, e.genero_id, v.nombre AS cultivar_anterior
            FROM progenitores AS p
            JOIN especies AS e ON e.id = p.especie_id
            LEFT JOIN variedades AS v ON v.id = p.variedad_id
            ORDER BY p.id
            """
        )
    ).mappings().all()
    legacy_crosses = connection.execute(
        sa.text("SELECT * FROM cruces ORDER BY id")
    ).mappings().all()
    legacy_lots = connection.execute(
        sa.text(
            """
            SELECT l.*, el.nombre AS estado_anterior
            FROM lotes AS l
            JOIN estados_lote AS el ON el.id = l.estado_id
            ORDER BY l.id
            """
        )
    ).mappings().all()
    legacy_specimens = connection.execute(
        sa.text(
            """
            SELECT e.*, ee.nombre AS estado_anterior,
                   l.cruce_id, c.progenitor_capsula_id
            FROM ejemplares AS e
            JOIN estados_ejemplar AS ee ON ee.id = e.estado_id
            JOIN lotes AS l ON l.id = e.lote_id
            JOIN cruces AS c ON c.id = l.cruce_id
            ORDER BY e.id
            """
        )
    ).mappings().all()
    legacy_images = {}
    for row in connection.execute(
        sa.text(
            "SELECT ejemplar_id, ruta FROM fotografias_ejemplar ORDER BY id"
        )
    ).mappings():
        legacy_images.setdefault(row["ejemplar_id"], row["ruta"])

    def observations(*parts):
        return "\n".join(str(part) for part in parts if part not in (None, ""))

    # Retira primero las dependencias del dominio anterior.
    op.drop_table("fotografias_ejemplar")
    op.drop_table("fotografias_lote")
    op.drop_table("ejemplares")
    op.drop_table("lotes")
    op.drop_table("cruces")
    op.drop_table("progenitores")
    op.drop_table("variedades")
    op.drop_table("estados_lote")
    op.drop_table("estados_ejemplar")

    # Plantas se crea antes que lotes por ser necesaria para cruces. La FK
    # circular lote_origen_id se agrega cuando lotes ya existe.
    op.create_table(
        "plantas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=50), nullable=False),
        sa.Column("genero_id", sa.Integer(), nullable=False),
        sa.Column("especie_id", sa.Integer(), nullable=True),
        sa.Column("hibrido", sa.String(length=150), nullable=True),
        sa.Column("cultivar", sa.String(length=150), nullable=True),
        sa.Column("fecha_ingreso", sa.Date(), nullable=True),
        sa.Column("tipo_origen", sa.String(length=50), nullable=False),
        sa.Column("lote_origen_id", sa.Integer(), nullable=True),
        sa.Column("estado", sa.String(length=50), nullable=False),
        sa.Column("ubicacion", sa.String(length=150), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("imagen", sa.String(length=500), nullable=True),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["genero_id"],
            ["generos.id"],
            name=op.f("fk_plantas_genero_id_generos"),
        ),
        sa.ForeignKeyConstraint(
            ["especie_id"],
            ["especies.id"],
            name=op.f("fk_plantas_especie_id_especies"),
        ),
        *_audit_constraints("plantas"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plantas")),
        sa.UniqueConstraint("codigo", name=op.f("uq_plantas_codigo")),
    )

    plants_table = sa.table(
        "plantas",
        sa.column("id", sa.Integer()),
        sa.column("codigo", sa.String()),
        sa.column("genero_id", sa.Integer()),
        sa.column("especie_id", sa.Integer()),
        sa.column("hibrido", sa.String()),
        sa.column("cultivar", sa.String()),
        sa.column("fecha_ingreso", sa.Date()),
        sa.column("tipo_origen", sa.String()),
        sa.column("lote_origen_id", sa.Integer()),
        sa.column("estado", sa.String()),
        sa.column("ubicacion", sa.String()),
        sa.column("observaciones", sa.Text()),
        sa.column("imagen", sa.String()),
        sa.column("creado_por", sa.Integer()),
        sa.column("modificado_por", sa.Integer()),
        sa.column("fecha_creacion", sa.DateTime()),
        sa.column("fecha_modificacion", sa.DateTime()),
    )
    parent_by_id = {row["id"]: row for row in legacy_parents}
    used_codes = set()
    converted_parents = []
    for row in legacy_parents:
        code = row["codigo"] or f"PL-ANT-{row['id']:04d}"
        if code in used_codes:
            code = f"{code}-P{row['id']}"
        used_codes.add(code)
        converted_parents.append(
            {
                "id": row["id"],
                "codigo": code,
                "genero_id": row["genero_id"],
                "especie_id": row["especie_id"],
                "hibrido": None,
                "cultivar": row["cultivar_anterior"],
                "fecha_ingreso": None,
                "tipo_origen": "Registro anterior",
                "lote_origen_id": None,
                "estado": "Activa",
                "ubicacion": None,
                "observaciones": observations(
                    row["nombre_descriptivo"], row["notas"]
                ),
                "imagen": None,
                "creado_por": row["creado_por"],
                "modificado_por": row["modificado_por"],
                "fecha_creacion": _as_datetime(row["fecha_creacion"]),
                "fecha_modificacion": _as_datetime(row["fecha_modificacion"]),
            }
        )
    if converted_parents:
        op.bulk_insert(plants_table, converted_parents)

    op.create_table(
        "cruces",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=50), nullable=False),
        sa.Column("planta_madre_id", sa.Integer(), nullable=False),
        sa.Column("planta_padre_id", sa.Integer(), nullable=False),
        sa.Column("fecha_polinizacion", sa.Date(), nullable=True),
        sa.Column("fecha_cosecha_capsula", sa.Date(), nullable=True),
        sa.Column("estado", sa.String(length=50), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        *_audit_columns(),
        sa.CheckConstraint(
            "planta_madre_id <> planta_padre_id",
            name=op.f("ck_cruces_plantas_distintas"),
        ),
        sa.ForeignKeyConstraint(
            ["planta_madre_id"],
            ["plantas.id"],
            name=op.f("fk_cruces_planta_madre_id_plantas"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["planta_padre_id"],
            ["plantas.id"],
            name=op.f("fk_cruces_planta_padre_id_plantas"),
            ondelete="RESTRICT",
        ),
        *_audit_constraints("cruces"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cruces")),
        sa.UniqueConstraint("codigo", name=op.f("uq_cruces_codigo")),
    )

    crosses_table = sa.table(
        "cruces",
        sa.column("id", sa.Integer()),
        sa.column("codigo", sa.String()),
        sa.column("planta_madre_id", sa.Integer()),
        sa.column("planta_padre_id", sa.Integer()),
        sa.column("fecha_polinizacion", sa.Date()),
        sa.column("fecha_cosecha_capsula", sa.Date()),
        sa.column("estado", sa.String()),
        sa.column("observaciones", sa.Text()),
        sa.column("creado_por", sa.Integer()),
        sa.column("modificado_por", sa.Integer()),
        sa.column("fecha_creacion", sa.DateTime()),
        sa.column("fecha_modificacion", sa.DateTime()),
    )
    if legacy_crosses:
        op.bulk_insert(
            crosses_table,
            [
                {
                    "id": row["id"],
                    "codigo": row["codigo"],
                    "planta_madre_id": row["progenitor_capsula_id"],
                    "planta_padre_id": row["progenitor_polen_id"],
                    "fecha_polinizacion": _as_date(row["fecha_cruce"]),
                    "fecha_cosecha_capsula": None,
                    "estado": "Registrado",
                    "observaciones": row["notas"],
                    "creado_por": row["creado_por"],
                    "modificado_por": row["modificado_por"],
                    "fecha_creacion": _as_datetime(row["fecha_creacion"]),
                    "fecha_modificacion": _as_datetime(row["fecha_modificacion"]),
                }
                for row in legacy_crosses
            ],
        )

    op.create_table(
        "lotes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=70), nullable=False),
        sa.Column("cruce_id", sa.Integer(), nullable=False),
        sa.Column("fecha_siembra", sa.Date(), nullable=True),
        sa.Column("cantidad_inicial", sa.Integer(), nullable=True),
        sa.Column("cantidad_actual", sa.Integer(), nullable=True),
        sa.Column("etapa_actual", sa.String(length=100), nullable=True),
        sa.Column("estado", sa.String(length=50), nullable=False),
        sa.Column("ubicacion", sa.String(length=150), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["cruce_id"],
            ["cruces.id"],
            name=op.f("fk_lotes_cruce_id_cruces"),
            ondelete="RESTRICT",
        ),
        *_audit_constraints("lotes"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lotes")),
        sa.UniqueConstraint("codigo", name=op.f("uq_lotes_codigo")),
    )

    lots_table = sa.table(
        "lotes",
        sa.column("id", sa.Integer()),
        sa.column("codigo", sa.String()),
        sa.column("cruce_id", sa.Integer()),
        sa.column("fecha_siembra", sa.Date()),
        sa.column("cantidad_inicial", sa.Integer()),
        sa.column("cantidad_actual", sa.Integer()),
        sa.column("etapa_actual", sa.String()),
        sa.column("estado", sa.String()),
        sa.column("ubicacion", sa.String()),
        sa.column("observaciones", sa.Text()),
        sa.column("creado_por", sa.Integer()),
        sa.column("modificado_por", sa.Integer()),
        sa.column("fecha_creacion", sa.DateTime()),
        sa.column("fecha_modificacion", sa.DateTime()),
    )
    if legacy_lots:
        op.bulk_insert(
            lots_table,
            [
                {
                    "id": row["id"],
                    "codigo": row["codigo"],
                    "cruce_id": row["cruce_id"],
                    "fecha_siembra": _as_date(row["fecha_siembra"]),
                    "cantidad_inicial": row["cantidad_inicial"],
                    "cantidad_actual": row["cantidad_inicial"],
                    "etapa_actual": "Sin especificar",
                    "estado": row["estado_anterior"],
                    "ubicacion": None,
                    "observaciones": observations(
                        f"Procedencia anterior: {row['procedencia']}"
                        if row["procedencia"]
                        else None,
                        f"Fecha de adquisición anterior: {row['fecha_adquisicion']}"
                        if row["fecha_adquisicion"]
                        else None,
                        row["notas"],
                    ),
                    "creado_por": row["creado_por"],
                    "modificado_por": row["modificado_por"],
                    "fecha_creacion": _as_datetime(row["fecha_creacion"]),
                    "fecha_modificacion": _as_datetime(row["fecha_modificacion"]),
                }
                for row in legacy_lots
            ],
        )

    with op.batch_alter_table("plantas") as batch_op:
        batch_op.create_foreign_key(
            op.f("fk_plantas_lote_origen_id_lotes"),
            "lotes",
            ["lote_origen_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    converted_specimens = []
    next_plant_id = max(parent_by_id, default=0) + 1
    for row in legacy_specimens:
        parent = parent_by_id[row["progenitor_capsula_id"]]
        code = row["codigo"]
        if code in used_codes:
            code = f"{code}-E{row['id']}"
        used_codes.add(code)
        converted_specimens.append(
            {
                "id": next_plant_id,
                "codigo": code,
                "genero_id": parent["genero_id"],
                "especie_id": None,
                "hibrido": f"Cruce #{row['cruce_id']}",
                "cultivar": None,
                "fecha_ingreso": None,
                "tipo_origen": "Lote in vitro",
                "lote_origen_id": row["lote_id"],
                "estado": row["estado_anterior"],
                "ubicacion": None,
                "observaciones": row["notas"],
                "imagen": legacy_images.get(row["id"]),
                "creado_por": row["creado_por"],
                "modificado_por": row["modificado_por"],
                "fecha_creacion": _as_datetime(row["fecha_creacion"]),
                "fecha_modificacion": _as_datetime(row["fecha_modificacion"]),
            }
        )
        next_plant_id += 1
    if converted_specimens:
        op.bulk_insert(plants_table, converted_specimens)

    op.create_table(
        "subcultivos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lote_id", sa.Integer(), nullable=False),
        sa.Column("numero_subcultivo", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("medio_cultivo", sa.String(length=150), nullable=True),
        sa.Column("etapa", sa.String(length=100), nullable=True),
        sa.Column("cantidad_transferida", sa.Integer(), nullable=True),
        sa.Column("cantidad_descartada", sa.Integer(), nullable=True),
        sa.Column("numero_frascos", sa.Integer(), nullable=True),
        sa.Column("responsable", sa.String(length=150), nullable=True),
        sa.Column("estado", sa.String(length=50), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["lote_id"],
            ["lotes.id"],
            name=op.f("fk_subcultivos_lote_id_lotes"),
            ondelete="RESTRICT",
        ),
        *_audit_constraints("subcultivos"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_subcultivos")),
        sa.UniqueConstraint(
            "lote_id",
            "numero_subcultivo",
            name=op.f("uq_subcultivos_lote_id"),
        ),
    )


def downgrade():
    # La revisión reemplaza un dominio experimental sin equivalencia de datos.
    # El downgrade restaura la revisión anterior mediante su esquema limpio.
    with op.batch_alter_table("plantas") as batch_op:
        batch_op.drop_constraint(
            op.f("fk_plantas_lote_origen_id_lotes"), type_="foreignkey"
        )
    op.drop_table("subcultivos")
    op.drop_table("lotes")
    op.drop_table("cruces")
    op.drop_table("plantas")

    op.create_table(
        "estados_ejemplar",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(50), nullable=False, unique=True),
    )
    op.create_table(
        "estados_lote",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(50), nullable=False, unique=True),
    )
    op.create_table(
        "variedades",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("especie_id", sa.Integer(), sa.ForeignKey("especies.id"), nullable=False),
        sa.Column("nombre", sa.String(100), nullable=False),
        sa.UniqueConstraint("especie_id", "nombre"),
    )
    op.create_table(
        "progenitores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(50), unique=True),
        sa.Column("especie_id", sa.Integer(), sa.ForeignKey("especies.id"), nullable=False),
        sa.Column("variedad_id", sa.Integer(), sa.ForeignKey("variedades.id")),
        sa.Column("nombre_descriptivo", sa.String(150)),
        sa.Column("notas", sa.Text()),
        *_audit_columns(),
        *_audit_constraints("progenitores"),
    )
    op.create_table(
        "cruces",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(50), nullable=False, unique=True),
        sa.Column("progenitor_capsula_id", sa.Integer(), sa.ForeignKey("progenitores.id"), nullable=False),
        sa.Column("progenitor_polen_id", sa.Integer(), sa.ForeignKey("progenitores.id"), nullable=False),
        sa.Column("fecha_cruce", sa.Date()),
        sa.Column("notas", sa.Text()),
        *_audit_columns(),
        *_audit_constraints("cruces"),
    )
    op.create_table(
        "lotes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(70), nullable=False, unique=True),
        sa.Column("cruce_id", sa.Integer(), sa.ForeignKey("cruces.id"), nullable=False),
        sa.Column("estado_id", sa.Integer(), sa.ForeignKey("estados_lote.id"), nullable=False),
        sa.Column("fecha_siembra", sa.Date()),
        sa.Column("fecha_adquisicion", sa.Date()),
        sa.Column("procedencia", sa.String(255)),
        sa.Column("cantidad_inicial", sa.Integer()),
        sa.Column("notas", sa.Text()),
        *_audit_columns(),
        *_audit_constraints("lotes"),
    )
    op.create_table(
        "ejemplares",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(90), nullable=False, unique=True),
        sa.Column("lote_id", sa.Integer(), sa.ForeignKey("lotes.id"), nullable=False),
        sa.Column("numero_en_lote", sa.Integer(), nullable=False),
        sa.Column("estado_id", sa.Integer(), sa.ForeignKey("estados_ejemplar.id"), nullable=False),
        sa.Column("notas", sa.Text()),
        *_audit_columns(),
        *_audit_constraints("ejemplares"),
        sa.UniqueConstraint("lote_id", "numero_en_lote"),
    )
    op.create_table(
        "fotografias_lote",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lote_id", sa.Integer(), sa.ForeignKey("lotes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ruta", sa.String(500), nullable=False),
        sa.Column("descripcion", sa.String(255)),
        sa.Column("fecha_fotografia", sa.Date()),
        sa.Column("creado_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("fecha_modificacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "fotografias_ejemplar",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ejemplar_id", sa.Integer(), sa.ForeignKey("ejemplares.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ruta", sa.String(500), nullable=False),
        sa.Column("descripcion", sa.String(255)),
        sa.Column("fecha_fotografia", sa.Date()),
        sa.Column("creado_por", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="SET NULL")),
        sa.Column("fecha_creacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("fecha_modificacion", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
