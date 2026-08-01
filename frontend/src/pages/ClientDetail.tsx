import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, ENGAGEMENT_TYPES, DocumentItem, EngagementItem } from "../api";

// Income Tax and GST each have a working workflow, each with its own run UI
// below (Income Tax runs per-document; GST runs per-engagement against up to
// two documents). TDS/Bookkeeping/Audit are still scaffolds — see ARCHITECTURE.md.
const SCHEDULE_FA_RUNNABLE_TYPES = new Set(["income_tax_return"]);
const GST_ENGAGEMENT_TYPE = "gst_return";

export default function ClientDetail() {
  const { clientId } = useParams();
  const id = Number(clientId);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [engagements, setEngagements] = useState<EngagementItem[]>([]);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");

  const [file, setFile] = useState<File | null>(null);
  const [docType, setDocType] = useState("broker_statement");
  const [engagementType, setEngagementType] = useState(ENGAGEMENT_TYPES[0].value);
  const [periodLabel, setPeriodLabel] = useState("AY 2026-27");
  const [year, setYear] = useState(2025);

  const [gstEngagementId, setGstEngagementId] = useState<number | "">("");
  const [gstSalesDocId, setGstSalesDocId] = useState<number | "">("");
  const [gstPurchaseDocId, setGstPurchaseDocId] = useState<number | "">("");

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
        engagement_type: engagementType,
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

  async function handleRunGST(e: React.FormEvent) {
    e.preventDefault();
    if (!gstEngagementId) return;
    setError("");
    setResult("");
    try {
      const engagement = engagements.find((eng) => eng.id === gstEngagementId);
      const res = await api.runGST(
        gstEngagementId,
        engagement?.period_label || "",
        gstSalesDocId || null,
        gstPurchaseDocId || null
      );
      setResult(
        `GST report generated: ${res.report_path}` +
          (res.errors.length ? ` — warnings: ${res.errors.join("; ")}` : "")
      );
      if (res.gst_computation_id) {
        window.open(api.downloadReportUrl(res.gst_computation_id), "_blank");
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
        <p>What does this client need done? Pick the service and the period it covers.</p>
        <form onSubmit={handleNewEngagement} className="form-row">
          <select value={engagementType} onChange={(e) => setEngagementType(e.target.value)}>
            {ENGAGEMENT_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
          <input
            placeholder="Period (e.g. AY 2026-27, Jul-2026)"
            value={periodLabel}
            onChange={(e) => setPeriodLabel(e.target.value)}
          />
          <button type="submit">Create engagement</button>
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
            <option value="sales_invoice">Sales invoice (GST)</option>
            <option value="purchase_invoice">Purchase invoice (GST)</option>
            <option value="gst_invoice">GST invoice (other)</option>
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
                      {engagements
                        .filter((eng) => SCHEDULE_FA_RUNNABLE_TYPES.has(eng.engagement_type))
                        .map((eng) => (
                          <option key={eng.id} value={eng.id}>
                            {eng.period_label} ({eng.engagement_type})
                          </option>
                        ))}
                    </select>
                    {engagements.length > 0 &&
                      engagements.every((eng) => !SCHEDULE_FA_RUNNABLE_TYPES.has(eng.engagement_type)) && (
                        <span className="hint">
                          No Income Tax engagement yet — GST Return has its own "Run GST" section below.
                        </span>
                      )}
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

      <div className="card">
        <h3>Run GST</h3>
        <p>
          Pick a GST Return engagement and up to two uploaded invoice documents
          (sales and/or purchase) to compute liability, ITC eligibility, and
          generate a summary workbook for that period.
        </p>
        <form onSubmit={handleRunGST} className="form-row">
          <select
            value={gstEngagementId}
            onChange={(e) => setGstEngagementId(e.target.value ? Number(e.target.value) : "")}
            required
          >
            <option value="" disabled>
              GST engagement...
            </option>
            {engagements
              .filter((eng) => eng.engagement_type === GST_ENGAGEMENT_TYPE)
              .map((eng) => (
                <option key={eng.id} value={eng.id}>
                  {eng.period_label}
                </option>
              ))}
          </select>
          <select
            value={gstSalesDocId}
            onChange={(e) => setGstSalesDocId(e.target.value ? Number(e.target.value) : "")}
          >
            <option value="">Sales invoice doc (optional)</option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_filename}
              </option>
            ))}
          </select>
          <select
            value={gstPurchaseDocId}
            onChange={(e) => setGstPurchaseDocId(e.target.value ? Number(e.target.value) : "")}
          >
            <option value="">Purchase invoice doc (optional)</option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_filename}
              </option>
            ))}
          </select>
          <button type="submit" disabled={!gstEngagementId || (!gstSalesDocId && !gstPurchaseDocId)}>
            Run GST
          </button>
        </form>
        {engagements.length > 0 && engagements.every((eng) => eng.engagement_type !== GST_ENGAGEMENT_TYPE) && (
          <span className="hint">No GST Return engagement yet — create one above first.</span>
        )}
      </div>
    </div>
  );
}
