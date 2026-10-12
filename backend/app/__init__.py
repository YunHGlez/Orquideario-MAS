from flask import Flask, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .extensions import db, jwt, limiter, migrate

INSECURE_DEFAULT_KEY = "cambiar-en-produccion"


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    if not app.testing and (
        app.config["SECRET_KEY"] == INSECURE_DEFAULT_KEY
        or app.config["JWT_SECRET_KEY"] == INSECURE_DEFAULT_KEY
    ):
        raise RuntimeError(
            "FLASK_SECRET_KEY/JWT_SECRET_KEY no están configuradas. Define "
            "claves aleatorias reales antes de iniciar la aplicación."
        )

    if app.config["TRUSTED_PROXIES"]:
        hops = app.config["TRUSTED_PROXIES"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops)

    db.init_app(app)
    migrate.init_app(app, db, compare_type=True)
    jwt.init_app(app)
    limiter.init_app(app)
    register_jwt_handlers()

    from . import models  # noqa: F401
    from .audit import register_audit_listeners
    from .api import api_bp
    from .auth import auth_bp
    from .cli import register_commands

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(api_bp, url_prefix="/api")
    register_audit_listeners()
    register_commands(app)
    register_error_handlers(app)

    return app


def register_jwt_handlers() -> None:
    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify(error="Se requiere iniciar sesión."), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify(error="La sesión no es válida."), 422

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return jsonify(error="La sesión expiró."), 401

    @jwt.needs_fresh_token_loader
    def fresh_token_required(jwt_header, jwt_payload):
        return jsonify(error="Se requiere una autenticación reciente."), 401

    @jwt.revoked_token_loader
    def revoked_token(jwt_header, jwt_payload):
        return jsonify(error="La sesión fue revocada."), 401


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify(error="Solicitud inválida."), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify(error="Recurso no encontrado."), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify(error="Método no permitido."), 405

    @app.errorhandler(409)
    def conflict(error):
        return jsonify(error="El registro entra en conflicto con uno existente."), 409

    @app.errorhandler(413)
    def file_too_large(error):
        return jsonify(error="La imagen supera el tamaño máximo permitido."), 413

    @app.errorhandler(429)
    def too_many_requests(error):
        return jsonify(
            error="Demasiados intentos. Espera unos minutos e inténtalo de nuevo."
        ), 429

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify(error="Error interno del servidor."), 500
