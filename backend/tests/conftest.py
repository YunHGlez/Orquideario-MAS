import pytest
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app import create_app
from app.cli import seed_catalogs
from app.config import TestingConfig
from app.extensions import db
from app.models import Rol, Usuario


@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        seed_catalogs()
        rol = db.session.scalar(select(Rol).where(Rol.nombre == "Administrador"))
        db.session.add(
            Usuario(
                nombre="Administradora",
                correo="admin@orquideario.test",
                password_hash=generate_password_hash("clave-segura"),
                rol_id=rol.id,
            )
        )
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def authenticated_client(client):
    response = client.post(
        "/api/auth/login",
        json={
            "correo": "admin@orquideario.test",
            "password": "clave-segura",
        },
    )
    assert response.status_code == 200
    return client
