import { Routes, Route, Navigate, Link, useNavigate } from "react-router-dom";
import { getToken, clearToken } from "./api";
import Login from "./pages/Login";
import Clients from "./pages/Clients";
import ClientDetail from "./pages/ClientDetail";
import Chat from "./pages/Chat";

function RequireAuth({ children }: { children: React.ReactNode }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function TopBar() {
  const navigate = useNavigate();
  const loggedIn = !!getToken();
  if (!loggedIn) return null;
  return (
    <div className="topbar">
      <div>
        <Link to="/clients">Clients</Link>
        <Link to="/chat">Ask the firm assistant</Link>
      </div>
      <button
        onClick={() => {
          clearToken();
          navigate("/login");
        }}
      >
        Log out
      </button>
    </div>
  );
}

export default function App() {
  return (
    <>
      <TopBar />
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/clients"
          element={
            <RequireAuth>
              <Clients />
            </RequireAuth>
          }
        />
        <Route
          path="/clients/:clientId"
          element={
            <RequireAuth>
              <ClientDetail />
            </RequireAuth>
          }
        />
        <Route
          path="/chat"
          element={
            <RequireAuth>
              <Chat />
            </RequireAuth>
          }
        />
        <Route path="*" element={<Navigate to="/clients" replace />} />
      </Routes>
    </>
  );
}
