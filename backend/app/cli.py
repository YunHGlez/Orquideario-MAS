import click
from flask import Flask
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import Rol, Usuario

ROLES = ("Administrador", "Editor", "Consulta")


def seed_catalogs() -> None:
    for nombre in ROLES:
        if db.session.scalar(select(Rol).where(Rol.nombre == nombre)) is None:
            db.session.add(Rol(nombre=nombre))
    db.session.commit()


def register_commands(app: Flask) -> None:
    @app.cli.command("seed")
    def seed_command():
        """Crea los roles iniciales."""
        seed_catalogs()
        click.echo("Roles iniciales creados.")

    @app.cli.command("create-admin")
    @click.option("--nombre", prompt=True)
    @click.option("--correo", prompt=True)
    @click.option(
        "--password", prompt=True, hide_input=True, confirmation_prompt=True
    )
    def create_admin_command(nombre: str, correo: str, password: str):
        """Crea el primer usuario administrador."""
        correo = correo.strip().lower()
        if len(password) < 10:
            raise click.ClickException(
                "La contraseña debe contener al menos 10 caracteres."
            )

        seed_catalogs()
        if db.session.scalar(select(Usuario).where(Usuario.correo == correo)):
            raise click.ClickException("Ya existe un usuario con ese correo.")

        rol = db.session.scalar(select(Rol).where(Rol.nombre == "Administrador"))
        db.session.add(
            Usuario(
                nombre=nombre.strip(),
                correo=correo,
                password_hash=generate_password_hash(password),
                rol_id=rol.id,
            )
        )
        db.session.commit()
        click.echo(f"Administrador {correo} creado.")
