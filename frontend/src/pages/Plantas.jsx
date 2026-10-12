import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Field, Loading, Modal, Notice, PageHeader,
  Pagination, Search, StatusPill,
} from "../components/UI";
import { useAuth } from "../context/AuthContext";

const empty = {
  codigo: "", genero_id: "", especie_id: "", hibrido: "", cultivar: "",
  subespecie: "", forma: "", mote: "", colector: "", numero_colecta: "",
  fecha_ingreso: "", lote_origen_id: "",
  subcultivo_origen_id: "",
  estado: "Activa", ubicacion: "", observaciones: "", imagen: "",
};

function parentLabel(parent) {
  return parent?.codigo || parent?.nombre || "No especificado";
}

export function Plantas() {
  const { canEdit } = useAuth();
  const [data, setData] = useState(null);
  const [catalog, setCatalog] = useState({ generos: [], especies: [], lotes: [], subcultivos: [], options: {} });
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [editor, setEditor] = useState(null);
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [imageFile, setImageFile] = useState(null);
  const [taxonomyOpen, setTaxonomyOpen] = useState(false);

  async function reloadTaxonomy() {
    const [generos, especies] = await Promise.all([
      api.get("/api/catalogo/generos"),
      api.get("/api/catalogo/especies"),
    ]);
    setCatalog((current) => ({
      ...current,
      generos: generos.items,
      especies: especies.items,
    }));
  }

  async function load() {
    setLoading(true);
    try {
      const [items, generos, especies, lotes, subcultivos, options] = await Promise.all([
        api.get(`/api/plantas?page=${page}&q=${encodeURIComponent(query)}`),
        api.get("/api/catalogo/generos"),
        api.get("/api/catalogo/especies"),
        api.get("/api/lotes?per_page=100"),
        api.get("/api/subcultivos?per_page=100"),
        api.get("/api/catalogo/opciones"),
      ]);
      setData(items);
      setCatalog({
        generos: generos.items, especies: especies.items,
        lotes: lotes.items, subcultivos: subcultivos.items, options,
      });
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

  const species = useMemo(
    () => catalog.especies.filter((item) => item.genero_id === Number(form.genero_id)),
    [catalog.especies, form.genero_id],
  );

  async function openCreate() {
    let codigo = "";
    try {
      codigo = String((await api.get("/api/codigos/siguiente/plantas")).numero);
    } catch (err) {
      setError(err.message);
    }
    setImageFile(null);
    setForm({ ...empty, codigo });
    setEditor("create");
  }

  function openEdit(item) {
    setDetail(null);
    setForm({
      ...empty,
      ...item,
      codigo: item.codigo.replace(/^PL-/, ""),
      genero_id: item.genero?.id || "",
      especie_id: item.especie?.id || "",
      lote_origen_id: item.lote_origen_id || "",
      subcultivo_origen_id: item.subcultivo_origen_id || "",
    });
    setEditor(item.id);
    setImageFile(null);
  }

  async function openDetail(id) {
    setError("");
    try {
      setDetail(await api.get(`/api/plantas/${id}`));
    } catch (err) {
      setError(err.message);
    }
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    const payload = {
      ...form,
      genero_id: Number(form.genero_id),
      especie_id: form.especie_id ? Number(form.especie_id) : null,
      lote_origen_id: form.lote_origen_id ? Number(form.lote_origen_id) : null,
      subcultivo_origen_id: form.subcultivo_origen_id
        ? Number(form.subcultivo_origen_id)
        : null,
    };
    try {
      if (imageFile) {
        const imageData = new FormData();
        imageData.append("imagen", imageFile);
        const uploaded = await api.upload("/api/plantas/imagenes", imageData);
        payload.imagen = uploaded.imagen;
      }
      if (editor === "create") await api.post("/api/plantas", payload);
      else await api.patch(`/api/plantas/${editor}`, payload);
      setEditor(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(item) {
    if (!window.confirm(`¿Eliminar permanentemente la planta ${item.codigo}?`)) return;
    setError("");
    try {
      await api.delete(`/api/plantas/${item.id}`);
      setDetail(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function createGenus(nombre) {
    try {
      const item = await api.post("/api/catalogo/generos", { nombre });
      setCatalog((current) => ({
        ...current,
        generos: [...current.generos, item].sort((a, b) =>
          a.nombre.localeCompare(b.nombre),
        ),
      }));
      setForm((current) => ({
        ...current,
        genero_id: item.id,
        especie_id: "",
      }));
      return item;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }

  async function createSpecies(nombre) {
    if (!form.genero_id) {
      const err = new Error("Selecciona o crea un género primero.");
      setError(err.message);
      throw err;
    }
    try {
      const item = await api.post("/api/catalogo/especies", {
        nombre,
        genero_id: Number(form.genero_id),
      });
      setCatalog((current) => ({
        ...current,
        especies: [...current.especies, item].sort((a, b) =>
          a.nombre.localeCompare(b.nombre),
        ),
      }));
      setForm((current) => ({ ...current, especie_id: item.id }));
      return item;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Colección viva"
        title="Plantas"
        description="Cada planta conserva una identidad única, su origen y participación en cruces."
        action={canEdit && <div className="header-actions"><Button variant="quiet" onClick={() => setTaxonomyOpen(true)}>Administrar taxonomía</Button><Button icon="plus" onClick={openCreate}>Nueva planta</Button></div>}
      />
      <Notice>{error}</Notice>
      <div className="toolbar">
        <Search value={query} onChange={(value) => { setQuery(value); setPage(1); }} placeholder="Código, género, especie, mote o colector…" />
        <span className="result-count">{data?.total || 0} plantas</span>
      </div>
      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="card-table plant-table">
            <div className="card-table__head">
              <span>Planta</span><span>Identificación</span><span>Padres</span><span>Procedencia</span><span>Estado</span><span />
            </div>
            {data.items.map((item) => (
              <article className="card-table__row clickable-row" key={item.id} onClick={() => openDetail(item.id)}>
                <div className="plant-identity">
                  {item.imagen ? <img className="plant-thumb" src={item.imagen} alt="" /> : <span className="plant-thumb plant-thumb--empty">🌱</span>}
                  <strong className="record-code">{item.codigo}</strong>
                </div>
                <div className="botanical-name">
                  <strong>{item.genero?.nombre || "Sin género"} {item.especie && <em>{item.especie.nombre}</em>}</strong>
                  <span>{[item.subespecie && `subsp. ${item.subespecie}`, item.forma && `f. ${item.forma}`, item.cultivar, item.mote].filter(Boolean).join(" · ") || item.hibrido || "Sin datos adicionales"}</span>
                </div>
                <span className="plant-parents">{item.progenitores_origen ? `♀ ${parentLabel(item.progenitores_origen.madre)} · ♂ ${parentLabel(item.progenitores_origen.padre)}` : "Sin padres registrados"}</span>
                <span>{item.lote_origen_id ? `Lote ${catalog.lotes.find((l) => l.id === item.lote_origen_id)?.codigo || item.lote_origen_id}` : "Sin lote"}</span>
                <StatusPill>{item.estado}</StatusPill>
                <Button variant="quiet" onClick={(event) => { event.stopPropagation(); openDetail(item.id); }}>Ver detalle</Button>
              </article>
            ))}
          </div>
          <Pagination data={data} onPage={setPage} />
        </>
      ) : <EmptyState title="No hay plantas registradas" description="Registra las plantas adquiridas o individualizadas desde un lote." />}

      {editor && (
        <Modal
          eyebrow={editor === "create" ? "Nuevo registro" : "Modificar registro"}
          title={editor === "create" ? "Registrar planta" : `Editar ${form.codigo}`}
          description="La planta mantendrá este registro aunque después participe en varios cruces."
          onClose={() => setEditor(null)}
        >
          <Notice>{error}</Notice>
          <PlantForm form={form} setForm={setForm} catalog={catalog} species={species} imageFile={imageFile} setImageFile={setImageFile} onManageTaxonomy={() => setTaxonomyOpen(true)} onCreateGenus={createGenus} onCreateSpecies={createSpecies} onSubmit={submit} onCancel={() => setEditor(null)} />
        </Modal>
      )}

      {detail && (
        <Modal eyebrow="Detalle de planta" title={detail.codigo} description={`${detail.genero?.nombre || "Sin género"} ${detail.especie?.nombre || ""}`} onClose={() => setDetail(null)}>
          <div className="detail-body">
            {detail.imagen && <img className="plant-detail-image" src={detail.imagen} alt={`Planta ${detail.codigo}`} />}
            <DetailGrid items={[
              ["Híbrido", detail.hibrido || "—"], ["Cultivar", detail.cultivar || "—"],
              ["Subespecie", detail.subespecie || "—"], ["Forma", detail.forma || "—"],
              ["Mote", detail.mote || "—"],
              ["Colector", detail.colector || "—", "is-emphasis"],
              ["Número de colecta", detail.numero_colecta || "s/n", "is-emphasis"],
              ["Fecha de ingreso", detail.fecha_ingreso || "—"], ["Estado", detail.estado],
              ["Ubicación", detail.ubicacion || "—"],
              ["Lote de origen", detail.lote_origen?.codigo || "Sin lote"],
              ["Subcultivo de origen", detail.subcultivo_origen ? `#${detail.subcultivo_origen.numero_subcultivo} · ${detail.subcultivo_origen.fecha}` : "Sin subcultivo"],
            ]} />
            {detail.observaciones && <DetailSection title="Observaciones"><p>{detail.observaciones}</p></DetailSection>}
            <DetailSection title="Cruces como madre">
              <RelationList items={detail.cruces_como_madre} empty="No ha participado como madre." />
            </DetailSection>
            <DetailSection title="Cruces como padre">
              <RelationList items={detail.cruces_como_padre} empty="No ha participado como padre." />
            </DetailSection>
            {canEdit && <div className="detail-actions">
              <Button variant="danger" onClick={() => remove(detail)}>Eliminar</Button>
              <Button onClick={() => openEdit(detail)}>Modificar planta</Button>
            </div>}
          </div>
        </Modal>
      )}

      {taxonomyOpen && (
        <TaxonomyManager
          catalog={catalog}
          onChanged={reloadTaxonomy}
          onClose={() => setTaxonomyOpen(false)}
        />
      )}
    </>
  );
}

function PlantForm({ form, setForm, catalog, species, imageFile, setImageFile, onManageTaxonomy, onCreateGenus, onCreateSpecies, onSubmit, onCancel }) {
  const [newGenus, setNewGenus] = useState("");
  const [newSpecies, setNewSpecies] = useState("");
  const [creating, setCreating] = useState("");
  const availableSubcultures = catalog.subcultivos.filter(
    (item) => !form.lote_origen_id || item.lote_id === Number(form.lote_origen_id),
  );

  async function addGenus() {
    if (!newGenus.trim()) return;
    setCreating("genero");
    try {
      await onCreateGenus(newGenus.trim());
      setNewGenus("");
    } finally {
      setCreating("");
    }
  }

  async function addSpecies() {
    if (!newSpecies.trim()) return;
    setCreating("especie");
    try {
      await onCreateSpecies(newSpecies.trim());
      setNewSpecies("");
    } finally {
      setCreating("");
    }
  }

  return (
    <form className="form-grid" onSubmit={onSubmit}>
      <Field label="Código" hint="Se guarda con el prefijo PL">
        <div className="prefixed-input"><span>PL-</span><input required min="1" type="number" value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} placeholder="1" /></div>
      </Field>
      <Field label="Fecha de ingreso"><input type="date" value={form.fecha_ingreso || ""} onChange={(e) => setForm({ ...form, fecha_ingreso: e.target.value })} /></Field>
      <Field label="Género">
        <select required value={form.genero_id} onChange={(e) => setForm({ ...form, genero_id: e.target.value, especie_id: "" })}>
          <option value="">Selecciona un género</option>
          {catalog.generos.map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
        </select>
      </Field>
      <Field label="Especie" hint="Opcional">
        <select value={form.especie_id || ""} onChange={(e) => setForm({ ...form, especie_id: e.target.value })}>
          <option value="">Sin especie</option>
          {species.map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
        </select>
      </Field>
      <div className="inline-create">
        <span>¿No aparece el género?</span>
        <div><input value={newGenus} onChange={(e) => setNewGenus(e.target.value)} placeholder="Nuevo género" /><Button type="button" variant="quiet" disabled={!newGenus.trim() || creating === "genero"} onClick={addGenus}>Añadir</Button></div>
      </div>
      <div className="inline-create">
        <span>¿No aparece la especie?</span>
        <div><input value={newSpecies} onChange={(e) => setNewSpecies(e.target.value)} placeholder="Nueva especie" /><Button type="button" variant="quiet" disabled={!form.genero_id || !newSpecies.trim() || creating === "especie"} onClick={addSpecies}>Añadir</Button></div>
      </div>
      <div className="taxonomy-shortcut field--full">
        <span>También puedes renombrar, mover o eliminar registros existentes.</span>
        <Button type="button" variant="quiet" onClick={onManageTaxonomy}>Administrar géneros y especies</Button>
      </div>
      <Field label="Nombre híbrido"><input list="hibridos" value={form.hibrido || ""} onChange={(e) => setForm({ ...form, hibrido: e.target.value })} /><datalist id="hibridos">{catalog.options.hibridos?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Cultivar"><input list="cultivares" value={form.cultivar || ""} onChange={(e) => setForm({ ...form, cultivar: e.target.value })} /><datalist id="cultivares">{catalog.options.cultivares?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Subespecie"><input list="subespecies" value={form.subespecie || ""} onChange={(e) => setForm({ ...form, subespecie: e.target.value })} /><datalist id="subespecies">{catalog.options.subespecies?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Forma"><input list="formas" value={form.forma || ""} onChange={(e) => setForm({ ...form, forma: e.target.value })} /><datalist id="formas">{catalog.options.formas?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Mote"><input list="motes" value={form.mote || ""} onChange={(e) => setForm({ ...form, mote: e.target.value })} /><datalist id="motes">{catalog.options.motes?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field className="field--emphasis" label="Colector"><input list="colectores" value={form.colector || ""} onChange={(e) => setForm({ ...form, colector: e.target.value })} /><datalist id="colectores">{catalog.options.colectores?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field className="field--emphasis" label="Número de colecta" hint="Acepta texto como s/n"><input list="numeros-colecta" value={form.numero_colecta || ""} onChange={(e) => setForm({ ...form, numero_colecta: e.target.value })} /><datalist id="numeros-colecta">{catalog.options.numeros_colecta?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Lote de origen" hint="Opcional">
        <select value={form.lote_origen_id || ""} onChange={(e) => setForm({ ...form, lote_origen_id: e.target.value, subcultivo_origen_id: "" })}><option value="">Sin lote</option>{catalog.lotes.map((item) => <option key={item.id} value={item.id}>{item.codigo}</option>)}</select>
      </Field>
      <Field label="Subcultivo de origen" hint="Opcional; determina automáticamente el lote">
        <select value={form.subcultivo_origen_id || ""} onChange={(e) => {
          const id = e.target.value;
          const selected = catalog.subcultivos.find((item) => item.id === Number(id));
          setForm({ ...form, subcultivo_origen_id: id, lote_origen_id: selected?.lote_id || form.lote_origen_id });
        }}>
          <option value="">Sin subcultivo</option>
          {availableSubcultures.map((item) => {
            const lot = catalog.lotes.find((entry) => entry.id === item.lote_id);
            return <option key={item.id} value={item.id}>{lot?.codigo || `Lote ${item.lote_id}`} · Subcultivo #{item.numero_subcultivo} · {item.fecha}</option>;
          })}
        </select>
      </Field>
      <Field label="Estado"><select required value={form.estado} onChange={(e) => setForm({ ...form, estado: e.target.value })}>{catalog.options.estados_planta?.map((item) => <option key={item}>{item}</option>)}</select></Field>
      <Field label="Ubicación"><input list="ubicaciones" value={form.ubicacion || ""} onChange={(e) => setForm({ ...form, ubicacion: e.target.value })} /><datalist id="ubicaciones">{catalog.options.ubicaciones?.map((item) => <option key={item} value={item} />)}</datalist></Field>
      <Field label="Fotografía de la planta" hint="JPG, PNG o WebP; máximo 8 MB" className="field--full">
        <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setImageFile(e.target.files?.[0] || null)} />
        {(imageFile || form.imagen) && <img className="image-preview" src={imageFile ? URL.createObjectURL(imageFile) : form.imagen} alt="Vista previa" />}
      </Field>
      <Field label="Observaciones" className="field--full"><textarea rows="3" value={form.observaciones || ""} onChange={(e) => setForm({ ...form, observaciones: e.target.value })} /></Field>
      <div className="form-actions field--full"><Button type="button" variant="quiet" onClick={onCancel}>Cancelar</Button><Button type="submit">Guardar planta</Button></div>
    </form>
  );
}

function TaxonomyManager({ catalog, onChanged, onClose }) {
  const [selectedGenus, setSelectedGenus] = useState(catalog.generos[0]?.id || null);
  const [genusQuery, setGenusQuery] = useState("");
  const [speciesQuery, setSpeciesQuery] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const genera = catalog.generos.filter((item) =>
    item.nombre.toLowerCase().includes(genusQuery.toLowerCase()),
  );
  const species = catalog.especies.filter((item) =>
    item.genero_id === selectedGenus
    && item.nombre.toLowerCase().includes(speciesQuery.toLowerCase()),
  );
  const selected = catalog.generos.find((item) => item.id === selectedGenus);

  useEffect(() => {
    if (!catalog.generos.some((item) => item.id === selectedGenus)) {
      setSelectedGenus(catalog.generos[0]?.id || null);
    }
  }, [catalog.generos, selectedGenus]);

  async function execute(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      await onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function renameGenus(item) {
    const nombre = window.prompt(
      `Nuevo nombre para ${item.nombre}.\nEl cambio se mostrará en ${item.cantidad_plantas} plantas y ${item.cantidad_especies} especies.`,
      item.nombre,
    );
    if (nombre?.trim() && nombre.trim() !== item.nombre) {
      execute(() => api.patch(`/api/catalogo/generos/${item.id}`, { nombre: nombre.trim() }));
    }
  }

  function deleteGenus(item) {
    if (!window.confirm(`¿Eliminar el género ${item.nombre}? Solo será posible si no tiene especies ni plantas.`)) return;
    execute(() => api.delete(`/api/catalogo/generos/${item.id}`));
  }

  function createGenus() {
    const nombre = window.prompt("Nombre del nuevo género:");
    if (nombre?.trim()) {
      execute(() => api.post("/api/catalogo/generos", { nombre: nombre.trim() }));
    }
  }

  function editSpecies(item) {
    const nombre = window.prompt(
      `Nombre de la especie. El cambio afectará ${item.cantidad_plantas} plantas.`,
      item.nombre,
    );
    if (!nombre?.trim()) return;
    const currentGenus = catalog.generos.find((entry) => entry.id === item.genero_id);
    const genusText = window.prompt(
      "Nombre exacto del género de destino. Solo puede moverse si no está asignada a plantas.",
      currentGenus?.nombre || "",
    );
    if (!genusText) return;
    const target = catalog.generos.find(
      (entry) => entry.nombre.toLowerCase() === genusText.trim().toLowerCase(),
    );
    if (!target) {
      setError(`No existe el género ${genusText.trim()}.`);
      return;
    }
    execute(() => api.patch(`/api/catalogo/especies/${item.id}`, {
      nombre: nombre.trim(),
      genero_id: target.id,
    }));
  }

  function deleteSpecies(item) {
    if (!window.confirm(`¿Eliminar la especie ${item.nombre}? Está asignada a ${item.cantidad_plantas} plantas.`)) return;
    execute(() => api.delete(`/api/catalogo/especies/${item.id}`));
  }

  function createSpecies() {
    if (!selected) return;
    const nombre = window.prompt(`Nombre de la nueva especie de ${selected.nombre}:`);
    if (nombre?.trim()) {
      execute(() => api.post("/api/catalogo/especies", {
        genero_id: selected.id,
        nombre: nombre.trim(),
      }));
    }
  }

  return (
    <Modal
      eyebrow="Identificación botánica"
      title="Administrar géneros y especies"
      description="Los cambios de nombre se reflejan automáticamente en todas las plantas relacionadas."
      onClose={onClose}
    >
      <Notice>{error}</Notice>
      <div className="taxonomy-manager">
        <section>
          <header><div><h3>Géneros</h3><span>{catalog.generos.length} registros</span></div><Button type="button" variant="quiet" disabled={busy} onClick={createGenus}>Añadir</Button></header>
          <Search value={genusQuery} onChange={setGenusQuery} placeholder="Buscar género…" />
          <div className="taxonomy-list">
            {genera.map((item) => (
              <article className={item.id === selectedGenus ? "is-selected" : ""} key={item.id} onClick={() => setSelectedGenus(item.id)}>
                <div><strong>{item.nombre}</strong><span>{item.cantidad_especies} especies · {item.cantidad_plantas} plantas</span><small>Modificado {new Date(item.fecha_modificacion).toLocaleDateString("es-MX")} · {item.modificado_por ? `usuario #${item.modificado_por}` : "migración del sistema"}</small></div>
                <div><Button type="button" variant="quiet" disabled={busy} onClick={(event) => { event.stopPropagation(); renameGenus(item); }}>Editar</Button><Button type="button" variant="danger" disabled={busy} onClick={(event) => { event.stopPropagation(); deleteGenus(item); }}>Eliminar</Button></div>
              </article>
            ))}
          </div>
        </section>
        <section>
          <header><div><h3>Especies</h3><span>{selected ? `Género ${selected.nombre}` : "Selecciona un género"}</span></div><Button type="button" variant="quiet" disabled={busy || !selected} onClick={createSpecies}>Añadir</Button></header>
          <Search value={speciesQuery} onChange={setSpeciesQuery} placeholder="Buscar especie…" />
          <div className="taxonomy-list">
            {species.map((item) => (
              <article key={item.id}>
                <div><strong>{item.nombre}</strong><span>{item.cantidad_plantas} plantas</span><small>Modificada {new Date(item.fecha_modificacion).toLocaleDateString("es-MX")} · {item.modificado_por ? `usuario #${item.modificado_por}` : "migración del sistema"}</small></div>
                <div><Button type="button" variant="quiet" disabled={busy} onClick={() => editSpecies(item)}>Editar/mover</Button><Button type="button" variant="danger" disabled={busy} onClick={() => deleteSpecies(item)}>Eliminar</Button></div>
              </article>
            ))}
            {selected && !species.length && <p className="muted">No hay especies para este género.</p>}
          </div>
        </section>
      </div>
    </Modal>
  );
}

export function DetailGrid({ items }) {
  return <dl className="detail-grid">{items.map(([label, value, className]) => <div className={className} key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>;
}
export function DetailSection({ title, children }) {
  return <section className="detail-section"><h3>{title}</h3>{children}</section>;
}
function RelationList({ items, empty: emptyText }) {
  return items?.length ? <div className="relation-list">{items.map((item) => <div key={item.id}><strong>{item.codigo}</strong><StatusPill>{item.estado}</StatusPill></div>)}</div> : <p className="muted">{emptyText}</p>;
}
