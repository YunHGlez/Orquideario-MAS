import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Button, Field, Loading, Modal, Notice, PageHeader, StatusPill } from "../components/UI";

const empty = { nombre: "", correo: "", password: "", rol: "Consulta" };

export function Usuarios() {
  const [users, setUsers] = useState([]);
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState(empty);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const { items } = await api.get("/api/auth/usuarios");
      setUsers(items);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { load(); }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      await api.post("/api/auth/usuarios", form);
      setForm(empty);
      setModal(false);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function toggle(user) {
    setError("");
    try {
      await api.patch(`/api/auth/usuarios/${user.id}`, { activo: !user.activo });
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Administración"
        title="Usuarios"
        description="Acceso compartido al inventario con permisos diferenciados."
        action={<Button icon="plus" onClick={() => setModal(true)}>Nuevo usuario</Button>}
      />
      <Notice>{error}</Notice>
      {loading ? <Loading /> : (
        <div className="user-grid">
          {users.map((user) => (
            <article className="user-panel" key={user.id}>
              <span className="avatar avatar--large">{user.nombre.charAt(0).toUpperCase()}</span>
              <div className="user-panel__identity">
                <h2>{user.nombre}</h2>
                <p>{user.correo}</p>
              </div>
              <StatusPill>{user.rol}</StatusPill>
              <button className={`toggle ${user.activo ? "is-on" : ""}`} onClick={() => toggle(user)} aria-label={`${user.activo ? "Desactivar" : "Activar"} a ${user.nombre}`}>
                <span />
              </button>
            </article>
          ))}
        </div>
      )}
      {modal && (
        <Modal title="Crear usuario" description="La persona podrá acceder a la colección compartida." onClose={() => setModal(false)}>
          <form className="form-grid" onSubmit={submit}>
            <Field label="Nombre completo">
              <input required value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} />
            </Field>
            <Field label="Correo electrónico">
              <input required type="email" value={form.correo} onChange={(e) => setForm({ ...form, correo: e.target.value })} />
            </Field>
            <Field label="Contraseña" hint="Mínimo 10 caracteres">
              <input required minLength="10" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </Field>
            <Field label="Rol">
              <select value={form.rol} onChange={(e) => setForm({ ...form, rol: e.target.value })}>
                <option>Consulta</option><option>Editor</option><option>Administrador</option>
              </select>
            </Field>
            <div className="role-explainer field--full">
              <strong>{form.rol}</strong>
              <p>{form.rol === "Consulta" ? "Puede revisar el inventario sin modificarlo." : form.rol === "Editor" ? "Puede registrar y actualizar cultivos." : "Control total, incluida la gestión de usuarios."}</p>
            </div>
            <div className="form-actions field--full">
              <Button type="button" variant="quiet" onClick={() => setModal(false)}>Cancelar</Button>
              <Button type="submit">Crear usuario</Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
