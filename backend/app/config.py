import os
from datetime import timedelta

from sqlalchemy.engine import URL


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "cambiar-en-produccion")
    SQLALCHEMY_DATABASE_URI = (
        os.getenv("DATABASE_URL")
        or (
            URL.create(
                "mysql+pymysql",
                username=os.getenv("MYSQL_USER", "orquideario"),
                password=os.getenv("MYSQL_PASSWORD", ""),
                host=os.getenv("MYSQL_HOST", "mysql"),
                port=int(os.getenv("MYSQL_INTERNAL_PORT", "3306")),
                database=os.getenv("MYSQL_DATABASE", "orquidearioMAS"),
            )
            if os.getenv("MYSQL_HOST")
            else "sqlite:///orquideario-dev.db"
        )
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_SECURE = _as_bool(os.getenv("COOKIE_SECURE"))
    JWT_COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "Lax")
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_CSRF_IN_COOKIES = True
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_MINUTES", "30"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.getenv("JWT_REFRESH_DAYS", "7"))
    )

    JSON_SORT_KEYS = False
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "/app/uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "8")) * 1024 * 1024

    # Número de proxies inversos delante de Flask (nginx = 1; Caddy + nginx = 2).
    # Necesario para que el límite de intentos de login use la IP real del cliente.
    TRUSTED_PROXIES = int(os.getenv("TRUSTED_PROXIES", "0"))


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    JWT_SECRET_KEY = "testing-key-with-at-least-thirty-two-bytes"
    JWT_COOKIE_CSRF_PROTECT = False
    RATELIMIT_ENABLED = False
