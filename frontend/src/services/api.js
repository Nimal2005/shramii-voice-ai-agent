const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  return res.json();
}

export const api = {
  getOverview: () => request("/analytics/overview"),
  getCallsAnalytics: () => request("/analytics/calls"),
  getTechAnalytics: () => request("/analytics/technicians"),
  getCustomers: () => request("/customers"),
  getAppointments: () => request("/appointments"),
  getTechnicians: () => request("/technicians"),
  getSchedule: () => request("/schedule"),
  assignSchedule: (body) => request("/schedule/assign", { method: "POST", body: JSON.stringify(body) }),
  getWaitingList: () => request("/waiting-list"),
  getHandoffs: (priority = "ALL") => request(`/handoffs?priority=${encodeURIComponent(priority)}`),
  resolveHandoff: (id, body) => request(`/handoffs/${id}/resolve`, { method: "PATCH", body: JSON.stringify(body) }),
  runAgents: (body) => request("/agents/run", { method: "POST", body: JSON.stringify(body) }),
  getAgentStatus: () => request("/agents/status"),
  getExecutions: () => request("/agents/executions"),
  queryRag: (question) => request("/rag/query", { method: "POST", body: JSON.stringify({ question }) }),
  getRagDocs: () => request("/rag/documents"),
  runTests: () => request("/tests/run", { method: "POST" }),
};
