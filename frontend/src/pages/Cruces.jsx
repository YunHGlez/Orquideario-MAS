import { useEffect, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Field, Loading, Modal, Notice, PageHeader,
  Pagination, Search, StatusPill,
} from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { DetailGrid, DetailSection } from "./Plantas";

const emptyExternal = {
  genero: "", especie: "", hibrido: "", cultivar: "",
  codigo: "", procedencia: "", descripcion: "",
};

const empty = {
  codigo: "",
  tipo_cruce: "normal",
  madre_tipo: "planta",
  planta_madre_id: "",
  madre_externa: { ...emptyExternal },
  padre_tipo: "planta",
  planta_padre_id: "",
  padre_externo: { ...emptyExternal },
  fecha_polinizacion: "",
  fecha_cosecha_capsula: "",
  estado: "Planificado",
  observaciones: "",
};

function plantName(plant) {
  if (!plant) return "—";
  return `${plant.codigo} · ${plant.genero?.nombre || plant.hibrido || "Sin género"} ${plant.especie?.nombre || ""}`.trim();
}

function externalName(external) {
  if (!external) return "Progenitor externo sin descripción";
  const botanical = [
    external.genero,
    external.especie,
    external.hibrido,
    external.cultivar,
  ].filter(Boolean).join(" ");
  return botanical || external.descripcion || "Progenitor externo";
}

function parentName(cross, role) {
  if (cross.tipo_cruce === "self") return plantName(cross.planta_madre);
  const plant = role === "madre" ? cross.planta_madre : cross.planta_padre;
  const external = role === "madre" ? cross.madre_externa : cross.padre_externo;
  return plant ? plantName(plant) : externalName(external);
}

function parentKind(cross, role) {
  if (cross.tipo_cruce === "self") return "Autopolinización";
  return (role === "madre" ? cross.planta_madre : cross.planta_padre)
    ? "Planta registrada"
    : "Progenitor externo";
}

export function Cruces() {
  const { canEdit } = useAuth();
  const [data, setData] = useState(null);
  const [plants, setPlants] = useState([]);
  const [states, setStates] = useState([]);
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [editor, setEditor] = useState(null);
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function openCreate() {
    try {
      const next = await api.get("/api/codigos/siguiente/cruces");
      setForm({ ...empty, codigo: String(next.numero), madre_externa: { ...emptyExternal }, padre_externo: { ...emptyExternal } });
    } catch (err) {
      setError(err.message);
      setForm({ ...empty, madre_externa: { ...emptyExternal }, padre_externo: { ...emptyExternal } });
    }
    setEditor("create");
  }

  async function load() {
    setLoading(true);
    try {
      const [items, plantData, options] = await Promise.all([
        api.get(`/api/cruces?page=${page}&q=${encodeURIComponent(query)}`),
        api.get("/api/plantas?per_page=100"),
        api.get("/api/catalogo/opciones"),
      ]);
      setData(items);
      setPlants(plantData.items);
      setStates(options.estados_cruce);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = setTimeout(load, 220);
    return () => clearTimeout(timer);
  }, [page, query]);

  function openEdit(item) {
    setDetail(null);
    setForm({
      ...empty,
      ...item,
      codigo: item.codigo.replace(/^CR-/, ""),
      madre_tipo: item.planta_madre ? "planta" : "externo",
      planta_madre_id: item.planta_madre?.id || "",
      madre_externa: { ...emptyExternal, ...(item.madre_externa || {}) },
      padre_tipo: item.planta_padre ? "planta" : "externo",
      planta_padre_id: item.planta_padre?.id || "",
      padre_externo: { ...emptyExternal, ...(item.padre_externo || {}) },
    });
    setEditor(item.id);
  }

  async function openDetail(id) {
    try {
      setDetail(await api.get(`/api/cruces/${id}`));
    } catch (err) {
      setError(err.message);
    }
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    const payload = {
      ...form,
      madre_tipo: form.tipo_cruce === "self" ? "planta" : form.madre_tipo,
      padre_tipo: form.tipo_cruce === "self" ? "planta" : form.padre_tipo,
      planta_madre_id: form.tipo_cruce === "self"
        ? Number(form.planta_madre_id)
        : form.madre_tipo === "planta"
        ? Number(form.planta_madre_id)
        : null,
      planta_padre_id: form.tipo_cruce === "self"
        ? Number(form.planta_madre_id)
        : form.padre_tipo === "planta"
        ? Number(form.planta_padre_id)
        : null,
    };
    try {
      if (editor === "create") await api.post("/api/cruces", payload);
      else await api.patch(`/api/cruces/${editor}`, payload);
      setEditor(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(item) {
    if (!window.confirm(`¿Eliminar permanentemente el cruce ${item.codigo}?`)) return;
    try {
      await api.delete(`/api/cruces/${item.id}`);
      setDetail(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Genealogía"
        title="Cruces"
        description="Polinizaciones con plantas de la colección o progenitores externos documentados."
        action={canEdit && <Button icon="plus" onClick={openCreate}>Nuevo cruce</Button>}
      />
      <Notice>{error}</Notice>
      <div className="toolbar">
        <Search value={query} onChange={(value) => { setQuery(value); setPage(1); }} placeholder="Código o progenitor externo…" />
        <span className="result-count">{data?.total || 0} cruces</span>
      </div>
      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="cross-grid">
            {data.items.map((item) => (
              <article className="cross-card clickable-row" key={item.id} onClick={() => openDetail(item.id)}>
                <header><span className="record-code">{item.codigo}</span><StatusPill>{item.estado}</StatusPill></header>
                <div className="cross-card__parents">
                  <div>
                    <span>{item.tipo_cruce === "self" ? "Planta" : "Madre"} · {parentKind(item, "madre")}</span>
                    <strong>{parentName(item, "madre")}</strong>
                  </div>
                  <span className="cross-symbol">{item.tipo_cruce === "self" ? "self" : "×"}</span>
                  <div>
                    <span>{item.tipo_cruce === "self" ? "Resultado" : "Padre"} · {parentKind(item, "padre")}</span>
                    <strong>{item.tipo_cruce === "self" ? "Autopolinización" : parentName(item, "padre")}</strong>
                  </div>
                </div>
                <p>Polinización: {item.fecha_polinizacion || "Sin fecha"}</p>
              </article>
            ))}
          </div>
          <Pagination data={data} onPage={setPage} />
        </>
      ) : (
        <EmptyState title="No hay cruces registrados" description="Documenta un cruce con plantas registradas o progenitores externos." />
      )}

      {editor && (
        <Modal
          eyebrow={editor === "create" ? "Nuevo registro" : "Modificar registro"}
          title={editor === "create" ? "Documentar cruce" : `Editar CR-${String(form.codigo).padStart(3, "0")}`}
          description="Cada progenitor puede ser una planta registrada o una referencia externa."
          onClose={() => setEditor(null)}
        >
          <Notice>{error}</Notice>
          <form className="form-grid cross-form" onSubmit={submit}>
            <Field label="Código" hint="Se guarda con el prefijo CR">
              <div className="prefixed-input"><span>CR-</span><input required min="1" type="number" value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} placeholder="1" /></div>
            </Field>
            <Field label="Estado">
              <select value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>{states.map((item) => <option key={item}>{item}</option>)}</select>
            </Field>
            <Field label="Tipo de cruce">
              <select value={form.tipo_cruce || "normal"} onChange={(e) => setForm({ ...form, tipo_cruce: e.target.value })}>
                <option value="normal">Cruce normal</option>
                <option value="self">Self / autopolinización</option>
              </select>
            </Field>

            {form.tipo_cruce === "self" ? (
              <Field label="Planta autopolinada" className="field--full">
                <select required value={form.planta_madre_id} onChange={(e) => setForm({ ...form, planta_madre_id: e.target.value, planta_padre_id: e.target.value })}>
                  <option value="">Selecciona una planta</option>
                  {plants.map((item) => <option key={item.id} value={item.id}>{plantName(item)}</option>)}
                </select>
              </Field>
            ) : (
              <>
                <ParentEditor role="madre" form={form} setForm={setForm} plants={plants} />
                <ParentEditor role="padre" form={form} setForm={setForm} plants={plants} />
              </>
            )}

            <Field label="Fecha de polinización"><input type="date" value={form.fecha_polinizacion || ""} onChange={(e) => setForm({ ...form, fecha_polinizacion: e.target.value })} /></Field>
            <Field label="Cosecha de cápsula"><input type="date" value={form.fecha_cosecha_capsula || ""} onChange={(e) => setForm({ ...form, fecha_cosecha_capsula: e.target.value })} /></Field>
            <Field label="Observaciones" className="field--full"><textarea rows="3" value={form.observaciones || ""} onChange={(e) => setForm({ ...form, observaciones: e.target.value })} /></Field>
            <div className="form-actions field--full"><Button type="button" variant="quiet" onClick={() => setEditor(null)}>Cancelar</Button><Button type="submit">Guardar cruce</Button></div>
          </form>
        </Modal>
      )}

      {detail && (
        <Modal eyebrow="Detalle de cruce" title={detail.codigo} description="Polinización y lotes generados" onClose={() => setDetail(null)}>
          <div className="detail-body">
            <DetailGrid items={[
              ["Tipo de cruce", detail.tipo_cruce === "self" ? "Self / autopolinización" : "Cruce normal"],
              ["Madre", parentName(detail, "madre")],
              ["Tipo de madre", parentKind(detail, "madre")],
              ["Padre", parentName(detail, "padre")],
              ["Tipo de padre", parentKind(detail, "padre")],
              ["Polinización", detail.fecha_polinizacion || "—"],
              ["Cosecha de cápsula", detail.fecha_cosecha_capsula || "—"],
              ["Estado", detail.estado],
            ]} />
            {detail.tipo_cruce !== "self" && !detail.planta_madre && <ExternalDetail title="Datos de la madre externa" data={detail.madre_externa} />}
            {detail.tipo_cruce !== "self" && !detail.planta_padre && <ExternalDetail title="Datos del padre externo" data={detail.padre_externo} />}
            {detail.observaciones && <DetailSection title="Observaciones"><p>{detail.observaciones}</p></DetailSection>}
            <DetailSection title="Lotes generados">
              {detail.lotes?.length ? <div className="relation-list">{detail.lotes.map((item) => <div key={item.id}><strong>{item.codigo}</strong><StatusPill>{item.estado}</StatusPill></div>)}</div> : <p className="muted">Este cruce aún no ha generado lotes.</p>}
            </DetailSection>
            {canEdit && <div className="detail-actions"><Button variant="danger" onClick={() => remove(detail)}>Eliminar</Button><Button onClick={() => openEdit(detail)}>Modificar cruce</Button></div>}
          </div>
        </Modal>
      )}
    </>
  );
}

function ParentEditor({ role, form, setForm, plants }) {
  const isMother = role === "madre";
  const label = isMother ? "Planta madre" : "Planta padre";
  const typeField = isMother ? "madre_tipo" : "padre_tipo";
  const idField = isMother ? "planta_madre_id" : "planta_padre_id";
  const externalField = isMother ? "madre_externa" : "padre_externo";
  const external = form[externalField];

  function setExternal(field, value) {
    setForm({
      ...form,
      [externalField]: { ...external, [field]: value },
    });
  }

  return (
    <fieldset className="parent-editor field--full">
      <legend>{isMother ? "Progenitor madre" : "Progenitor padre"}</legend>
      <div className="parent-type">
        <label><input type="radio" checked={form[typeField] === "planta"} onChange={() => setForm({ ...form, [typeField]: "planta" })} /> Planta registrada</label>
        <label><input type="radio" checked={form[typeField] === "externo"} onChange={() => setForm({ ...form, [typeField]: "externo" })} /> Progenitor externo</label>
      </div>
      {form[typeField] === "planta" ? (
        <Field label={label}>
          <select required value={form[idField]} onChange={(e) => setForm({ ...form, [idField]: e.target.value })}>
            <option value="">Selecciona una planta</option>
            {plants.map((item) => <option key={item.id} value={item.id}>{plantName(item)}</option>)}
          </select>
        </Field>
      ) : (
        <div className="external-parent-grid">
          <Field label="Género"><input value={external.genero} onChange={(e) => setExternal("genero", e.target.value)} /></Field>
          <Field label="Especie"><input value={external.especie} onChange={(e) => setExternal("especie", e.target.value)} /></Field>
          <Field label="Nombre híbrido"><input value={external.hibrido} onChange={(e) => setExternal("hibrido", e.target.value)} /></Field>
          <Field label="Cultivar"><input value={external.cultivar} onChange={(e) => setExternal("cultivar", e.target.value)} /></Field>
          <Field label="Código o etiqueta externa"><input value={external.codigo} onChange={(e) => setExternal("codigo", e.target.value)} /></Field>
          <Field label="Procedencia o propietario"><input value={external.procedencia} onChange={(e) => setExternal("procedencia", e.target.value)} /></Field>
          <Field label="Descripción botánica" hint="Rasgos, identificación incierta u otra información disponible" className="field--full"><textarea rows="3" value={external.descripcion} onChange={(e) => setExternal("descripcion", e.target.value)} /></Field>
        </div>
      )}
    </fieldset>
  );
}

function ExternalDetail({ title, data }) {
  return (
    <DetailSection title={title}>
      <DetailGrid items={[
        ["Género", data?.genero || "—"],
        ["Especie", data?.especie || "—"],
        ["Híbrido", data?.hibrido || "—"],
        ["Cultivar", data?.cultivar || "—"],
        ["Código externo", data?.codigo || "—"],
        ["Procedencia", data?.procedencia || "—"],
      ]} />
      {data?.descripcion && <p>{data.descripcion}</p>}
    </DetailSection>
  );
}
