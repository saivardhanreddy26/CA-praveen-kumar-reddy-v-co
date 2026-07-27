import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Client } from "../api";

const emptyForm = {
  full_name: "",
  email: "",
  phone: "",
  pan: "",
  address_line1: "",
  address_line2: "",
  city: "",
  state: "",
  postal_code: "",
  country: "India",
};

export default function Clients() {
  const [clients, setClients] = useState<Client[]>([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState(emptyForm);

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

  function update(field: keyof typeof emptyForm, value: string) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      // Strip blank optional fields so the backend gets `undefined`, not "".
      const data = Object.fromEntries(
        Object.entries(form).filter(([, v]) => v !== "")
      ) as typeof form;
      await api.createClient(data as any);
      setForm(emptyForm);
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
        <p>
          Capture the client's full details here. Once added, open their record to
          create an engagement (the service they need) and upload documents — the
          firm's workflows take it from there.
        </p>
        <form onSubmit={handleAdd}>
          <div className="form-row">
            <input
              placeholder="Full name *"
              value={form.full_name}
              onChange={(e) => update("full_name", e.target.value)}
              required
            />
            <input
              placeholder="Email *"
              type="email"
              value={form.email}
              onChange={(e) => update("email", e.target.value)}
              required
            />
            <input
              placeholder="Phone"
              value={form.phone}
              onChange={(e) => update("phone", e.target.value)}
            />
            <input
              placeholder="PAN"
              value={form.pan}
              onChange={(e) => update("pan", e.target.value.toUpperCase())}
              maxLength={10}
            />
          </div>
          <div className="form-row">
            <input
              placeholder="Address line 1"
              value={form.address_line1}
              onChange={(e) => update("address_line1", e.target.value)}
            />
            <input
              placeholder="Address line 2"
              value={form.address_line2}
              onChange={(e) => update("address_line2", e.target.value)}
            />
            <input
              placeholder="City"
              value={form.city}
              onChange={(e) => update("city", e.target.value)}
            />
            <input
              placeholder="State"
              value={form.state}
              onChange={(e) => update("state", e.target.value)}
            />
            <input
              placeholder="Postal code"
              value={form.postal_code}
              onChange={(e) => update("postal_code", e.target.value)}
            />
            <input
              placeholder="Country"
              value={form.country}
              onChange={(e) => update("country", e.target.value)}
            />
          </div>
          <button type="submit">Add client</button>
        </form>
      </div>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Phone</th>
              <th>PAN</th>
              <th>City</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {clients.map((c) => (
              <tr key={c.id}>
                <td>{c.full_name}</td>
                <td>{c.email}</td>
                <td>{c.phone || "-"}</td>
                <td>{c.pan || "-"}</td>
                <td>{c.city || "-"}</td>
                <td>
                  <Link to={`/clients/${c.id}`}>Open</Link>
                </td>
              </tr>
            ))}
            {clients.length === 0 && (
              <tr>
                <td colSpan={6}>No clients yet — add one above.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
