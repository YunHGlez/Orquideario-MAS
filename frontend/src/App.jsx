import { Navigate, Route, Routes, useLocation } from "react-router";
import { Layout } from "./components/Layout";
import { Loading } from "./components/UI";
import { useAuth } from "./context/AuthContext";
import { Cruces } from "./pages/Cruces";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import { Lotes } from "./pages/Lotes";
import { Plantas } from "./pages/Plantas";
import { Subcultivos } from "./pages/Subcultivos";
import { Usuarios } from "./pages/Usuarios";
import { Bitacora } from "./pages/Bitacora";

function Protected({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return children;
}

function AdminOnly({ children }) {
  const { user } = useAuth();
  return user?.rol === "Administrador" ? children : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="plantas" element={<Plantas />} />
        <Route path="cruces" element={<Cruces />} />
        <Route path="lotes" element={<Lotes />} />
        <Route path="subcultivos" element={<Subcultivos />} />
        <Route
          path="bitacora"
          element={
            <AdminOnly>
              <Bitacora />
            </AdminOnly>
          }
        />
        <Route
          path="usuarios"
          element={
            <AdminOnly>
              <Usuarios />
            </AdminOnly>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
