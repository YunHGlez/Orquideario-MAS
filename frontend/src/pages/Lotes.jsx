import { useEffect, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Field, Loading, Modal, Notice, PageHeader,
  Pagination, Search, StatusPill,
} from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { DetailGrid, DetailSection } from "./Plantas";

const empty = {
  codigo: "", cruce_id: "", fecha_siembra: "", cantidad_inicial: "",
  cantidad_actual: "", etapa_actual: "Siembra", estado: "Planificado",
  ubicacion: "", observaciones: "",
};

export function Lotes() {
  const { canEdit } = useAuth();
  const [data, setData] = useState(null);
  const [crosses, setCrosses] = useState([]);
  const [options, setOptions] = useState({});
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [editor, setEditor] = useState(null);
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function openCreate() {
    try {
      const next = await api.get("/api/codigos/siguiente/lotes");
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
      const [items, crossData, optionData] = await Promise.all([
        api.get(`/api/lotes?page=${page}&q=${encodeURIComponent(query)}`),
        api.get("/api/cruces?per_page=100"),
        api.get("/api/catalogo/opciones"),
      ]);
      setData(items); setCrosses(crossData.items); setOptions(optionData);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { const timer = setTimeout(load, 220); return () => clearTimeout(timer); }, [page, query]);

  function openEdit(item) {
    setDetail(null);
    setForm({
      ...empty, ...item,
      codigo: item.codigo.replace(/^LT-/, ""),
      cantidad_inicial: item.cantidad_inicial ?? "",
      cantidad_actual: item.cantidad_actual ?? "",
    });
    setEditor(item.id);
  }
  async function openDetail(id) {
    try { setDetail(await api.get(`/api/lotes/${id}`)); }
    catch (err) { setError(err.message); }
  }
  async function submit(event) {
    event.preventDefault();
    const payload = {
      ...form,
      cruce_id: Number(form.cruce_id),
      cantidad_inicial: form.cantidad_inicial === "" ? null : Number(form.cantidad_inicial),
      cantidad_actual: form.cantidad_actual === "" ? null : Number(form.cantidad_actual),
    };
    try {
      if (editor === "create") await api.post("/api/lotes", payload);
      else await api.patch(`/api/lotes/${editor}`, payload);
      setEditor(null); load();
    } catch (err) { setError(err.message); }
  }
  async function remove(item) {
    if (!window.confirm(`¿Eliminar permanentemente el lote ${item.codigo}?`)) return;
    try { await api.delete(`/api/lotes/${item.id}`); setDetail(null); load(); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow="Producción in vitro" title="Lotes" description="Grupos de material vegetal provenientes de un cruce y manejados como una unidad." action={canEdit && <Button icon="plus" onClick={openCreate}>Nuevo lote</Button>} />
      <Notice>{error}</Notice>
      <div className="toolbar"><Search value={query} onChange={(value) => { setQuery(value); setPage(1); }} placeholder="Código o ubicación…" /><span className="result-count">{data?.total || 0} lotes</span></div>
      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="lot-grid">
            {data.items.map((item) => (
              <article className="lot-card clickable-row" key={item.id} onClick={() => openDetail(item.id)}>
                <header><span className="lot-card__seed">LT</span><StatusPill>{item.estado}</StatusPill></header>
                <p className="eyebrow">Lote de cultivo</p><h2>{item.codigo}</h2>
                <dl>
                  <div><dt>Cruce</dt><dd>{crosses.find((c) => c.id === item.cruce_id)?.codigo || `#${item.cruce_id}`}</dd></div>
                  <div><dt>Etapa</dt><dd>{item.etapa_actual || "—"}</dd></div>
                  <div><dt>Cantidad actual</dt><dd>{item.cantidad_actual ?? "—"}</dd></div>
                  <div><dt>Ubicación</dt><dd>{item.ubicacion || "—"}</dd></div>
                </dl>
              </article>
            ))}
          </div><Pagination data={data} onPage={setPage} />
        </>
      ) : <EmptyState title="No hay lotes" description="Registra el primer lote generado por un cruce." />}

      {editor && <Modal eyebrow={editor === "create" ? "Nuevo registro" : "Modificar registro"} title={editor === "create" ? "Registrar lote" : `Editar ${form.codigo}`} description="Los cambios de medio posteriores se documentarán como subcultivos." onClose={() => setEditor(null)}>
        <Notice>{error}</Notice>
        <form className="form-grid" onSubmit={submit}>
          <Field label="Código" hint="Se guarda con el prefijo LT"><div className="prefixed-input"><span>LT-</span><input required min="1" type="number" value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} placeholder="1" /></div></Field>
          <Field label="Cruce de origen"><select required value={form.cruce_id} onChange={(e) => setForm({ ...form, cruce_id: e.target.value })}><option value="">Selecciona</option>{crosses.map((item) => <option key={item.id} value={item.id}>{item.codigo}</option>)}</select></Field>
          <Field label="Fecha de siembra"><input type="date" value={form.fecha_siembra || ""} onChange={(e) => setForm({ ...form, fecha_siembra: e.target.value })} /></Field>
          <Field label="Estado"><select value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>{options.estados_lote?.map((item) => <option key={item}>{item}</option>)}</select></Field>
          <Field label="Cantidad inicial"><input min="0" type="number" value={form.cantidad_inicial} onChange={(e) => setForm({ ...form, cantidad_inicial: e.target.value })} /></Field>
          <Field label="Cantidad actual"><input min="0" type="number" value={form.cantidad_actual} onChange={(e) => setForm({ ...form, cantidad_actual: e.target.value })} /></Field>
          <Field label="Etapa actual"><input list="etapas" value={form.etapa_actual || ""} onChange={(e) => setForm({ ...form, etapa_actual: e.target.value })} /><datalist id="etapas">{options.etapas?.map((item) => <option key={item} value={item} />)}</datalist></Field>
          <Field label="Ubicación"><input value={form.ubicacion || ""} onChange={(e) => setForm({ ...form, ubicacion: e.target.value })} /></Field>
          <Field label="Observaciones" className="field--full"><textarea rows="3" value={form.observaciones || ""} onChange={(e) => setForm({ ...form, observaciones: e.target.value })} /></Field>
          <div className="form-actions field--full"><Button type="button" variant="quiet" onClick={() => setEditor(null)}>Cancelar</Button><Button type="submit">Guardar lote</Button></div>
        </form>
      </Modal>}

      {detail && <Modal eyebrow="Detalle de lote" title={detail.codigo} description="Origen, plantas individualizadas e historial in vitro" onClose={() => setDetail(null)}>
        <div className="detail-body">
          <DetailGrid items={[["Cruce de origen", detail.cruce?.codigo || "—"], ["Fecha de siembra", detail.fecha_siembra || "—"], ["Cantidad inicial", detail.cantidad_inicial ?? "—"], ["Cantidad actual", detail.cantidad_actual ?? "—"], ["Etapa actual", detail.etapa_actual || "—"], ["Estado", detail.estado], ["Ubicación", detail.ubicacion || "—"]]} />
          <DetailSection title="Plantas individualizadas">{detail.plantas?.length ? <div className="relation-list">{detail.plantas.map((item) => <div key={item.id}><strong>{item.codigo}</strong><StatusPill>{item.estado}</StatusPill></div>)}</div> : <p className="muted">Todavía no se han individualizado plantas.</p>}</DetailSection>
          <DetailSection title="Historial de subcultivos">{detail.subcultivos?.length ? <div className="timeline">{detail.subcultivos.map((item) => <div key={item.id}><span>{item.numero_subcultivo}</span><div><strong>{item.fecha} · {item.etapa || "Sin etapa"}</strong><p>{item.medio_cultivo || "Medio no indicado"} · {item.numero_frascos ?? "—"} frascos</p></div></div>)}</div> : <p className="muted">Aún no hay transferencias documentadas.</p>}</DetailSection>
          {canEdit && <div className="detail-actions"><Button variant="danger" onClick={() => remove(detail)}>Eliminar</Button><Button onClick={() => openEdit(detail)}>Modificar lote</Button></div>}
        </div>
      </Modal>}
    </>
  );
}
