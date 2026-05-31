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
  metadataSuggestion: (filename) => request(`/api/metadata-suggestions/${encodeURIComponent(filename)}`),
  queueMetadataSuggestion: (filename, force = false) => request(`/api/metadata-suggestions/${encodeURIComponent(filename)}/queue`, {
    method: 'POST',
    body: JSON.stringify({ force }),
  }),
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
  aiProposalConfig: () => request('/api/ai-proposals/config'),
  modelSessionStatus: () => request('/api/model-session/status'),
  startModelSession: (mode) => request('/api/model-session/start', {
    method: 'POST',
    body: JSON.stringify({ mode }),
  }),
  endModelSession: () => request('/api/model-session/end', { method: 'POST' }),
  aiProposalQueue: ({ status, filename, limit } = {}) => {
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    if (filename) params.set('filename', filename);
    if (limit) params.set('limit', String(limit));
    const query = params.toString();
    return request(`/api/ai-proposals/queue${query ? `?${query}` : ''}`);
  },
  aiProposalPrompts: (filename) => request(`/api/ai-proposals/prompts/${encodeURIComponent(filename)}`),
  generateAiProposals: (payload) => request('/api/ai-proposals/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  acceptAiProposal: (proposalId) => request(`/api/ai-proposals/${encodeURIComponent(proposalId)}/accept`, { method: 'POST' }),
  rejectAiProposal: (proposalId, reason = 'user_rejected') => request(`/api/ai-proposals/${encodeURIComponent(proposalId)}/reject`, {
    method: 'POST',
    body: JSON.stringify({ reason }),
  }),
  adjustAiProposalBox: (proposalId, boxXyxy) => request(`/api/ai-proposals/${encodeURIComponent(proposalId)}/box`, {
    method: 'POST',
    body: JSON.stringify({ box_xyxy: boxXyxy }),
  }),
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
  runMixedYoloExport: () => request('/api/export/yolo-mixed', { method: 'POST' }),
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
  syntheticStatus: () => request('/api/synthetic/status'),
  syntheticCleanupPreview: ({ alpha_threshold = 16, padding = 8 } = {}) => {
    const params = new URLSearchParams({
      alpha_threshold: String(alpha_threshold),
      padding: String(padding),
    });
    return request(`/api/synthetic/foreground-cleanup-preview?${params.toString()}`);
  },
  generateSynthetic: (payload) => request('/api/synthetic/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  syntheticTransformPreview: (payload) => request('/api/synthetic/transform-preview', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  promoteSyntheticImage: (filename) => request(`/api/synthetic/generated/${encodeURIComponent(filename)}/promote`, { method: 'POST' }),
  rejectSyntheticImage: (filename) => request(`/api/synthetic/generated/${encodeURIComponent(filename)}/reject`, { method: 'POST' }),
  resetSyntheticImageDecision: (filename) => request(`/api/synthetic/generated/${encodeURIComponent(filename)}/reset`, { method: 'POST' }),
  promoteVisibleSyntheticImages: (filenames) => request('/api/synthetic/promote-visible', {
    method: 'POST',
    body: JSON.stringify({ filenames }),
  }),
  cleanSyntheticCutouts: (payload) => request('/api/synthetic/clean-cutouts', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  cleanSyntheticCutout: (filename, payload) => request(`/api/synthetic/foregrounds/${encodeURIComponent(filename)}/clean`, {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  resetSyntheticCutout: (filename) => request(`/api/synthetic/foregrounds/${encodeURIComponent(filename)}/clean`, {
    method: 'DELETE',
  }),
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
