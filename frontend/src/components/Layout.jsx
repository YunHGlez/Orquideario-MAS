import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { useAuth } from "../context/AuthContext";
import { AmoMark, Icon } from "./Icons";

const navigation = [
  { to: "/", label: "Resumen", icon: "dashboard", end: true },
  { to: "/plantas", label: "Plantas", icon: "leaf" },
  { to: "/cruces", label: "Cruces", icon: "cross" },
  { to: "/lotes", label: "Lotes y siembras", icon: "tray" },
  { to: "/subcultivos", label: "Subcultivos", icon: "specimen" },
];

export function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const active =
    [...navigation, { to: "/bitacora", label: "Bitácora" }, { to: "/usuarios", label: "Usuarios" }]
      .find((item) =>
        item.end ? location.pathname === item.to : location.pathname.startsWith(item.to),
      )?.label || "Orquideario";

  const links =
    user?.rol === "Administrador"
      ? [
          ...navigation,
          { to: "/bitacora", label: "Bitácora", icon: "history" },
          { to: "/usuarios", label: "Usuarios", icon: "users" },
        ]
      : navigation;

  return (
    <div className="app-shell">
      <button
        className={`sidebar-scrim ${open ? "is-open" : ""}`}
        onClick={() => setOpen(false)}
        aria-label="Cerrar navegación"
      />
      <aside className={`sidebar ${open ? "is-open" : ""}`}>
        <div className="brand">
          <AmoMark />
          <div>
            <strong>Orquideario</strong>
            <span>MAS</span>
          </div>
        </div>
        <p className="sidebar__section-label">Gestión de cultivos</p>
        <nav className="sidebar__nav">
          {links.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setOpen(false)}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
              <Icon name="arrow" size={16} className="nav-arrow" />
            </NavLink>
          ))}
        </nav>
        <div className="sidebar__footer">
          <div className="user-card">
            <span className="avatar">{user?.nombre?.charAt(0).toUpperCase()}</span>
            <div>
              <strong>{user?.nombre}</strong>
              <span>{user?.rol}</span>
            </div>
          </div>
          <button onClick={logout} className="logout-button">
            <Icon name="logout" size={18} />
            Cerrar sesión
          </button>
        </div>
      </aside>
      <div className="main-area">
        <header className="mobile-header">
          <button
            className="icon-button"
            onClick={() => setOpen(true)}
            aria-label="Abrir navegación"
          >
            <Icon name="menu" />
          </button>
          <span>{active}</span>
          <AmoMark size={34} />
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
