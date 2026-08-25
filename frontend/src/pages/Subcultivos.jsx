import { useEffect, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Field, Loading, Modal, Notice, PageHeader,
  Pagination, Search, StatusPill,
} from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { DetailGrid, DetailSection } from "./Plantas";

const empty = {
  lote_id: "", numero_subcultivo: "", fecha: "", medio_cultivo: "",
  etapa: "", cantidad_transferida: "", cantidad_descartada: "",
  numero_frascos: "", responsable: "", estado: "Activo", observaciones: "",
};

export function Subcultivos() {
  const { canEdit } = useAuth();
  const [data, setData] = useState(null);
  const [lots, setLots] = useState([]);
  const [options, setOptions] = useState({});
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [editor, setEditor] = useState(null);
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const [items, lotData, optionData] = await Promise.all([
        api.get(`/api/subcultivos?page=${page}&q=${encodeURIComponent(query)}`),
        api.get("/api/lotes?per_page=100"),
        api.get("/api/catalogo/opciones"),
      ]);
      setData(items); setLots(lotData.items); setOptions(optionData);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { const timer = setTimeout(load, 220); return () => clearTimeout(timer); }, [page, query]);

  function openEdit(item) {
    setDetail(null);
    setForm({
      ...empty, ...item,
      cantidad_transferida: item.cantidad_transferida ?? "",
      cantidad_descartada: item.cantidad_descartada ?? "",
      numero_frascos: item.numero_frascos ?? "",
    });
    setEditor(item.id);
  }
  async function openDetail(id) {
    try { setDetail(await api.get(`/api/subcultivos/${id}`)); }
    catch (err) { setError(err.message); }
  }
  async function submit(event) {
    event.preventDefault();
    const number = (value) => value === "" ? null : Number(value);
    const payload = {
      ...form, lote_id: Number(form.lote_id),
      numero_subcultivo: number(form.numero_subcultivo),
      cantidad_transferida: number(form.cantidad_transferida),
      cantidad_descartada: number(form.cantidad_descartada),
      numero_frascos: number(form.numero_frascos),
    };
    try {
      if (editor === "create") await api.post("/api/subcultivos", payload);
      else await api.patch(`/api/subcultivos/${editor}`, payload);
      setEditor(null); load();
    } catch (err) { setError(err.message); }
  }
  async function remove(item) {
    if (!window.confirm(`¿Eliminar permanentemente el subcultivo S-${String(item.numero_subcultivo).padStart(3, "0")}?`)) return;
    try { await api.delete(`/api/subcultivos/${item.id}`); setDetail(null); load(); }
    catch (err) { setError(err.message); }
  }

  return (
    <>
      <PageHeader eyebrow="Historial in vitro" title="Subcultivos" description="Transferencias, divisiones y cambios de medio conservados en orden cronológico." action={canEdit && <Button icon="plus" onClick={() => { setForm(empty); setEditor("create"); }}>Nuevo subcultivo</Button>} />
      <Notice>{error}</Notice>
      <div className="toolbar"><Search value={query} onChange={(value) => { setQuery(value); setPage(1); }} placeholder="Medio, etapa o responsable…" /><span className="result-count">{data?.total || 0} subcultivos</span></div>
      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="subculture-grid">
            {data.items.map((item) => (
              <article className="subculture-card clickable-row" key={item.id} onClick={() => openDetail(item.id)}>
                <span className="subculture-card__number">S-{String(item.numero_subcultivo).padStart(3, "0")}</span>
                <div><p className="eyebrow">{lots.find((lot) => lot.id === item.lote_id)?.codigo || `Lote #${item.lote_id}`}</p><h2>{item.etapa || "Subcultivo"}</h2><span>{item.fecha} · {item.medio_cultivo || "Medio no indicado"}</span></div>
                <div className="subculture-card__meta"><StatusPill>{item.estado}</StatusPill><span>{item.numero_frascos ?? "—"} frascos</span></div>
              </article>
            ))}
          </div><Pagination data={data} onPage={setPage} />
        </>
      ) : <EmptyState title="No hay subcultivos" description="Documenta la primera transferencia de un lote en cultivo." />}

      {editor && <Modal eyebrow={editor === "create" ? "Nuevo registro" : "Modificar registro"} title={editor === "create" ? "Registrar subcultivo" : `Editar S-${String(form.numero_subcultivo).padStart(3, "0")}`} description="El número puede asignarse automáticamente dentro del lote." onClose={() => setEditor(null)}>
        <form className="form-grid" onSubmit={submit}>
          <Field label="Lote"><select required value={form.lote_id} onChange={(e) => setForm({ ...form, lote_id: e.target.value })}><option value="">Selecciona</option>{lots.map((item) => <option key={item.id} value={item.id}>{item.codigo}</option>)}</select></Field>
          <Field label="Código" hint="Opcional; se asigna en secuencia dentro del lote"><div className="prefixed-input"><span>S-</span><input min="1" type="number" value={form.numero_subcultivo ?? ""} onChange={(e) => setForm({ ...form, numero_subcultivo: e.target.value })} placeholder="Automático" /></div></Field>
          <Field label="Fecha"><input required type="date" value={form.fecha || ""} onChange={(e) => setForm({ ...form, fecha: e.target.value })} /></Field>
          <Field label="Estado"><select value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>{options.estados_subcultivo?.map((item) => <option key={item}>{item}</option>)}</select></Field>
          <Field label="Medio de cultivo"><input list="medios" value={form.medio_cultivo || ""} onChange={(e) => setForm({ ...form, medio_cultivo: e.target.value })} /><datalist id="medios">{options.medios_cultivo?.map((item) => <option key={item} value={item} />)}</datalist></Field>
          <Field label="Etapa"><input list="etapas-sub" value={form.etapa || ""} onChange={(e) => setForm({ ...form, etapa: e.target.value })} /><datalist id="etapas-sub">{options.etapas_subcultivo?.map((item) => <option key={item} value={item} />)}</datalist></Field>
          <Field label="Cantidad transferida"><input min="0" type="number" value={form.cantidad_transferida} onChange={(e) => setForm({ ...form, cantidad_transferida: e.target.value })} /></Field>
          <Field label="Cantidad descartada"><input min="0" type="number" value={form.cantidad_descartada} onChange={(e) => setForm({ ...form, cantidad_descartada: e.target.value })} /></Field>
          <Field label="Cantidad de frascos"><input min="0" type="number" value={form.numero_frascos} onChange={(e) => setForm({ ...form, numero_frascos: e.target.value })} /></Field>
          <Field label="Responsable"><input list="responsables" value={form.responsable || ""} onChange={(e) => setForm({ ...form, responsable: e.target.value })} /><datalist id="responsables">{options.responsables?.map((item) => <option key={item} value={item} />)}</datalist></Field>
          <Field label="Observaciones" className="field--full"><textarea rows="3" value={form.observaciones || ""} onChange={(e) => setForm({ ...form, observaciones: e.target.value })} /></Field>
          <div className="form-actions field--full"><Button type="button" variant="quiet" onClick={() => setEditor(null)}>Cancelar</Button><Button type="submit">Guardar subcultivo</Button></div>
        </form>
      </Modal>}

      {detail && <Modal eyebrow="Detalle de subcultivo" title={`S-${String(detail.numero_subcultivo).padStart(3, "0")}`} description={`Pertenece al lote ${detail.lote?.codigo || detail.lote_id}`} onClose={() => setDetail(null)}>
        <div className="detail-body">
          <DetailGrid items={[["Lote", detail.lote?.codigo || "—"], ["Fecha", detail.fecha], ["Medio de cultivo", detail.medio_cultivo || "—"], ["Etapa", detail.etapa || "—"], ["Cantidad transferida", detail.cantidad_transferida ?? "—"], ["Cantidad descartada", detail.cantidad_descartada ?? "—"], ["Cantidad de frascos", detail.numero_frascos ?? "—"], ["Responsable", detail.responsable || "—"], ["Estado", detail.estado]]} />
          {detail.observaciones && <DetailSection title="Observaciones"><p>{detail.observaciones}</p></DetailSection>}
          {canEdit && <div className="detail-actions"><Button variant="danger" onClick={() => remove(detail)}>Eliminar</Button><Button onClick={() => openEdit(detail)}>Modificar subcultivo</Button></div>}
        </div>
      </Modal>}
    </>
  );
}
