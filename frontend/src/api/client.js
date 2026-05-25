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
  datasetState: () => request('/api/dataset/state'),
  metadataFileDiagnostics: () => request('/api/dataset/diagnostics/metadata-files'),
  curatedPositive: () => request('/api/images/curated-positive'),
  imagesByStage: (stage) => request(`/api/images?stage=${encodeURIComponent(stage)}`),
  annotations: (filename) => request(`/api/annotations/${encodeURIComponent(filename)}`),
  metadata: (filename) => request(`/api/metadata/${encodeURIComponent(filename)}`),
  metadataCoverage: () => request('/api/metadata/coverage/summary'),
  updateMetadata: (filename, updates) => request(`/api/metadata/${encodeURIComponent(filename)}`, {
    method: 'PATCH',
    body: JSON.stringify({ updates }),
  }),
  updateMetadataBatch: ({ filenames, updates, overwrite }) => request('/api/metadata/batch/apply', {
    method: 'PATCH',
    body: JSON.stringify({ filenames, updates, overwrite }),
  }),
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
  approveReviewImage: (filename, imageCategory) => request(`/api/curation/${encodeURIComponent(filename)}/approve`, {
    method: 'POST',
    body: JSON.stringify({ image_category: imageCategory }),
  }),
  rejectReviewImage: (filename) => request(`/api/curation/${encodeURIComponent(filename)}/reject`, { method: 'POST' }),
  exportStatus: () => request('/api/export/status'),
  runAnnotationAudit: () => request('/api/audit/annotations', { method: 'POST' }),
  runDuplicateAudit: () => request('/api/audit/duplicates', { method: 'POST' }),
  runYoloExport: () => request('/api/export/yolo', { method: 'POST' }),
  runManifestExport: () => request('/api/export/manifest', { method: 'POST' }),
  runDatasetReport: () => request('/api/report/dataset', { method: 'POST' }),
  collectionConfig: () => request('/api/collection/config'),
  querySuggestions: ({ category, prompt, provider }) => request('/api/collection/query-suggestions', {
    method: 'POST',
    body: JSON.stringify({ category, prompt, provider }),
  }),
  scrapeAndIngest: (payload) => request('/api/collection/scrape-and-ingest', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  forceIngestDuplicate: (payload) => request('/api/collection/force-ingest', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  collectionLastRun: () => request('/api/collection/last-run'),
};

export function imageUrl(filename, stage = 'curated') {
  if (stage && stage !== 'curated') {
    return `${API_BASE}/api/images/${encodeURIComponent(stage)}/${encodeURIComponent(filename)}/file`;
  }
  return `${API_BASE}/api/images/${encodeURIComponent(filename)}/file`;
}

export function thumbnailUrl(filename, stage = 'curated') {
  if (stage && stage !== 'curated') {
    return `${API_BASE}/api/images/${encodeURIComponent(stage)}/${encodeURIComponent(filename)}/thumbnail`;
  }
  return `${API_BASE}/api/images/${encodeURIComponent(filename)}/thumbnail`;
}
