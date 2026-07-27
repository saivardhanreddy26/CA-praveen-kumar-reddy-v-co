import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Client } from "../api";

export default function Clients() {
  const [clients, setClients] = useState<Client[]>([]);
  const [error, setError] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");

  async function load() {
    try {
      setClients(await api.listClients());
    } catch (err: any) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api.createClient({ full_name: fullName, email });
      setFullName("");
      setEmail("");
      load();
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <div className="container">
      <h2>Clients</h2>
      {error && <div className="error">{error}</div>}

      <div className="card">
        <h3>Add a client</h3>
        <form onSubmit={handleAdd} className="form-row">
          <input
            placeholder="Full name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
          <input
            placeholder="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <button type="submit">Add</button>
        </form>
      </div>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>City</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {clients.map((c) => (
              <tr key={c.id}>
                <td>{c.full_name}</td>
                <td>{c.email}</td>
                <td>{c.city || "-"}</td>
                <td>
                  <Link to={`/clients/${c.id}`}>Open</Link>
                </td>
              </tr>
            ))}
            {clients.length === 0 && (
              <tr>
                <td colSpan={4}>No clients yet — add one above.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
