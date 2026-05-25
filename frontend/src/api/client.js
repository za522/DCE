const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.detail || data?.error || `Request failed: ${response.status}`);
  }
  return data;
}

export const api = {
  status: () => request('/api/status'),
  curatedPositive: () => request('/api/images/curated-positive'),
  annotations: (filename) => request(`/api/annotations/${encodeURIComponent(filename)}`),
  metadata: (filename) => request(`/api/metadata/${encodeURIComponent(filename)}`),
  propose: (payload) => request('/api/sam2/propose', { method: 'POST', body: JSON.stringify(payload) }),
  accept: (filename, proposalId) => request(`/api/annotations/${encodeURIComponent(filename)}/accept`, {
    method: 'POST',
    body: JSON.stringify({ proposal_id: proposalId }),
  }),
  deleteAnnotation: (annotationId) => request(`/api/annotations/${annotationId}`, { method: 'DELETE' }),
  replace: (annotationId, filename, proposalId) => request(`/api/annotations/${annotationId}/replace`, {
    method: 'POST',
    body: JSON.stringify({ filename, proposal_id: proposalId }),
  }),
};

export function imageUrl(filename) {
  return `${API_BASE}/api/images/${encodeURIComponent(filename)}/file`;
}
