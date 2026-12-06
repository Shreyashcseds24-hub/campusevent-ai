const BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options.headers || {}),
    },
    ...options,
  });
  const text = await res.text();
  let data;
  try { data = text ? JSON.parse(text) : null; } catch { data = { raw: text }; }
  if (!res.ok) {
    const msg = data?.detail || data?.message || `Request failed (${res.status})`;
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data;
}

export const api = {
  health: () => request('/health'),
  stats: () => request('/api/dashboard/stats'),
  integrations: () => request('/api/integrations/status'),
  listEvents: (status) => request(`/api/events${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  getEvent: (id) => request(`/api/events/${id}`),
  createEvent: (payload) => request('/api/events', { method: 'POST', body: JSON.stringify(payload) }),
  planEvent: (id) => request(`/api/events/${id}/plan`, { method: 'POST' }),
  getWorkflow: (id) => request(`/api/events/${id}/workflow`),
  getProposal: (id) => request(`/api/events/${id}/proposal`),
  approve: (id, payload) => request(`/api/events/${id}/approve`, { method: 'POST', body: JSON.stringify(payload) }),
  reject: (id, payload) => request(`/api/events/${id}/reject`, { method: 'POST', body: JSON.stringify(payload) }),
  requestRevision: (id, payload) => request(`/api/events/${id}/revision`, { method: 'POST', body: JSON.stringify(payload) }),
  listDocuments: () => request('/api/documents'),
  uploadDocument: (file, docType) => {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('doc_type', docType);
    return request('/api/documents/upload', { method: 'POST', body: fd });
  },
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: 'DELETE' }),
  reindexDocument: (id) => request(`/api/documents/${id}/reindex`, { method: 'POST' }),
  searchKnowledge: (payload) => request('/api/knowledge/search', { method: 'POST', body: JSON.stringify(payload) }),
  n8nLogs: () => request('/api/n8n/logs'),
};
