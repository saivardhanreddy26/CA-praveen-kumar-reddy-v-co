import { useState } from "react";
import { api } from "../api";

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<{ q: string; a: string; sources: string[] }[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleAsk(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setError("");
    setLoading(true);
    try {
      const res = await api.chat(question);
      setHistory((h) => [...h, { q: question, a: res.answer, sources: res.sources }]);
      setQuestion("");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container">
      <h2>Ask the firm assistant</h2>
      <p style={{ color: "#555" }}>
        Grounded in the firm's Knowledge_base — will say when something isn't covered rather than
        guessing.
      </p>
      {error && <div className="error">{error}</div>}

      <div className="card">
        <form onSubmit={handleAsk} className="form-row">
          <input
            style={{ flex: 1 }}
            placeholder="e.g. What's the LTCG threshold for foreign shares?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button type="submit" disabled={loading}>
            {loading ? "Thinking..." : "Ask"}
          </button>
        </form>
      </div>

      {history.map((h, i) => (
        <div className="card" key={i}>
          <strong>Q: {h.q}</strong>
          <p>{h.a}</p>
          {h.sources.length > 0 && (
            <p style={{ fontSize: 12, color: "#777" }}>Sources: {h.sources.join(", ")}</p>
          )}
        </div>
      ))}
    </div>
  );
}
