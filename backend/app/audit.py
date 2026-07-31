from __future__ import annotations

import json
from datetime import date, datetime

from flask import has_request_context
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from .models import (
    Bitacora,
    Cruce,
    Especie,
    Genero,
    Lote,
    Planta,
    Subcultivo,
    Usuario,
)

AUDITED_MODELS = (Usuario, Genero, Especie, Planta, Cruce, Lote, Subcultivo)
IGNORED_FIELDS = {
    "id",
    "password_hash",
    "creado_por",
    "modificado_por",
    "fecha_creacion",
    "fecha_modificacion",
}
_registered = False


def _value(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _identity() -> int | None:
    if not has_request_context():
        return None
    try:
        identity = get_jwt_identity()
    except RuntimeError:
        return None
    return int(identity) if identity else None


def _label(instance) -> str | None:
    if hasattr(instance, "codigo"):
        return instance.codigo
    if isinstance(instance, Subcultivo):
        return f"S-{instance.numero_subcultivo:03d}"
    if hasattr(instance, "nombre"):
        return instance.nombre
    if isinstance(instance, Usuario):
        return instance.correo
    return None


def _new_changes(instance) -> dict:
    state = inspect(instance)
    return {
        attribute.key: {"anterior": None, "nuevo": _value(getattr(instance, attribute.key))}
        for attribute in state.mapper.column_attrs
        if attribute.key not in IGNORED_FIELDS
    }


def _updated_changes(instance) -> dict:
    state = inspect(instance)
    changes = {}
    if isinstance(instance, Usuario) and state.attrs.password_hash.history.has_changes():
        changes["credenciales"] = {
            "anterior": "[PROTEGIDO]",
            "nuevo": "[PROTEGIDO]",
        }
    for attribute in state.mapper.column_attrs:
        if attribute.key in IGNORED_FIELDS:
            continue
        history = state.attrs[attribute.key].history
        if not history.has_changes():
            continue
        old = history.deleted[0] if history.deleted else None
        new = history.added[0] if history.added else getattr(instance, attribute.key)
        changes[attribute.key] = {
            "anterior": _value(old),
            "nuevo": _value(new),
        }
    return changes


def _deleted_changes(instance) -> dict:
    state = inspect(instance)
    return {
        attribute.key: {"anterior": _value(getattr(instance, attribute.key)), "nuevo": None}
        for attribute in state.mapper.column_attrs
        if attribute.key not in IGNORED_FIELDS
    }


def _collect(session: Session, flush_context, instances) -> None:
    events = []
    user_id = _identity()

    for instance in session.new:
        if isinstance(instance, AUDITED_MODELS):
            events.append((instance, "CREAR", _new_changes(instance), user_id))

    for instance in session.dirty:
        if isinstance(instance, AUDITED_MODELS) and session.is_modified(
            instance, include_collections=False
        ):
            changes = _updated_changes(instance)
            if changes:
                events.append((instance, "MODIFICAR", changes, user_id))

    for instance in session.deleted:
        if isinstance(instance, AUDITED_MODELS):
            events.append((instance, "ELIMINAR", _deleted_changes(instance), user_id))

    if events:
        session.info.setdefault("audit_events", []).extend(events)


def _write(session: Session, flush_context) -> None:
    events = session.info.pop("audit_events", [])
    if not events:
        return
    rows = [
        {
            "entidad": instance.__tablename__,
            "registro_id": instance.id,
            "registro": _label(instance),
            "accion": action,
            "cambios": json.dumps(changes, ensure_ascii=False, sort_keys=True),
            "usuario_id": user_id,
        }
        for instance, action, changes, user_id in events
    ]
    session.connection().execute(Bitacora.__table__.insert(), rows)


def register_audit_listeners() -> None:
    global _registered
    if _registered:
        return
    event.listen(Session, "before_flush", _collect)
    event.listen(Session, "after_flush_postexec", _write)
    _registered = True
