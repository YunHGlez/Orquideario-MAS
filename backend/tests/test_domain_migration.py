from pathlib import Path

from flask_migrate import upgrade
from sqlalchemy import text

from app import create_app
from app.config import TestingConfig
from app.extensions import db


def test_legacy_domain_data_is_converted(tmp_path):
    database = tmp_path / "legacy.db"

    class MigrationConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{database}"

    app = create_app(MigrationConfig)
    migrations = str(Path(__file__).parents[1] / "migrations")

    with app.app_context():
        upgrade(directory=migrations, revision="41186e44bc1c")
        statements = [
            "INSERT INTO generos (id, nombre) VALUES (1, 'Cattleya')",
            "INSERT INTO especies (id, genero_id, nombre) VALUES (1, 1, 'mossiae')",
            "INSERT INTO variedades (id, especie_id, nombre) VALUES (1, 1, 'alba')",
            "INSERT INTO estados_lote (id, nombre) VALUES (1, 'En desarrollo')",
            "INSERT INTO estados_ejemplar (id, nombre) VALUES (1, 'Activo')",
        ]
        for identifier in range(1, 5):
            statements.append(
                "INSERT INTO progenitores "
                "(id, codigo, especie_id, variedad_id, nombre_descriptivo) "
                f"VALUES ({identifier}, 'P-{identifier:03d}', 1, 1, 'Planta {identifier}')"
            )
        statements.extend(
            [
                "INSERT INTO cruces "
                "(id, codigo, progenitor_capsula_id, progenitor_polen_id, fecha_cruce) "
                "VALUES (1, 'CR-001', 1, 2, '2026-07-20')",
                "INSERT INTO lotes "
                "(id, codigo, cruce_id, estado_id, fecha_siembra, cantidad_inicial) "
                "VALUES (1, 'LT-001', 1, 1, '2026-07-25', 50)",
                "INSERT INTO ejemplares "
                "(id, codigo, lote_id, numero_en_lote, estado_id) "
                "VALUES (1, 'PL-100', 1, 1, 1)",
            ]
        )
        for statement in statements:
            db.session.execute(text(statement))
        db.session.commit()

        upgrade(directory=migrations)

        assert db.session.scalar(text("SELECT COUNT(*) FROM plantas")) == 5
        assert db.session.scalar(text("SELECT COUNT(*) FROM cruces")) == 1
        assert db.session.scalar(text("SELECT COUNT(*) FROM lotes")) == 1
        descendant = db.session.execute(
            text(
                "SELECT codigo, lote_origen_id, tipo_origen "
                "FROM plantas WHERE codigo = 'PL-100'"
            )
        ).one()
        assert descendant.lote_origen_id == 1
        assert descendant.tipo_origen == "Lote in vitro"
        cross = db.session.execute(
            text(
                "SELECT planta_madre_id, planta_padre_id "
                "FROM cruces WHERE codigo = 'CR-001'"
            )
        ).one()
        assert cross.planta_madre_id == 1
        assert cross.planta_padre_id == 2
