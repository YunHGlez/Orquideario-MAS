import { useEffect, useState } from "react";
import { api } from "../api/client";
import {
  Button, EmptyState, Loading, Modal, Notice, PageHeader,
  Pagination, Search,
} from "../components/UI";

const entityNames = {
  usuarios: "Usuario",
  generos: "Género",
  especies: "Especie",
  plantas: "Planta",
  cruces: "Cruce",
  lotes: "Lote",
  subcultivos: "Subcultivo",
};

const fieldNames = {
  codigo: "Código",
  nombre: "Nombre",
  correo: "Correo",
  rol_id: "Rol",
  activo: "Activo",
  genero_id: "Género",
  especie_id: "Especie",
  hibrido: "Híbrido",
  cultivar: "Cultivar",
  subespecie: "Subespecie",
  forma: "Forma",
  mote: "Mote",
  colector: "Colector",
  numero_colecta: "Número de colecta",
  fecha_ingreso: "Fecha de ingreso",
  lote_origen_id: "Lote de origen",
  subcultivo_origen_id: "Subcultivo de origen",
  estado: "Estado",
  ubicacion: "Ubicación",
  observaciones: "Observaciones",
  imagen: "Imagen",
  planta_madre_id: "Planta madre",
  planta_padre_id: "Planta padre",
  fecha_polinizacion: "Fecha de polinización",
  fecha_cosecha_capsula: "Cosecha de cápsula",
  cruce_id: "Cruce",
  fecha_siembra: "Fecha de siembra",
  cantidad_inicial: "Cantidad inicial",
  cantidad_actual: "Cantidad actual",
  etapa_actual: "Etapa actual",
  cantidad_frascos: "Cantidad de frascos",
  lote_id: "Lote",
  numero_subcultivo: "Número de subcultivo",
  fecha: "Fecha",
  medio_cultivo: "Medio de cultivo",
  etapa: "Etapa",
  cantidad_transferida: "Cantidad transferida",
  cantidad_descartada: "Cantidad descartada",
  numero_frascos: "Cantidad de frascos",
  responsable: "Responsable",
  credenciales: "Credenciales",
};

function displayValue(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (value === true) return "Sí";
  if (value === false) return "No";
  return String(value);
}

function eventDate(value) {
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function Bitacora() {
  const [data, setData] = useState(null);
  const [query, setQuery] = useState("");
  const [entity, setEntity] = useState("");
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    const params = new URLSearchParams({
      page: String(page),
      q: query,
    });
    if (entity) params.set("entidad", entity);
    if (action) params.set("accion", action);
    try {
      setData(await api.get(`/api/bitacora?${params}`));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = setTimeout(load, 220);
    return () => clearTimeout(timer);
  }, [page, query, entity, action]);

  function changeFilter(setter, value) {
    setter(value);
    setPage(1);
  }

  return (
    <>
      <PageHeader
        eyebrow="Administración"
        title="Bitácora"
        description="Historial de altas, modificaciones y eliminaciones realizadas en el sistema."
      />
      <Notice>{error}</Notice>
      <div className="audit-toolbar">
        <Search
          value={query}
          onChange={(value) => changeFilter(setQuery, value)}
          placeholder="Registro, campo o valor…"
        />
        <select value={entity} onChange={(event) => changeFilter(setEntity, event.target.value)}>
          <option value="">Todas las entidades</option>
          {Object.entries(entityNames).map(([value, label]) => (
            <option value={value} key={value}>{label}</option>
          ))}
        </select>
        <select value={action} onChange={(event) => changeFilter(setAction, event.target.value)}>
          <option value="">Todas las acciones</option>
          <option value="CREAR">Creaciones</option>
          <option value="MODIFICAR">Modificaciones</option>
          <option value="ELIMINAR">Eliminaciones</option>
        </select>
        <span className="result-count">{data?.total || 0} eventos</span>
      </div>

      {loading ? <Loading /> : data?.items.length ? (
        <>
          <div className="audit-list">
            {data.items.map((event) => (
              <article key={event.id} className="audit-event">
                <span className={`audit-action audit-action--${event.accion.toLowerCase()}`}>
                  {event.accion}
                </span>
                <div className="audit-event__identity">
                  <strong>{entityNames[event.entidad] || event.entidad}</strong>
                  <span>{event.registro || `Registro #${event.registro_id}`}</span>
                </div>
                <div className="audit-event__user">
                  <strong>{event.usuario?.nombre || "Sistema"}</strong>
                  <span>{eventDate(event.fecha)}</span>
                </div>
                <span className="audit-event__summary">
                  {Object.keys(event.cambios).length} campos
                </span>
                <Button variant="quiet" onClick={() => setDetail(event)}>Ver cambios</Button>
              </article>
            ))}
          </div>
          <Pagination data={data} onPage={setPage} />
        </>
      ) : (
        <EmptyState
          title="No hay eventos para mostrar"
          description="La bitácora se llenará automáticamente al crear, modificar o eliminar registros."
        />
      )}

      {detail && (
        <Modal
          eyebrow={`${entityNames[detail.entidad] || detail.entidad} · ${detail.accion}`}
          title={detail.registro || `Registro #${detail.registro_id}`}
          description={`${detail.usuario?.nombre || "Sistema"} · ${eventDate(detail.fecha)}`}
          onClose={() => setDetail(null)}
        >
          <div className="audit-detail">
            <div className="audit-changes">
              <div className="audit-changes__head">
                <span>Campo</span><span>Valor anterior</span><span>Valor nuevo</span>
              </div>
              {Object.entries(detail.cambios).map(([field, values]) => (
                <div className="audit-change" key={field}>
                  <strong>{fieldNames[field] || field}</strong>
                  <span>{displayValue(values.anterior)}</span>
                  <span>{displayValue(values.nuevo)}</span>
                </div>
              ))}
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}
