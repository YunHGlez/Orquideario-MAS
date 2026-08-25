def _post(client, url, **data):
    response = client.post(url, json=data)
    assert response.status_code == 201, response.json
    return response.json


def _catalog(client):
    genero = _post(client, "/api/catalogo/generos", nombre="Cattleya")
    especie = _post(
        client,
        "/api/catalogo/especies",
        genero_id=genero["id"],
        nombre="mossiae",
    )
    return genero, especie


def _plant(client, code, genero, especie, **extra):
    data = {
        "codigo": code,
        "genero_id": genero["id"],
        "especie_id": especie["id"],
        "estado": "Activa",
        **extra,
    }
    return _post(client, "/api/plantas", **data)


def test_complete_plant_cross_lot_subculture_flow(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    mother = _plant(client, "PL-001", genero, especie, cultivar="alba")
    father = _plant(client, "PL-002", genero, especie)

    cross = _post(
        client,
        "/api/cruces",
        codigo="CR-001",
        planta_madre_id=mother["id"],
        planta_padre_id=father["id"],
        fecha_polinizacion="2026-07-20",
        estado="Polinizado",
    )
    lot = _post(
        client,
        "/api/lotes",
        codigo="LT-001",
        cruce_id=cross["id"],
        fecha_siembra="2026-07-25",
        cantidad_inicial=50,
        cantidad_actual=48,
        etapa_actual="Protocormo",
        estado="En cultivo",
    )
    subculture = _post(
        client,
        "/api/subcultivos",
        lote_id=lot["id"],
        fecha="2026-08-20",
        medio_cultivo="Knudson C",
        etapa="Protocormo",
        cantidad_transferida=40,
        numero_frascos=8,
        estado="Activo",
    )
    descendant = _plant(
        client,
        "PL-100",
        genero,
        especie,
        subcultivo_origen_id=subculture["id"],
    )
    second_cross = _post(
        client,
        "/api/cruces",
        codigo="CR-020",
        planta_madre_id=descendant["id"],
        planta_padre_id=father["id"],
        estado="Planificado",
    )

    plant_detail = client.get(f"/api/plantas/{descendant['id']}")
    assert plant_detail.status_code == 200
    assert plant_detail.json["lote_origen"]["codigo"] == "LT-001"
    assert plant_detail.json["subcultivo_origen"]["id"] == subculture["id"]
    assert plant_detail.json["progenitores_origen"]["madre"]["codigo"] == "PL-001"
    assert plant_detail.json["progenitores_origen"]["padre"]["codigo"] == "PL-002"
    assert plant_detail.json["cruces_como_madre"][0]["codigo"] == "CR-020"

    cross_detail = client.get(f"/api/cruces/{cross['id']}")
    assert cross_detail.json["planta_madre"]["codigo"] == "PL-001"
    assert cross_detail.json["lotes"][0]["codigo"] == "LT-001"

    lot_detail = client.get(f"/api/lotes/{lot['id']}")
    assert lot_detail.json["plantas"][0]["codigo"] == "PL-100"
    assert lot_detail.json["subcultivos"][0]["id"] == subculture["id"]

    subculture_detail = client.get(f"/api/subcultivos/{subculture['id']}")
    assert subculture_detail.json["lote"]["codigo"] == "LT-001"
    assert second_cross["planta_madre"]["codigo"] == "PL-100"
    protected = client.delete(f"/api/subcultivos/{subculture['id']}")
    assert protected.status_code == 409
    assert "originó plantas" in protected.json["error"]


def test_plant_rejects_subculture_from_a_different_lot(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    mother = _plant(client, "PL-001", genero, especie)
    father = _plant(client, "PL-002", genero, especie)
    cross = _post(
        client,
        "/api/cruces",
        codigo="CR-001",
        planta_madre_id=mother["id"],
        planta_padre_id=father["id"],
        estado="Planificado",
    )
    first_lot = _post(
        client,
        "/api/lotes",
        codigo="LT-001",
        cruce_id=cross["id"],
        estado="En cultivo",
    )
    second_lot = _post(
        client,
        "/api/lotes",
        codigo="LT-002",
        cruce_id=cross["id"],
        estado="En cultivo",
    )
    subculture = _post(
        client,
        "/api/subcultivos",
        lote_id=first_lot["id"],
        fecha="2026-08-20",
        estado="Activo",
    )

    response = client.post(
        "/api/plantas",
        json={
            "codigo": "PL-100",
            "genero_id": genero["id"],
            "especie_id": especie["id"],
            "estado": "Activa",
            "lote_origen_id": second_lot["id"],
            "subcultivo_origen_id": subculture["id"],
        },
    )
    assert response.status_code == 400
    assert "pertenece al lote" in response.json["error"]


def test_cross_accepts_external_parents_and_preserves_genealogy(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    registered_father = _plant(client, "PL-002", genero, especie)

    cross = _post(
        client,
        "/api/cruces",
        codigo=31,
        madre_tipo="externo",
        madre_externa={
            "genero": "Laelia",
            "especie": "anceps",
            "cultivar": "Veitchiana",
            "codigo": "COL-M-17",
            "procedencia": "Colección invitada",
            "descripcion": (
                "Planta vigorosa; inflorescencia arqueada de 85 cm, "
                "sépalos rosados y labelo púrpura con garganta amarilla."
            ),
        },
        padre_tipo="planta",
        planta_padre_id=registered_father["id"],
        estado="Polinizado",
    )
    assert cross["codigo"] == "CR-031"
    assert cross["planta_madre"] is None
    assert cross["madre_externa"]["especie"] == "anceps"
    assert cross["madre_resumen"]["tipo"] == "externo"
    assert cross["padre_resumen"]["codigo"] == "PL-002"

    lot = _post(
        client,
        "/api/lotes",
        codigo=31,
        cruce_id=cross["id"],
        estado="En cultivo",
    )
    descendant = _plant(
        client,
        "PL-131",
        genero,
        especie,
        lote_origen_id=lot["id"],
    )
    detail = client.get(f"/api/plantas/{descendant['id']}")
    assert detail.status_code == 200
    assert detail.json["progenitores_origen"]["madre"]["nombre"].startswith(
        "Laelia anceps"
    )
    assert detail.json["progenitores_origen"]["padre"]["codigo"] == "PL-002"

    invalid = client.post(
        "/api/cruces",
        json={
            "codigo": 32,
            "madre_tipo": "externo",
            "madre_externa": {"procedencia": "Sin etiqueta"},
            "padre_tipo": "planta",
            "planta_padre_id": registered_father["id"],
            "estado": "Planificado",
        },
    )
    assert invalid.status_code == 400
    assert "Describe el progenitor externo madre" in invalid.json["error"]


def test_cross_supports_self_pollination(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    plant = _plant(client, "PL-001", genero, especie)

    normal = client.post(
        "/api/cruces",
        json={
            "codigo": 40,
            "planta_madre_id": plant["id"],
            "planta_padre_id": plant["id"],
            "estado": "Planificado",
        },
    )
    assert normal.status_code == 400
    assert "deben ser distintas" in normal.json["error"]

    self_cross = _post(
        client,
        "/api/cruces",
        codigo=41,
        tipo_cruce="self",
        planta_madre_id=plant["id"],
        planta_padre_id=plant["id"],
        estado="Polinizado",
    )
    assert self_cross["tipo_cruce"] == "self"
    assert self_cross["planta_madre"]["codigo"] == "PL-001"
    assert self_cross["planta_padre"]["codigo"] == "PL-001"
    assert self_cross["madre_resumen"]["codigo"] == "PL-001"
    assert self_cross["padre_resumen"]["codigo"] == "PL-001"

    lot = _post(
        client,
        "/api/lotes",
        codigo=41,
        cruce_id=self_cross["id"],
        estado="En cultivo",
    )
    descendant = _plant(
        client,
        "PL-141",
        genero,
        especie,
        lote_origen_id=lot["id"],
    )
    detail = client.get(f"/api/plantas/{descendant['id']}")
    assert detail.status_code == 200
    assert detail.json["progenitores_origen"]["madre"]["codigo"] == "PL-001"
    assert detail.json["progenitores_origen"]["padre"]["codigo"] == "PL-001"


def test_catalog_suggestions_use_existing_plant_values(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    _plant(
        client,
        "PL-001",
        genero,
        especie,
        hibrido="Híbrido especial",
        cultivar="Aurora",
        ubicacion="Invernadero norte",
    )

    response = client.get("/api/catalogo/opciones")
    assert response.status_code == 200
    assert response.json["hibridos"] == ["Híbrido especial"]
    assert response.json["cultivares"] == ["Aurora"]
    assert response.json["ubicaciones"] == ["Invernadero norte"]


def test_taxonomy_can_be_managed_safely(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    other_genus = _post(client, "/api/catalogo/generos", nombre="Laelia")
    unused_species = _post(
        client,
        "/api/catalogo/especies",
        genero_id=genero["id"],
        nombre="warscewiczii",
    )

    renamed_genus = client.patch(
        f"/api/catalogo/generos/{genero['id']}",
        json={"nombre": "Cattleya sensu lato"},
    )
    assert renamed_genus.status_code == 200
    assert renamed_genus.json["nombre"] == "Cattleya sensu lato"
    assert renamed_genus.json["modificado_por"] is not None

    moved = client.patch(
        f"/api/catalogo/especies/{unused_species['id']}",
        json={"nombre": "warscewiczii", "genero_id": other_genus["id"]},
    )
    assert moved.status_code == 200
    assert moved.json["genero_id"] == other_genus["id"]

    plant = _plant(client, "PL-001", renamed_genus.json, especie)
    protected_species = client.delete(f"/api/catalogo/especies/{especie['id']}")
    assert protected_species.status_code == 409
    assert "1 plantas" in protected_species.json["error"]

    protected_move = client.patch(
        f"/api/catalogo/especies/{especie['id']}",
        json={"nombre": especie["nombre"], "genero_id": other_genus["id"]},
    )
    assert protected_move.status_code == 409
    assert "asignada a 1 plantas" in protected_move.json["error"]

    protected_genus = client.delete(
        f"/api/catalogo/generos/{renamed_genus.json['id']}"
    )
    assert protected_genus.status_code == 409
    assert "especies" in protected_genus.json["error"]

    assert plant["genero"]["nombre"] == "Cattleya sensu lato"
    assert (
        client.delete(f"/api/catalogo/especies/{unused_species['id']}").status_code
        == 204
    )
    assert client.delete(f"/api/catalogo/generos/{other_genus['id']}").status_code == 204


def test_codes_required_genus_extra_plant_fields_and_image_upload(
    authenticated_client, app, tmp_path
):
    client = authenticated_client
    app.config["UPLOAD_FOLDER"] = str(tmp_path)
    genero, especie = _catalog(client)

    next_code = client.get("/api/codigos/siguiente/plantas")
    assert next_code.status_code == 200
    assert next_code.json == {"codigo": "PL-001", "numero": 1, "prefijo": "PL"}

    plant = _post(
        client,
        "/api/plantas",
        codigo=7,
        genero_id=genero["id"],
        especie_id=especie["id"],
        hibrido="Cattleya Tropical Aurora",
        subespecie="mexicana",
        forma="alba",
        mote="madre blanca",
        colector="M. Soto",
        numero_colecta="s/n",
        estado="Activa",
    )
    assert plant["codigo"] == "PL-007"
    assert plant["genero"]["nombre"] == "Cattleya"
    assert plant["hibrido"] == "Cattleya Tropical Aurora"
    assert plant["subespecie"] == "mexicana"
    assert plant["forma"] == "alba"
    assert plant["mote"] == "madre blanca"
    assert plant["colector"] == "M. Soto"
    assert plant["numero_colecta"] == "s/n"

    missing_identity = client.post(
        "/api/plantas",
        json={
            "codigo": 8,
            "estado": "Activa",
        },
    )
    assert missing_identity.status_code == 400
    assert "género es obligatorio" in missing_identity.json["error"]

    uploaded = client.post(
        "/api/plantas/imagenes",
        data={"imagen": (BytesIO(b"fake-png"), "orquidea.png")},
        content_type="multipart/form-data",
    )
    assert uploaded.status_code == 201
    image_path = uploaded.json["imagen"]
    assert image_path.startswith("/api/archivos/plantas/")
    response = client.get(image_path)
    assert response.status_code == 200
    assert response.data == b"fake-png"


def test_update_and_safe_delete(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    mother = _plant(client, "PL-001", genero, especie)
    father = _plant(client, "PL-002", genero, especie)

    duplicate = client.patch(
        f"/api/plantas/{mother['id']}",
        json={"codigo": 2},
    )
    assert duplicate.status_code == 409
    assert duplicate.json["error"] == "Ya existe otra planta con el código PL-002."

    updated = client.patch(
        f"/api/plantas/{mother['id']}",
        json={"ubicacion": "Mesa A", "estado": "En observación"},
    )
    assert updated.status_code == 200
    assert updated.json["ubicacion"] == "Mesa A"

    cross = _post(
        client,
        "/api/cruces",
        codigo="CR-001",
        planta_madre_id=mother["id"],
        planta_padre_id=father["id"],
        estado="Planificado",
    )
    protected = client.delete(f"/api/plantas/{mother['id']}")
    assert protected.status_code == 409
    assert "participa en cruces" in protected.json["error"]

    assert client.delete(f"/api/cruces/{cross['id']}").status_code == 204
    assert client.delete(f"/api/plantas/{mother['id']}").status_code == 204


def test_audit_log_records_create_update_and_delete(authenticated_client):
    client = authenticated_client
    genero, especie = _catalog(client)
    plant = _plant(client, "PL-001", genero, especie)

    updated = client.patch(
        f"/api/plantas/{plant['id']}",
        json={"ubicacion": "Mesa norte"},
    )
    assert updated.status_code == 200
    deleted = client.delete(f"/api/plantas/{plant['id']}")
    assert deleted.status_code == 204

    response = client.get("/api/bitacora?entidad=plantas")
    assert response.status_code == 200
    events = response.json["items"]
    assert [event["accion"] for event in events] == [
        "ELIMINAR",
        "MODIFICAR",
        "CREAR",
    ]
    assert events[0]["registro"] == "PL-001"
    assert events[0]["cambios"]["codigo"]["anterior"] == "PL-001"
    assert events[1]["cambios"]["ubicacion"] == {
        "anterior": None,
        "nuevo": "Mesa norte",
    }
    assert "password_hash" not in str(events)
    assert events[1]["usuario"]["correo"] == "admin@orquideario.test"
    assert events[0]["fecha"].endswith("Z")
from io import BytesIO
