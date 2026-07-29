import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/api/auth/me")
      .then(({ usuario }) => setUser(usuario))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      canEdit: ["Administrador", "Editor"].includes(user?.rol),
      async login(correo, password) {
        const { usuario } = await api.post("/api/auth/login", {
          correo,
          password,
        });
        setUser(usuario);
      },
      async logout() {
        await api.post("/api/auth/logout", {});
        setUser(null);
      },
    }),
    [user, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
