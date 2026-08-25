from datetime import date
from pathlib import Path
import re
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from .auth import roles_required
from .extensions import db
from .models import Bitacora, Cruce, Especie, Genero, Lote, Planta, Subcultivo

api_bp = Blueprint("api", __name__)
EDIT_ROLES = ("Administrador", "Editor")

CATALOGOS = {
    "estados_planta": ["Activa", "En observación", "Baja"],
    "estados_cruce": [
        "Planificado",
        "Polinizado",
        "Cápsula en desarrollo",
        "Cosechado",
        "Fallido",
    ],
    "tipos_cruce": ["normal", "self"],
    "estados_lote": [
        "Planificado",
        "En cultivo",
        "Finalizado",
        "Contaminado",
        "Baja",
    ],
    "estados_subcultivo": ["Activo", "Completado", "Contaminado", "Descartado"],
    "etapas": [
        "Siembra",
        "Germinación",
        "Protocormos",
        "Multiplicación",
        "Enraizamiento",
        "Aclimatación",
    ],
    "etapas_subcultivo": [
        "Siembra",
        "Protocormo",
        "Graminiforme",
        "Brote",
        "Órganos",
    ],
}

CODE_MODELS = {
    "plantas": (Planta, "PL"),
    "cruces": (Cruce, "CR"),
    "lotes": (Lote, "LT"),
}
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def _code(value, prefix: str) -> str:
    raw = str(value or "").strip().upper()
    match = re.fullmatch(rf"(?:{prefix}[- ]?)?(\d+)", raw)
    if not match:
        raise ValueError(f"El código debe contener solamente el número para {prefix}.")
    return f"{prefix}-{int(match.group(1)):03d}"


def _next_code(model, prefix: str) -> dict:
    numbers = []
    for code in db.session.scalars(select(model.codigo)):
        match = re.fullmatch(rf"{prefix}-(\d+)", code or "")
        if match:
            numbers.append(int(match.group(1)))
    number = max(numbers, default=0) + 1
    return {"numero": number, "codigo": f"{prefix}-{number:03d}", "prefijo": prefix}


def _duplicate_code(model, code: str, item_id: int | None = None) -> bool:
    statement = select(model.id).where(model.codigo == code)
    if item_id is not None:
        statement = statement.where(model.id != item_id)
    return db.session.scalar(statement) is not None


def _json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error="Se esperaba un objeto JSON."), 400)
    return data, None


def _required(data: dict, *fields: str):
    missing = [field for field in fields if data.get(field) in (None, "")]
    if missing:
        return jsonify(error=f"Campos obligatorios: {', '.join(missing)}."), 400
    return None


def _date(value, field: str):
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} debe usar el formato AAAA-MM-DD.")


def _nonnegative(value, field: str, *, required: bool = False):
    if value in (None, "") and not required:
        return None
    if not isinstance(value, int) or value < 0:
        raise ValueError(f"{field} debe ser un entero no negativo.")
    return value


def _page():
    try:
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    except ValueError:
        page, per_page = 1, 20
    return page, per_page


def _paginate(statement, serializer):
    page, per_page = _page()
    pagination = db.paginate(statement, page=page, per_page=per_page, error_out=False)
    return jsonify(
        items=[serializer(item) for item in pagination.items],
        pagina=page,
        por_pagina=per_page,
        total=pagination.total,
        paginas=pagination.pages,
    )


def _commit():
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="El registro duplica o contradice datos existentes."), 409
    return None


def _audit_create(instance):
    user_id = int(get_jwt_identity())
    instance.creado_por = user_id
    instance.modificado_por = user_id


def _audit_update(instance):
    instance.modificado_por = int(get_jwt_identity())


def _delete(instance, conflict_message: str):
    try:
        db.session.delete(instance)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error=conflict_message), 409
    return "", 204


def _validate_taxon(genero_id, especie_id):
    if not genero_id:
        return "El género es obligatorio."
    genero = db.session.get(Genero, genero_id)
    if genero is None:
        return "El género indicado no existe."
    if especie_id:
        especie = db.session.get(Especie, especie_id)
        if especie is None or especie.genero_id != genero.id:
            return "La especie no pertenece al género indicado."
    return None


@api_bp.get("/codigos/siguiente/<recurso>")
@jwt_required()
def next_code(recurso):
    definition = CODE_MODELS.get(recurso)
    if not definition:
        return jsonify(error="El recurso no admite código automático."), 404
    return jsonify(_next_code(*definition))


@api_bp.post("/plantas/imagenes")
@roles_required(*EDIT_ROLES)
def upload_plant_image():
    image = request.files.get("imagen")
    if not image or not image.filename:
        return jsonify(error="Selecciona una imagen."), 400
    extension = Path(secure_filename(image.filename)).suffix.lower().lstrip(".")
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return jsonify(error="Formato no permitido. Usa JPG, PNG o WebP."), 400
    folder = Path(current_app.config["UPLOAD_FOLDER"]) / "plantas"
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.{extension}"
    image.save(folder / filename)
    return jsonify(imagen=f"/api/archivos/plantas/{filename}"), 201


@api_bp.get("/archivos/plantas/<path:filename>")
@jwt_required()
def plant_image(filename):
    folder = Path(current_app.config["UPLOAD_FOLDER"]) / "plantas"
    return send_from_directory(folder, filename)


@api_bp.get("/health")
def health():
    db.session.execute(select(1))
    return jsonify(estado="ok")


@api_bp.get("/bitacora")
@roles_required("Administrador")
def list_bitacora():
    statement = select(Bitacora).order_by(Bitacora.fecha.desc(), Bitacora.id.desc())
    q = request.args.get("q", "").strip()
    if q:
        statement = statement.where(
            or_(
                Bitacora.entidad.ilike(f"%{q}%"),
                Bitacora.registro.ilike(f"%{q}%"),
                Bitacora.cambios.ilike(f"%{q}%"),
            )
        )
    if request.args.get("entidad"):
        statement = statement.where(Bitacora.entidad == request.args["entidad"])
    if request.args.get("accion"):
        statement = statement.where(Bitacora.accion == request.args["accion"])
    if request.args.get("usuario_id"):
        statement = statement.where(Bitacora.usuario_id == request.args["usuario_id"])
    return _paginate(statement, lambda item: item.to_dict())


@api_bp.get("/catalogo/generos")
@jwt_required()
def list_generos():
    q = request.args.get("q", "").strip()
    statement = select(Genero).order_by(Genero.nombre)
    if q:
        statement = statement.where(Genero.nombre.ilike(f"%{q}%"))
    return jsonify(items=[item.to_dict() for item in db.session.scalars(statement)])


@api_bp.post("/catalogo/generos")
@roles_required(*EDIT_ROLES)
def create_genero():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "nombre"):
        return required
    item = Genero(nombre=data["nombre"].strip())
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict()), 201


@api_bp.patch("/catalogo/generos/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_genero(item_id):
    item = db.get_or_404(Genero, item_id)
    data, error = _json()
    if error:
        return error
    if required := _required(data, "nombre"):
        return required
    nombre = data["nombre"].strip()
    duplicate = db.session.scalar(
        select(Genero.id).where(
            func.lower(Genero.nombre) == nombre.lower(),
            Genero.id != item.id,
        )
    )
    if duplicate:
        return jsonify(error=f"Ya existe el género {nombre}."), 409
    item.nombre = nombre
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict())


@api_bp.delete("/catalogo/generos/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_genero(item_id):
    item = db.get_or_404(Genero, item_id)
    if item.especies or item.plantas:
        return jsonify(
            error=(
                "No se puede eliminar: el género tiene "
                f"{len(item.especies)} especies y {len(item.plantas)} plantas asociadas."
            )
        ), 409
    return _delete(item, "El género conserva relaciones que impiden eliminarlo.")


@api_bp.get("/catalogo/especies")
@jwt_required()
def list_especies():
    q = request.args.get("q", "").strip()
    statement = select(Especie).order_by(Especie.nombre)
    if request.args.get("genero_id"):
        statement = statement.where(Especie.genero_id == request.args["genero_id"])
    if q:
        statement = statement.where(Especie.nombre.ilike(f"%{q}%"))
    return jsonify(items=[item.to_dict() for item in db.session.scalars(statement)])


@api_bp.post("/catalogo/especies")
@roles_required(*EDIT_ROLES)
def create_especie():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "genero_id", "nombre"):
        return required
    if db.session.get(Genero, data["genero_id"]) is None:
        return jsonify(error="El género indicado no existe."), 400
    item = Especie(genero_id=data["genero_id"], nombre=data["nombre"].strip())
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict()), 201


@api_bp.patch("/catalogo/especies/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_especie(item_id):
    item = db.get_or_404(Especie, item_id)
    data, error = _json()
    if error:
        return error
    nombre = str(data.get("nombre", item.nombre)).strip()
    genero_id = data.get("genero_id", item.genero_id)
    if not nombre or not genero_id:
        return jsonify(error="Nombre y género son obligatorios."), 400
    if db.session.get(Genero, genero_id) is None:
        return jsonify(error="El género indicado no existe."), 400
    if genero_id != item.genero_id and item.plantas:
        return jsonify(
            error=(
                "No se puede mover la especie porque está asignada a "
                f"{len(item.plantas)} plantas."
            )
        ), 409
    duplicate = db.session.scalar(
        select(Especie.id).where(
            Especie.genero_id == genero_id,
            func.lower(Especie.nombre) == nombre.lower(),
            Especie.id != item.id,
        )
    )
    if duplicate:
        return jsonify(error=f"Ya existe la especie {nombre} en ese género."), 409
    item.nombre = nombre
    item.genero_id = genero_id
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict())


@api_bp.delete("/catalogo/especies/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_especie(item_id):
    item = db.get_or_404(Especie, item_id)
    if item.plantas:
        return jsonify(
            error=(
                "No se puede eliminar: la especie está asignada a "
                f"{len(item.plantas)} plantas."
            )
        ), 409
    return _delete(item, "La especie conserva relaciones que impiden eliminarla.")


@api_bp.get("/catalogo/opciones")
@jwt_required()
def catalog_options():
    def distinct(column):
        return [
            value
            for value in db.session.scalars(
                select(column)
                .where(column.is_not(None), column != "")
                .distinct()
                .order_by(column)
            )
        ]

    return jsonify(
        **CATALOGOS,
        hibridos=distinct(Planta.hibrido),
        cultivares=distinct(Planta.cultivar),
        subespecies=distinct(Planta.subespecie),
        formas=distinct(Planta.forma),
        motes=distinct(Planta.mote),
        colectores=distinct(Planta.colector),
        numeros_colecta=distinct(Planta.numero_colecta),
        ubicaciones=distinct(Planta.ubicacion),
        medios_cultivo=distinct(Subcultivo.medio_cultivo),
        responsables=distinct(Subcultivo.responsable),
    )


@api_bp.get("/plantas")
@jwt_required()
def list_plantas():
    q = request.args.get("q", "").strip()
    statement = select(Planta).order_by(Planta.id.desc())
    if q:
        statement = (
            statement.outerjoin(Planta.genero)
            .outerjoin(Planta.especie)
            .where(
                or_(
                    Planta.codigo.ilike(f"%{q}%"),
                    Genero.nombre.ilike(f"%{q}%"),
                    Especie.nombre.ilike(f"%{q}%"),
                    Planta.hibrido.ilike(f"%{q}%"),
                    Planta.cultivar.ilike(f"%{q}%"),
                    Planta.subespecie.ilike(f"%{q}%"),
                    Planta.forma.ilike(f"%{q}%"),
                    Planta.mote.ilike(f"%{q}%"),
                    Planta.colector.ilike(f"%{q}%"),
                    Planta.numero_colecta.ilike(f"%{q}%"),
                )
            )
        )
    if request.args.get("lote_origen_id"):
        statement = statement.where(
            Planta.lote_origen_id == request.args["lote_origen_id"]
        )
    return _paginate(statement, lambda item: item.to_dict())


def _plant_values(data, item=None):
    genero_id = data.get("genero_id", item.genero_id if item else None)
    especie_id = data.get("especie_id", item.especie_id if item else None) or None
    if error := _validate_taxon(genero_id, especie_id):
        raise ValueError(error)
    hibrido = data.get("hibrido", item.hibrido if item else None) or None
    lote_id = data.get("lote_origen_id", item.lote_origen_id if item else None) or None
    if lote_id and db.session.get(Lote, lote_id) is None:
        raise ValueError("El lote de origen indicado no existe.")
    subcultivo_id = (
        data.get(
            "subcultivo_origen_id",
            item.subcultivo_origen_id if item else None,
        )
        or None
    )
    if subcultivo_id:
        subcultivo = db.session.get(Subcultivo, subcultivo_id)
        if subcultivo is None:
            raise ValueError("El subcultivo de origen indicado no existe.")
        if lote_id and subcultivo.lote_id != lote_id:
            raise ValueError(
                "El subcultivo seleccionado no pertenece al lote de origen."
            )
        lote_id = subcultivo.lote_id
    return {
        "genero_id": genero_id,
        "especie_id": especie_id,
        "hibrido": hibrido,
        "cultivar": data.get("cultivar", item.cultivar if item else None) or None,
        "subespecie": data.get("subespecie", item.subespecie if item else None)
        or None,
        "forma": data.get("forma", item.forma if item else None) or None,
        "mote": data.get("mote", item.mote if item else None) or None,
        "colector": data.get("colector", item.colector if item else None) or None,
        "numero_colecta": data.get(
            "numero_colecta", item.numero_colecta if item else None
        )
        or None,
        "fecha_ingreso": _date(
            data.get("fecha_ingreso", item.fecha_ingreso if item else None),
            "fecha_ingreso",
        ),
        "lote_origen_id": lote_id,
        "subcultivo_origen_id": subcultivo_id,
        "estado": data.get("estado", item.estado if item else "Activa"),
        "ubicacion": data.get("ubicacion", item.ubicacion if item else None) or None,
        "observaciones": data.get(
            "observaciones", item.observaciones if item else None
        )
        or None,
        "imagen": data.get("imagen", item.imagen if item else None) or None,
    }


@api_bp.post("/plantas")
@roles_required(*EDIT_ROLES)
def create_planta():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "codigo", "estado"):
        return required
    try:
        item = Planta(codigo=_code(data["codigo"], "PL"), **_plant_values(data))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True)), 201


@api_bp.get("/plantas/<int:item_id>")
@jwt_required()
def get_planta(item_id):
    return jsonify(db.get_or_404(Planta, item_id).to_dict(detail=True))


@api_bp.patch("/plantas/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_planta(item_id):
    item = db.get_or_404(Planta, item_id)
    data, error = _json()
    if error:
        return error
    try:
        new_code = (
            _code(data["codigo"], "PL") if "codigo" in data else item.codigo
        )
        values = _plant_values(data, item)
        if _duplicate_code(Planta, new_code, item.id):
            return jsonify(error=f"Ya existe otra planta con el código {new_code}."), 409
        item.codigo = new_code
        for field, value in values.items():
            setattr(item, field, value)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True))


@api_bp.delete("/plantas/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_planta(item_id):
    item = db.get_or_404(Planta, item_id)
    if item.cruces_como_madre or item.cruces_como_padre:
        return jsonify(
            error="No se puede eliminar una planta que participa en cruces."
        ), 409
    return _delete(item, "La planta conserva relaciones que impiden eliminarla.")


@api_bp.get("/cruces")
@jwt_required()
def list_cruces():
    statement = select(Cruce).order_by(Cruce.id.desc())
    q = request.args.get("q", "").strip()
    if q:
        statement = statement.where(
            or_(
                Cruce.codigo.ilike(f"%{q}%"),
                Cruce.madre_externa_genero.ilike(f"%{q}%"),
                Cruce.madre_externa_especie.ilike(f"%{q}%"),
                Cruce.madre_externa_hibrido.ilike(f"%{q}%"),
                Cruce.madre_externa_descripcion.ilike(f"%{q}%"),
                Cruce.padre_externo_genero.ilike(f"%{q}%"),
                Cruce.padre_externo_especie.ilike(f"%{q}%"),
                Cruce.padre_externo_hibrido.ilike(f"%{q}%"),
                Cruce.padre_externo_descripcion.ilike(f"%{q}%"),
            )
        )
    return _paginate(statement, lambda item: item.to_dict())


def _parent_values(data, role: str, item=None):
    id_field = f"planta_{role}_id"
    external_field = "madre_externa" if role == "madre" else "padre_externo"
    prefix = external_field
    existing_id = getattr(item, id_field) if item else None
    parent_type = data.get(
        f"{role}_tipo",
        "planta"
        if data.get(id_field, existing_id) is not None
        else "externo",
    )
    if parent_type not in {"planta", "externo"}:
        raise ValueError(f"El tipo de progenitor {role} no es válido.")

    fields = (
        "genero",
        "especie",
        "hibrido",
        "cultivar",
        "codigo",
        "procedencia",
        "descripcion",
    )
    if parent_type == "planta":
        plant_id = data.get(id_field, existing_id)
        if not plant_id or db.session.get(Planta, plant_id) is None:
            raise ValueError(f"La planta {role} no existe.")
        values = {id_field: plant_id}
        values.update({f"{prefix}_{field}": None for field in fields})
        return values

    external = data.get(
        external_field,
        item.progenitor_externo(role) if item else {},
    )
    if not isinstance(external, dict):
        raise ValueError(f"Los datos del progenitor externo {role} no son válidos.")
    cleaned = {
        field: str(external.get(field, "") or "").strip() or None
        for field in fields
    }
    if not any(
        cleaned[field]
        for field in ("genero", "especie", "hibrido", "descripcion")
    ):
        raise ValueError(
            f"Describe el progenitor externo {role}: indica género, especie, "
            "híbrido o una descripción."
        )
    values = {id_field: None}
    values.update({f"{prefix}_{field}": value for field, value in cleaned.items()})
    return values


def _cross_values(data, item=None):
    cross_type = data.get("tipo_cruce", item.tipo_cruce if item else "normal")
    if cross_type not in {"normal", "self"}:
        raise ValueError("El tipo de cruce no es válido.")
    if cross_type == "self":
        plant_id = data.get(
            "planta_madre_id",
            data.get("planta_padre_id", item.planta_madre_id if item else None),
        )
        if not plant_id or db.session.get(Planta, plant_id) is None:
            raise ValueError("Selecciona la planta que se autopoliniza.")
        mother_values = _parent_values(
            {"madre_tipo": "planta", "planta_madre_id": plant_id}, "madre", item
        )
        father_values = _parent_values(
            {"padre_tipo": "planta", "planta_padre_id": plant_id}, "padre", item
        )
    else:
        mother_values = _parent_values(data, "madre", item)
        father_values = _parent_values(data, "padre", item)
    mother = mother_values["planta_madre_id"]
    father = father_values["planta_padre_id"]
    if cross_type != "self" and mother is not None and mother == father:
        raise ValueError("La planta madre y la planta padre deben ser distintas.")
    return {
        "tipo_cruce": cross_type,
        **mother_values,
        **father_values,
        "fecha_polinizacion": _date(
            data.get(
                "fecha_polinizacion", item.fecha_polinizacion if item else None
            ),
            "fecha_polinizacion",
        ),
        "fecha_cosecha_capsula": _date(
            data.get(
                "fecha_cosecha_capsula",
                item.fecha_cosecha_capsula if item else None,
            ),
            "fecha_cosecha_capsula",
        ),
        "estado": data.get("estado", item.estado if item else "Planificado"),
        "observaciones": data.get(
            "observaciones", item.observaciones if item else None
        )
        or None,
    }


@api_bp.post("/cruces")
@roles_required(*EDIT_ROLES)
def create_cruce():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "codigo", "estado"):
        return required
    try:
        item = Cruce(codigo=_code(data["codigo"], "CR"), **_cross_values(data))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True)), 201


@api_bp.get("/cruces/<int:item_id>")
@jwt_required()
def get_cruce(item_id):
    return jsonify(db.get_or_404(Cruce, item_id).to_dict(detail=True))


@api_bp.patch("/cruces/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_cruce(item_id):
    item = db.get_or_404(Cruce, item_id)
    data, error = _json()
    if error:
        return error
    try:
        new_code = (
            _code(data["codigo"], "CR") if "codigo" in data else item.codigo
        )
        values = _cross_values(data, item)
        if _duplicate_code(Cruce, new_code, item.id):
            return jsonify(error=f"Ya existe otro cruce con el código {new_code}."), 409
        item.codigo = new_code
        for field, value in values.items():
            setattr(item, field, value)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True))


@api_bp.delete("/cruces/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_cruce(item_id):
    item = db.get_or_404(Cruce, item_id)
    if item.lotes:
        return jsonify(error="No se puede eliminar un cruce que ya generó lotes."), 409
    return _delete(item, "El cruce conserva relaciones que impiden eliminarlo.")


@api_bp.get("/lotes")
@jwt_required()
def list_lotes():
    statement = select(Lote).order_by(Lote.id.desc())
    q = request.args.get("q", "").strip()
    if q:
        statement = statement.where(
            or_(Lote.codigo.ilike(f"%{q}%"), Lote.ubicacion.ilike(f"%{q}%"))
        )
    if request.args.get("cruce_id"):
        statement = statement.where(Lote.cruce_id == request.args["cruce_id"])
    return _paginate(statement, lambda item: item.to_dict())


def _lot_values(data, item=None):
    cruce_id = data.get("cruce_id", item.cruce_id if item else None)
    if db.session.get(Cruce, cruce_id) is None:
        raise ValueError("El cruce indicado no existe.")
    initial = _nonnegative(
        data.get("cantidad_inicial", item.cantidad_inicial if item else None),
        "cantidad_inicial",
    )
    current = _nonnegative(
        data.get("cantidad_actual", item.cantidad_actual if item else None),
        "cantidad_actual",
    )
    return {
        "cruce_id": cruce_id,
        "fecha_siembra": _date(
            data.get("fecha_siembra", item.fecha_siembra if item else None),
            "fecha_siembra",
        ),
        "cantidad_inicial": initial,
        "cantidad_actual": current,
        "etapa_actual": data.get(
            "etapa_actual", item.etapa_actual if item else None
        )
        or None,
        "estado": data.get("estado", item.estado if item else "Planificado"),
        "ubicacion": data.get("ubicacion", item.ubicacion if item else None) or None,
        "observaciones": data.get(
            "observaciones", item.observaciones if item else None
        )
        or None,
    }


@api_bp.post("/lotes")
@roles_required(*EDIT_ROLES)
def create_lote():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "codigo", "cruce_id", "estado"):
        return required
    try:
        item = Lote(codigo=_code(data["codigo"], "LT"), **_lot_values(data))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True)), 201


@api_bp.get("/lotes/<int:item_id>")
@jwt_required()
def get_lote(item_id):
    return jsonify(db.get_or_404(Lote, item_id).to_dict(detail=True))


@api_bp.patch("/lotes/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_lote(item_id):
    item = db.get_or_404(Lote, item_id)
    data, error = _json()
    if error:
        return error
    try:
        new_code = (
            _code(data["codigo"], "LT") if "codigo" in data else item.codigo
        )
        values = _lot_values(data, item)
        if _duplicate_code(Lote, new_code, item.id):
            return jsonify(error=f"Ya existe otro lote con el código {new_code}."), 409
        item.codigo = new_code
        for field, value in values.items():
            setattr(item, field, value)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True))


@api_bp.delete("/lotes/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_lote(item_id):
    item = db.get_or_404(Lote, item_id)
    if item.plantas_originadas or item.subcultivos:
        return jsonify(
            error="No se puede eliminar un lote con plantas o subcultivos relacionados."
        ), 409
    return _delete(item, "El lote conserva relaciones que impiden eliminarlo.")


@api_bp.get("/subcultivos")
@jwt_required()
def list_subcultivos():
    statement = select(Subcultivo).order_by(
        Subcultivo.fecha.desc(), Subcultivo.id.desc()
    )
    q = request.args.get("q", "").strip()
    if q:
        statement = statement.where(
            or_(
                Subcultivo.medio_cultivo.ilike(f"%{q}%"),
                Subcultivo.responsable.ilike(f"%{q}%"),
                Subcultivo.etapa.ilike(f"%{q}%"),
            )
        )
    if request.args.get("lote_id"):
        statement = statement.where(Subcultivo.lote_id == request.args["lote_id"])
    return _paginate(statement, lambda item: item.to_dict())


def _subculture_values(data, item=None):
    lote_id = data.get("lote_id", item.lote_id if item else None)
    if db.session.get(Lote, lote_id) is None:
        raise ValueError("El lote indicado no existe.")
    number = data.get(
        "numero_subcultivo", item.numero_subcultivo if item else None
    )
    if number in (None, "") and item is None:
        number = (
            db.session.scalar(
                select(func.max(Subcultivo.numero_subcultivo)).where(
                    Subcultivo.lote_id == lote_id
                )
            )
            or 0
        ) + 1
    if not isinstance(number, int) or number < 1:
        raise ValueError("numero_subcultivo debe ser un entero positivo.")
    return {
        "lote_id": lote_id,
        "numero_subcultivo": number,
        "fecha": _date(
            data.get("fecha", item.fecha if item else None), "fecha"
        ),
        "medio_cultivo": data.get(
            "medio_cultivo", item.medio_cultivo if item else None
        )
        or None,
        "etapa": data.get("etapa", item.etapa if item else None) or None,
        "cantidad_transferida": _nonnegative(
            data.get(
                "cantidad_transferida",
                item.cantidad_transferida if item else None,
            ),
            "cantidad_transferida",
        ),
        "cantidad_descartada": _nonnegative(
            data.get(
                "cantidad_descartada",
                item.cantidad_descartada if item else None,
            ),
            "cantidad_descartada",
        ),
        "numero_frascos": _nonnegative(
            data.get("numero_frascos", item.numero_frascos if item else None),
            "numero_frascos",
        ),
        "responsable": data.get(
            "responsable", item.responsable if item else None
        )
        or None,
        "estado": data.get("estado", item.estado if item else "Activo"),
        "observaciones": data.get(
            "observaciones", item.observaciones if item else None
        )
        or None,
    }


@api_bp.post("/subcultivos")
@roles_required(*EDIT_ROLES)
def create_subcultivo():
    data, error = _json()
    if error:
        return error
    if required := _required(data, "lote_id", "fecha", "estado"):
        return required
    try:
        values = _subculture_values(data)
        if values["fecha"] is None:
            raise ValueError("La fecha es obligatoria.")
        item = Subcultivo(**values)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_create(item)
    db.session.add(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True)), 201


@api_bp.get("/subcultivos/<int:item_id>")
@jwt_required()
def get_subcultivo(item_id):
    return jsonify(db.get_or_404(Subcultivo, item_id).to_dict(detail=True))


@api_bp.patch("/subcultivos/<int:item_id>")
@roles_required(*EDIT_ROLES)
def update_subcultivo(item_id):
    item = db.get_or_404(Subcultivo, item_id)
    data, error = _json()
    if error:
        return error
    try:
        for field, value in _subculture_values(data, item).items():
            setattr(item, field, value)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _audit_update(item)
    if conflict := _commit():
        return conflict
    return jsonify(item.to_dict(detail=True))


@api_bp.delete("/subcultivos/<int:item_id>")
@roles_required(*EDIT_ROLES)
def delete_subcultivo(item_id):
    item = db.get_or_404(Subcultivo, item_id)
    if item.plantas_originadas:
        return jsonify(
            error="No se puede eliminar un subcultivo que originó plantas."
        ), 409
    return _delete(
        item,
        "El subcultivo conserva relaciones que impiden eliminarlo.",
    )
