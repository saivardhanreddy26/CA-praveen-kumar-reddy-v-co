import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, DocumentItem, EngagementItem } from "../api";

export default function ClientDetail() {
  const { clientId } = useParams();
  const id = Number(clientId);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [engagements, setEngagements] = useState<EngagementItem[]>([]);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");

  const [file, setFile] = useState<File | null>(null);
  const [docType, setDocType] = useState("broker_statement");
  const [periodLabel, setPeriodLabel] = useState("AY 2026-27");
  const [year, setYear] = useState(2025);

  async function load() {
    try {
      setDocuments(await api.listDocuments(id));
      setEngagements(await api.listEngagements(id));
    } catch (err: any) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, [id]);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError("");
    try {
      await api.uploadDocument(id, docType, file);
      setFile(null);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleNewEngagement(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api.createEngagement({
        client_id: id,
        engagement_type: "income_tax_return",
        period_label: periodLabel,
      });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleRun(documentId: number, engagementId: number) {
    setError("");
    setResult("");
    try {
      const res = await api.runScheduleFA(documentId, engagementId, year);
      setResult(
        `Report generated: ${res.report_path}` +
          (res.errors.length ? ` — warnings: ${res.errors.join("; ")}` : "")
      );
      const compId = res.schedule_fa_computation_id || res.capital_gains_computation_id;
      if (compId) {
        window.open(api.downloadReportUrl(compId), "_blank");
      }
    } catch (err: any) {
      setError(err.message);
    }
  }

  return (
    <div className="container">
      <h2>Client #{id}</h2>
      {error && <div className="error">{error}</div>}
      {result && <div className="card">{result}</div>}

      <div className="card">
        <h3>Engagements</h3>
        <form onSubmit={handleNewEngagement} className="form-row">
          <input value={periodLabel} onChange={(e) => setPeriodLabel(e.target.value)} />
          <button type="submit">New Income Tax engagement</button>
        </form>
        <table>
          <thead>
            <tr>
              <th>Type</th>
              <th>Period</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {engagements.map((e) => (
              <tr key={e.id}>
                <td>{e.engagement_type}</td>
                <td>{e.period_label}</td>
                <td>{e.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Documents</h3>
        <form onSubmit={handleUpload} className="form-row">
          <select value={docType} onChange={(e) => setDocType(e.target.value)}>
            <option value="broker_statement">Broker / RSU statement</option>
            <option value="form_16">Form 16</option>
            <option value="form_26as">Form 26AS</option>
            <option value="bank_statement">Bank statement</option>
            <option value="other">Other</option>
          </select>
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <button type="submit">Upload</button>
        </form>

        <table>
          <thead>
            <tr>
              <th>File</th>
              <th>Type</th>
              <th>Status</th>
              <th>Run Schedule FA (year)</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((d) => (
              <tr key={d.id}>
                <td>{d.original_filename}</td>
                <td>{d.doc_type}</td>
                <td>{d.status}</td>
                <td>
                  <div className="form-row">
                    <input
                      type="number"
                      value={year}
                      onChange={(e) => setYear(Number(e.target.value))}
                      style={{ width: 80 }}
                    />
                    <select
                      onChange={(e) => {
                        const engagementId = Number(e.target.value);
                        if (engagementId) handleRun(d.id, engagementId);
                        e.target.value = "";
                      }}
                      defaultValue=""
                    >
                      <option value="" disabled>
                        Run for engagement...
                      </option>
                      {engagements.map((eng) => (
                        <option key={eng.id} value={eng.id}>
                          {eng.period_label}
                        </option>
                      ))}
                    </select>
                  </div>
                </td>
              </tr>
            ))}
            {documents.length === 0 && (
              <tr>
                <td colSpan={4}>No documents uploaded yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
