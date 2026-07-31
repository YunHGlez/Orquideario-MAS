import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router";
import { useAuth } from "../context/AuthContext";
import { AmoLogo } from "../components/Icons";
import { Button, Notice } from "../components/UI";

export function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ correo: "", password: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(form.correo, form.password);
      navigate(location.state?.from || "/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-art" aria-hidden="true">
        <div className="botanical-copy">
          <span className="botanical-number">BARKERIA HALBINGERIANA</span>
          <p>Orquideario Miguel Ángel Soto</p>
          <h2>Cada cruce guarda una historia.</h2>
          <span className="botanical-line" />
        </div>
      </section>
      <section className="login-panel">
        <div className="login-form-wrap">
          <div className="brand brand--login"><AmoLogo /></div>
          <div className="login-copy">
            <p className="eyebrow">Bienvenido de nuevo</p>
            <h1>Accede al registro de cultivos</h1>
            <p>Ingresa con las credenciales asignadas por el administrador.</p>
          </div>
          <Notice>{error}</Notice>
          <form onSubmit={submit} className="login-form">
            <label className="field">
              <span>Correo electrónico</span>
              <input
                type="email"
                autoComplete="email"
                required
                value={form.correo}
                onChange={(event) =>
                  setForm({ ...form, correo: event.target.value })
                }
                placeholder="nombre@orquideario.mx"
              />
            </label>
            <label className="field">
              <span>Contraseña</span>
              <input
                type="password"
                autoComplete="current-password"
                required
                value={form.password}
                onChange={(event) =>
                  setForm({ ...form, password: event.target.value })
                }
                placeholder="••••••••••"
              />
            </label>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Ingresando…" : "Ingresar al sistema"}
            </Button>
          </form>
          <p className="login-help">
            ¿No puedes acceder? Contacta al administrador del orquideario.
          </p>
        </div>
      </section>
    </main>
  );
}
