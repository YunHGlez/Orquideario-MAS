def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"estado": "ok"}


def test_protected_endpoint_requires_login(client):
    response = client.get("/api/plantas")
    assert response.status_code == 401
    assert response.json["error"] == "Se requiere iniciar sesión."


def test_login_me_and_logout(client):
    login = client.post(
        "/api/auth/login",
        json={
            "correo": "ADMIN@ORQUIDEARIO.TEST",
            "password": "clave-segura",
        },
    )
    assert login.status_code == 200
    assert login.json["usuario"]["rol"] == "Administrador"

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json["usuario"]["correo"] == "admin@orquideario.test"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_admin_can_create_user(authenticated_client):
    response = authenticated_client.post(
        "/api/auth/usuarios",
        json={
            "nombre": "Consulta",
            "correo": "consulta@orquideario.test",
            "password": "otra-clave-segura",
            "rol": "Consulta",
        },
    )
    assert response.status_code == 201
    assert response.json["rol"] == "Consulta"


def test_consultation_role_cannot_write(client, app):
    from sqlalchemy import select
    from werkzeug.security import generate_password_hash

    from app.extensions import db
    from app.models import Rol, Usuario

    with app.app_context():
        rol = db.session.scalar(select(Rol).where(Rol.nombre == "Consulta"))
        db.session.add(
            Usuario(
                nombre="Solo consulta",
                correo="lector@orquideario.test",
                password_hash=generate_password_hash("clave-de-consulta"),
                rol_id=rol.id,
            )
        )
        db.session.commit()

    assert (
        client.post(
            "/api/auth/login",
            json={
                "correo": "lector@orquideario.test",
                "password": "clave-de-consulta",
            },
        ).status_code
        == 200
    )
    response = client.post("/api/catalogo/generos", json={"nombre": "Cattleya"})
    assert response.status_code == 403
    assert client.get("/api/bitacora").status_code == 403
