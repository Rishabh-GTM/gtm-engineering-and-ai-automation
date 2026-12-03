// One interface, two implementations: the live FastAPI backend and an in-browser Demo / Mock mode.
import { mockApi } from "./mock";

export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const KEY = import.meta.env.VITE_FRONTEND_API_KEY || "dev-frontend-key";
export const FORCE_MOCK = import.meta.env.VITE_MOCK === "1";

async function req(path, { method = "GET", body, form, user = "operator@example.com" } = {}) {
  const headers = { "X-API-Key": KEY, "X-User": user };
  if (body) headers["Content-Type"] = "application/json";
  const r = await fetch(`${API_URL}${path}`, { method, headers, body: form || (body ? JSON.stringify(body) : undefined) });
  const text = await r.text();
  const data = text ? JSON.parse(text) : null;
  if (!r.ok) {
    const detail = data?.detail;
    const msg = typeof detail === "string" ? detail : detail?.error || JSON.stringify(detail || data);
    const err = new Error(`HTTP ${r.status}: ${msg}`);
    err.status = r.status;
    throw err;
  }
  return data;
}

export const liveApi = {
  mode: "live",
  health: () => req("/health"),
  listOpportunities: () => req("/api/opportunities"),
  getOpportunity: (id) => req(`/api/opportunities/${id}`),
  createOpportunity: (body) => req("/api/opportunities", { method: "POST", body }),
  uploadDocument: (id, file) => {
    const form = new FormData();
    form.append("file", file);
    return req(`/api/opportunities/${id}/documents`, { method: "POST", form });
  },
  extract: (id) => req(`/api/opportunities/${id}/extract`, { method: "POST" }),
  saveDraft: (id, draft) => req(`/api/opportunities/${id}/draft`, { method: "PUT", body: { draft } }),
  confirm: (id) => req(`/api/opportunities/${id}/confirm`, { method: "POST" }),
  prospectus: (id) => req(`/api/opportunities/${id}/prospectus`, { method: "POST" }),
  decide: (id, decision, notes) => req(`/api/opportunities/${id}/decision`, { method: "POST", body: { decision, notes }, user: "reviewer@example.com" }),
  handoff: (id) => req(`/api/opportunities/${id}/handoff`, { method: "POST" }),
  reopen: (id) => req(`/api/opportunities/${id}/reopen`, { method: "POST" }),
  job: (id) => req(`/api/jobs/${id}`),
  audit: (id) => req(`/api/audit?entity=opportunity&entity_id=${id}`),
  suppliers: () => req("/api/suppliers"),
  addSupplier: (body) => req("/api/suppliers", { method: "POST", body }),
};

export async function detectApi() {
  if (FORCE_MOCK) return mockApi;
  try {
    await liveApi.health();
    return liveApi;
  } catch {
    return mockApi;
  }
}

export { mockApi };

export async function waitForJob(api, jobId, onTick, timeoutMs = 120000) {
  const t0 = Date.now();
  for (;;) {
    const j = await api.job(jobId);
    onTick?.(j);
    if (j.status === "done" || j.status === "failed") return j;
    if (Date.now() - t0 > timeoutMs) throw new Error("Timed out waiting for the AI agent. Is the worker running?");
    await new Promise((r) => setTimeout(r, 1500));
  }
}
