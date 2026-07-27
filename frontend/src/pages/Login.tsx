import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../api";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      if (mode === "register") {
        await api.register(fullName, email, password);
        setMode("login");
        return;
      }
      const { access_token } = await api.login(email, password);
      setToken(access_token);
      navigate("/clients");
    } catch (err: any) {
      setError(err.message || "Something went wrong");
    }
  }

  return (
    <div className="container" style={{ maxWidth: 380, marginTop: 60 }}>
      <div className="card">
        <h2>AI CA Firm — {mode === "login" ? "Sign in" : "Create staff account"}</h2>
        {error && <div className="error">{error}</div>}
        <form onSubmit={handleSubmit}>
          {mode === "register" && (
            <div className="form-row">
              <input
                placeholder="Full name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                style={{ flex: 1 }}
              />
            </div>
          )}
          <div className="form-row">
            <input
              placeholder="Email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              style={{ flex: 1 }}
            />
          </div>
          <div className="form-row">
            <input
              placeholder="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={{ flex: 1 }}
            />
          </div>
          <button type="submit">{mode === "login" ? "Sign in" : "Register"}</button>
        </form>
        <p style={{ marginTop: 12 }}>
          {mode === "login" ? (
            <a href="#" onClick={() => setMode("register")}>
              Need a staff account? Register
            </a>
          ) : (
            <a href="#" onClick={() => setMode("login")}>
              Already have an account? Sign in
            </a>
          )}
        </p>
      </div>
    </div>
  );
}
