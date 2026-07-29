import { Icon } from "./Icons";

export function PageHeader({ eyebrow, title, description, action }) {
  return (
    <header className="page-header">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="page-description">{description}</p>}
      </div>
      {action}
    </header>
  );
}

export function Button({ children, variant = "primary", icon, ...props }) {
  return (
    <button className={`button button--${variant}`} {...props}>
      {icon && <Icon name={icon} size={18} />}
      {children}
    </button>
  );
}

export function Search({ value, onChange, placeholder = "Buscar..." }) {
  return (
    <label className="search">
      <Icon name="search" size={18} />
      <input
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
      />
    </label>
  );
}

export function EmptyState({ title, description }) {
  return (
    <div className="empty-state">
      <span className="empty-state__icon"><Icon name="seed" size={28} /></span>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

export function Loading() {
  return (
    <div className="loading" role="status">
      <span />
      <p>Cultivando los datos…</p>
    </div>
  );
}

export function Notice({ type = "error", children }) {
  if (!children) return null;
  return <div className={`notice notice--${type}`}>{children}</div>;
}

export function Modal({ title, description, children, onClose, eyebrow = "Nuevo registro" }) {
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header className="modal__header">
          <div>
            <p className="eyebrow">{eyebrow}</p>
            <h2>{title}</h2>
            {description && <p>{description}</p>}
          </div>
          <button className="icon-button" onClick={onClose} aria-label="Cerrar">
            <Icon name="close" />
          </button>
        </header>
        {children}
      </section>
    </div>
  );
}

export function Field({ label, hint, children, className = "" }) {
  return (
    <label className={`field ${className}`}>
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function Pagination({ data, onPage }) {
  if (!data || data.paginas <= 1) return null;
  return (
    <div className="pagination">
      <Button
        variant="quiet"
        disabled={data.pagina <= 1}
        onClick={() => onPage(data.pagina - 1)}
      >
        Anterior
      </Button>
      <span>Página {data.pagina} de {data.paginas}</span>
      <Button
        variant="quiet"
        disabled={data.pagina >= data.paginas}
        onClick={() => onPage(data.pagina + 1)}
      >
        Siguiente
      </Button>
    </div>
  );
}

export function StatusPill({ children }) {
  const key = children?.toLowerCase().replaceAll(" ", "-") || "";
  return <span className={`status status--${key}`}>{children}</span>;
}
