import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Icon } from "../components/Icons";
import { Loading, Notice, PageHeader, StatusPill } from "../components/UI";
import { useAuth } from "../context/AuthContext";

const metrics = [
  { key: "plantas", label: "Plantas registradas", icon: "leaf", tone: "sage" },
  { key: "cruces", label: "Cruces registrados", icon: "cross", tone: "rose" },
  { key: "lotes", label: "Lotes registrados", icon: "tray", tone: "ochre" },
  { key: "subcultivos", label: "Subcultivos", icon: "specimen", tone: "green" },
];

export function Dashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [recent, setRecent] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get("/api/plantas?per_page=5"),
      api.get("/api/cruces?per_page=1"),
      api.get("/api/lotes?per_page=1"),
      api.get("/api/subcultivos?per_page=1"),
    ])
      .then(([plantas, cruces, lotes, subcultivos]) => {
        setSummary({
          plantas: plantas.total,
          cruces: cruces.total,
          lotes: lotes.total,
          subcultivos: subcultivos.total,
        });
        setRecent(plantas.items);
      })
      .catch((err) => setError(err.message));
  }, []);

  const now = new Date();
  const date = new Intl.DateTimeFormat("es-MX", {
    weekday: "long",
    day: "numeric",
    month: "long",
  }).format(now);
  const hour = now.getHours();
  const greeting =
    hour < 12 ? "Buenos días" : hour < 19 ? "Buenas tardes" : "Buenas noches";

  return (
    <>
      <PageHeader
        eyebrow={date}
        title={`${greeting}, ${user?.nombre?.split(" ")[0] || "Usuario"}`}
        description="Una mirada al estado actual de los cultivos del orquideario."
      />
      <Notice>{error}</Notice>
      {!summary ? (
        <Loading />
      ) : (
        <>
          <section className="metric-grid">
            {metrics.map((metric) => (
              <article className="metric-card" key={metric.key}>
                <span className={`metric-card__icon metric-card__icon--${metric.tone}`}>
                  <Icon name={metric.icon} />
                </span>
                <div>
                  <strong>{summary[metric.key]}</strong>
                  <span>{metric.label}</span>
                </div>
                <span className="metric-card__rule" />
              </article>
            ))}
          </section>
          <section className="dashboard-grid">
            <article className="panel panel--large">
              <header className="panel__header">
                <div>
                  <p className="eyebrow">Actividad reciente</p>
                  <h2>Últimas plantas</h2>
                </div>
                <Icon name="specimen" className="panel__watermark" size={48} />
              </header>
              {recent.length ? (
                <div className="recent-list">
                  {recent.map((item) => (
                    <div className="recent-row" key={item.id}>
                      <span className="specimen-number">
                        {String(item.id).padStart(2, "0")}
                      </span>
                      <div>
                        <strong>{item.codigo}</strong>
                        <span>{item.genero?.nombre || item.hibrido || "Sin género"} {item.especie?.nombre || ""}</span>
                      </div>
                      <StatusPill>{item.estado}</StatusPill>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="dashboard-empty">
                  <Icon name="seed" size={32} />
                  <p>Aún no hay plantas registradas.</p>
                </div>
              )}
            </article>
            <article className="panel botanical-note">
              <div className="botanical-note__leaf"><Icon name="leaf" size={62} /></div>
              <p className="eyebrow">Flujo de registro</p>
              <h2>De la planta al subcultivo</h2>
              <ol>
                <li><span>1</span> Registra las plantas</li>
                <li><span>2</span> Documenta el cruce</li>
                <li><span>3</span> Registra cada lote</li>
                <li><span>4</span> Conserva sus subcultivos</li>
              </ol>
            </article>
          </section>
        </>
      )}
    </>
  );
}
