from functools import wraps

from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, limiter
from .models import Rol, Usuario

auth_bp = Blueprint("auth", __name__)


def roles_required(*roles: str):
    def decorator(view):
        @wraps(view)
        @jwt_required()
        def wrapped(*args, **kwargs):
            if get_jwt().get("rol") not in roles:
                return jsonify(error="No tienes permisos para esta operación."), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


def _tokens_response(usuario: Usuario):
    claims = {"rol": usuario.rol.nombre, "nombre": usuario.nombre}
    access_token = create_access_token(
        identity=str(usuario.id), additional_claims=claims
    )
    refresh_token = create_refresh_token(
        identity=str(usuario.id), additional_claims=claims
    )
    response = jsonify(usuario=usuario.to_dict())
    set_access_cookies(response, access_token)
    set_refresh_cookies(response, refresh_token)
    return response


@auth_bp.post("/login")
@limiter.limit("5 per minute;20 per hour")
def login():
    data = request.get_json(silent=True) or {}
    correo = str(data.get("correo", "")).strip().lower()
    password = str(data.get("password", ""))
    if not correo or not password:
        return jsonify(error="Correo y contraseña son obligatorios."), 400

    usuario = db.session.scalar(select(Usuario).where(Usuario.correo == correo))
    if (
        usuario is None
        or not usuario.activo
        or not check_password_hash(usuario.password_hash, password)
    ):
        return jsonify(error="Credenciales incorrectas."), 401

    return _tokens_response(usuario)


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    usuario = db.session.get(Usuario, int(get_jwt_identity()))
    if usuario is None or not usuario.activo:
        return jsonify(error="La cuenta no está disponible."), 401

    claims = {"rol": usuario.rol.nombre, "nombre": usuario.nombre}
    access_token = create_access_token(
        identity=str(usuario.id), additional_claims=claims
    )
    response = jsonify(usuario=usuario.to_dict())
    set_access_cookies(response, access_token)
    return response


@auth_bp.post("/logout")
def logout():
    response = jsonify(mensaje="Sesión cerrada.")
    unset_jwt_cookies(response)
    return response


@auth_bp.get("/me")
@jwt_required()
def me():
    usuario = db.session.get(Usuario, int(get_jwt_identity()))
    if usuario is None or not usuario.activo:
        return jsonify(error="La cuenta no está disponible."), 401
    return jsonify(usuario=usuario.to_dict())


@auth_bp.get("/usuarios")
@roles_required("Administrador")
def list_usuarios():
    usuarios = db.session.scalars(select(Usuario).order_by(Usuario.nombre))
    return jsonify(items=[usuario.to_dict() for usuario in usuarios])


@auth_bp.post("/usuarios")
@roles_required("Administrador")
def create_usuario():
    data = request.get_json(silent=True) or {}
    required = ("nombre", "correo", "password", "rol")
    missing = [field for field in required if not data.get(field)]
    if missing:
        return jsonify(error=f"Campos obligatorios: {', '.join(missing)}."), 400
    if len(data["password"]) < 10:
        return jsonify(error="La contraseña debe contener al menos 10 caracteres."), 400

    correo = data["correo"].strip().lower()
    if db.session.scalar(select(Usuario).where(Usuario.correo == correo)):
        return jsonify(error="Ya existe un usuario con ese correo."), 409
    rol = db.session.scalar(select(Rol).where(Rol.nombre == data["rol"]))
    if rol is None:
        return jsonify(error="El rol indicado no existe."), 400

    usuario = Usuario(
        nombre=data["nombre"].strip(),
        correo=correo,
        password_hash=generate_password_hash(data["password"]),
        rol_id=rol.id,
    )
    db.session.add(usuario)
    db.session.commit()
    return jsonify(usuario.to_dict()), 201


@auth_bp.patch("/usuarios/<int:usuario_id>")
@roles_required("Administrador")
def update_usuario(usuario_id):
    usuario = db.get_or_404(Usuario, usuario_id)
    data = request.get_json(silent=True) or {}
    if "nombre" in data:
        if not str(data["nombre"]).strip():
            return jsonify(error="El nombre no puede estar vacío."), 400
        usuario.nombre = data["nombre"].strip()
    if "activo" in data:
        if not isinstance(data["activo"], bool):
            return jsonify(error="activo debe ser verdadero o falso."), 400
        if usuario.id == int(get_jwt_identity()) and not data["activo"]:
            return jsonify(error="No puedes desactivar tu propia cuenta."), 400
        usuario.activo = data["activo"]
    if "rol" in data:
        rol = db.session.scalar(select(Rol).where(Rol.nombre == data["rol"]))
        if rol is None:
            return jsonify(error="El rol indicado no existe."), 400
        usuario.rol_id = rol.id
    if data.get("password"):
        if len(data["password"]) < 10:
            return jsonify(
                error="La contraseña debe contener al menos 10 caracteres."
            ), 400
        usuario.password_hash = generate_password_hash(data["password"])
    db.session.commit()
    return jsonify(usuario.to_dict())
