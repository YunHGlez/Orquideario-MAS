import { useEffect, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Field, Loading, Modal, Notice, PageHeader,
  Pagination, Search, StatusPill,
} from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { DetailGrid, DetailSection } from "./Plantas";

const empty = {
  codigo: "", planta_madre_id: "", planta_padre_id: "",
  fecha_polinizacion: "", fecha_cosecha_capsula: "",
  estado: "Planificado", observaciones: "",
};

function plantName(plant) {
  if (!plant) return "—";
  return `${plant.codigo} · ${plant.genero?.nombre || plant.hibrido || "Sin género"} ${plant.especie?.nombre || ""}`;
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
      setForm({ ...empty, codigo: String(next.numero) });
    } catch (err) {
      setError(err.message);
      setForm(empty);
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
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { const timer = setTimeout(load, 220); return () => clearTimeout(timer); }, [page, query]);

  function openEdit(item) {
    setDetail(null);
    setForm({
      ...empty, ...item,
      codigo: item.codigo.replace(/^CR-/, ""),
      planta_madre_id: item.planta_madre.id,
      planta_padre_id: item.planta_padre.id,
    });
    setEditor(item.id);
  }

  async function openDetail(id) {
    try { setDetail(await api.get(`/api/cruces/${id}`)); }
    catch (err) { setError(err.message); }
  }

  async function submit(event) {
    event.preventDefault();
    const payload = {
      ...form,
      planta_madre_id: Number(form.planta_madre_id),
      planta_padre_id: Number(form.planta_padre_id),
    };
    try {
      if (editor === "create") await api.post("/api/cruces", payload);
      else await api.patch(`/api/cruces/${editor}`, payload);
      setEditor(null); load();
    } catch (err) { setError(err.message); }
  }

  async function remove(item) {
    if (!window.confirm(`¿Eliminar permanentemente el cruce ${item.codigo}?`)) return;
    try { await api.delete(`/api/cruces/${item.id}`); setDetail(null); load(); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow="Genealogía" title="Cruces" description="Eventos de polinización donde plantas existentes desempeñan los roles de madre y padre." action={canEdit && <Button icon="plus" onClick={openCreate}>Nuevo cruce</Button>} />
      <Notice>{error}</Notice>
      <div className="toolbar"><Search value={query} onChange={(value) => { setQuery(value); setPage(1); }} placeholder="Buscar por código…" /><span className="result-count">{data?.total || 0} cruces</span></div>
      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="cross-grid">
            {data.items.map((item) => (
              <article className="cross-card clickable-row" key={item.id} onClick={() => openDetail(item.id)}>
                <header><span className="record-code">{item.codigo}</span><StatusPill>{item.estado}</StatusPill></header>
                <div className="cross-card__parents">
                  <div><span>Planta madre</span><strong>{plantName(item.planta_madre)}</strong></div>
                  <span className="cross-symbol">×</span>
                  <div><span>Planta padre</span><strong>{plantName(item.planta_padre)}</strong></div>
                </div>
                <p>Polinización: {item.fecha_polinizacion || "Sin fecha"}</p>
              </article>
            ))}
          </div>
          <Pagination data={data} onPage={setPage} />
        </>
      ) : <EmptyState title="No hay cruces registrados" description="Registra dos plantas antes de documentar una polinización." />}

      {editor && <Modal eyebrow={editor === "create" ? "Nuevo registro" : "Modificar registro"} title={editor === "create" ? "Documentar cruce" : `Editar ${form.codigo}`} description="Una misma planta puede participar en varios cruces y roles." onClose={() => setEditor(null)}>
        <Notice>{error}</Notice>
        <form className="form-grid" onSubmit={submit}>
          <Field label="Código" hint="Se guarda con el prefijo CR"><div className="prefixed-input"><span>CR-</span><input required min="1" type="number" value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} placeholder="1" /></div></Field>
          <Field label="Estado"><select value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>{states.map((item) => <option key={item}>{item}</option>)}</select></Field>
          <Field label="Planta madre"><select required value={form.planta_madre_id} onChange={(e) => setForm({ ...form, planta_madre_id: e.target.value })}><option value="">Selecciona</option>{plants.map((item) => <option key={item.id} value={item.id}>{plantName(item)}</option>)}</select></Field>
          <Field label="Planta padre"><select required value={form.planta_padre_id} onChange={(e) => setForm({ ...form, planta_padre_id: e.target.value })}><option value="">Selecciona</option>{plants.map((item) => <option key={item.id} value={item.id}>{plantName(item)}</option>)}</select></Field>
          <Field label="Fecha de polinización"><input type="date" value={form.fecha_polinizacion || ""} onChange={(e) => setForm({ ...form, fecha_polinizacion: e.target.value })} /></Field>
          <Field label="Cosecha de cápsula"><input type="date" value={form.fecha_cosecha_capsula || ""} onChange={(e) => setForm({ ...form, fecha_cosecha_capsula: e.target.value })} /></Field>
          <Field label="Observaciones" className="field--full"><textarea rows="3" value={form.observaciones || ""} onChange={(e) => setForm({ ...form, observaciones: e.target.value })} /></Field>
          <div className="form-actions field--full"><Button type="button" variant="quiet" onClick={() => setEditor(null)}>Cancelar</Button><Button type="submit">Guardar cruce</Button></div>
        </form>
      </Modal>}

      {detail && <Modal eyebrow="Detalle de cruce" title={detail.codigo} description="Polinización y lotes generados" onClose={() => setDetail(null)}>
        <div className="detail-body">
          <DetailGrid items={[["Planta madre", plantName(detail.planta_madre)], ["Planta padre", plantName(detail.planta_padre)], ["Polinización", detail.fecha_polinizacion || "—"], ["Cosecha de cápsula", detail.fecha_cosecha_capsula || "—"], ["Estado", detail.estado]]} />
          {detail.observaciones && <DetailSection title="Observaciones"><p>{detail.observaciones}</p></DetailSection>}
          <DetailSection title="Lotes generados">{detail.lotes?.length ? <div className="relation-list">{detail.lotes.map((item) => <div key={item.id}><strong>{item.codigo}</strong><StatusPill>{item.estado}</StatusPill></div>)}</div> : <p className="muted">Este cruce aún no ha generado lotes.</p>}</DetailSection>
          {canEdit && <div className="detail-actions"><Button variant="danger" onClick={() => remove(detail)}>Eliminar</Button><Button onClick={() => openEdit(detail)}>Modificar cruce</Button></div>}
        </div>
      </Modal>}
    </>
  );
}
