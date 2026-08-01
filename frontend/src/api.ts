const TOKEN_KEY = "ca_firm_token";

export function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`/api${path}`, { ...options, headers });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(detail.detail || `Request failed: ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface Client {
  id: number;
  full_name: string;
  email: string;
  phone?: string | null;
  pan?: string | null;
  address_line1?: string | null;
  address_line2?: string | null;
  city?: string | null;
  state?: string | null;
  postal_code?: string | null;
  country?: string | null;
  created_at: string;
}

export interface EngagementItem {
  id: number;
  client_id: number;
  engagement_type: string;
  period_label?: string | null;
  status: string;
  created_at: string;
}

export interface DocumentItem {
  id: number;
  client_id: number;
  original_filename: string;
  doc_type: string;
  status: string;
  uploaded_at: string;
}

export const ENGAGEMENT_TYPES: { value: string; label: string }[] = [
  { value: "income_tax_return", label: "Income Tax Return (Schedule FA / Capital Gains)" },
  { value: "gst_return", label: "GST Return" },
  { value: "tds_return", label: "TDS Return" },
  { value: "bookkeeping", label: "Bookkeeping" },
  { value: "statutory_audit", label: "Statutory Audit" },
  { value: "advisory", label: "Advisory" },
  { value: "other", label: "Other" },
];

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; token_type: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  register: (full_name: string, email: string, password: string) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    }),

  listClients: () => request<Client[]>("/clients/"),

  createClient: (data: Partial<Client> & { full_name: string; email: string }) =>
    request<Client>("/clients/", { method: "POST", body: JSON.stringify(data) }),

  listEngagements: (clientId: number) =>
    request<EngagementItem[]>(`/engagements/client/${clientId}`),

  createEngagement: (data: {
    client_id: number;
    engagement_type: string;
    period_label?: string;
  }) => request<EngagementItem>("/engagements/", { method: "POST", body: JSON.stringify(data) }),

  listDocuments: (clientId: number) =>
    request<DocumentItem[]>(`/documents/client/${clientId}`),

  uploadDocument: (clientId: number, docType: string, file: File) => {
    const form = new FormData();
    form.append("client_id", String(clientId));
    form.append("doc_type", docType);
    form.append("file", file);
    return request<DocumentItem>("/documents/upload", { method: "POST", body: form });
  },

  runScheduleFA: (documentId: number, engagementId: number, year: number) =>
    request<{
      schedule_fa_computation_id: number | null;
      capital_gains_computation_id: number | null;
      report_path: string;
      errors: string[];
    }>("/tax/schedule-fa/run", {
      method: "POST",
      body: JSON.stringify({ document_id: documentId, engagement_id: engagementId, year }),
    }),

  runGST: (
    engagementId: number,
    periodLabel: string,
    salesDocumentId: number | null,
    purchaseDocumentId: number | null
  ) =>
    request<{
      gst_computation_id: number | null;
      report_path: string;
      errors: string[];
    }>("/tax/gst/run", {
      method: "POST",
      body: JSON.stringify({
        engagement_id: engagementId,
        period_label: periodLabel,
        sales_document_id: salesDocumentId,
        purchase_document_id: purchaseDocumentId,
      }),
    }),

  downloadReportUrl: (computationId: number) => `/api/tax/report/${computationId}/download`,

  chat: (question: string) =>
    request<{ answer: string; sources: string[] }>("/chat/", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
};
