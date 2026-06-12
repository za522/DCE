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
    const detail = data?.detail || data?.error;
    throw new Error(typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : `Request failed: ${response.status}`);
  }
  return data;
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({
      filename: file.name,
      data_base64: String(reader.result || '').split(',', 2)[1] || '',
    });
    reader.onerror = () => reject(reader.error || new Error(`Could not read ${file.name}`));
    reader.readAsDataURL(file);
  });
}

async function uploadRequest(path, files, extra = {}, onProgress = null) {
  const fileList = Array.from(files || []);
  const payload = [];
  for (let index = 0; index < fileList.length; index += 1) {
    payload.push(await fileToBase64(fileList[index]));
    onProgress?.({ done: index + 1, total: fileList.length, phase: 'reading' });
  }
  onProgress?.({ done: fileList.length, total: fileList.length, phase: 'uploading' });
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ files: payload, ...extra }),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail || data?.error;
    throw new Error(typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : `Request failed: ${response.status}`);
  }
  onProgress?.({ done: fileList.length, total: fileList.length, phase: 'complete' });
  return data;
}

function uploadBatchId() {
  const stamp = new Date().toISOString().replace(/\D/g, '').slice(0, 14);
  const suffix = Math.random().toString(16).slice(2, 10);
  return `upload_photo_${stamp}_${suffix}`;
}

function chunkFiles(files, chunkSize) {
  const fileList = Array.from(files || []);
  const chunks = [];
  for (let index = 0; index < fileList.length; index += chunkSize) {
    chunks.push(fileList.slice(index, index + chunkSize));
  }
  return chunks;
}

async function uploadImagesChunked(files, onProgress = null) {
  const fileList = Array.from(files || []);
  if (fileList.length <= 20) {
    return uploadRequest('/api/uploads/images', fileList, {}, onProgress);
  }
  const batchId = uploadBatchId();
  const chunks = chunkFiles(fileList, 12);
  const merged = { ok: true, batch_id: batchId, uploaded: 0, skipped: [], items: [] };
  let completedFiles = 0;
  for (let chunkIndex = 0; chunkIndex < chunks.length; chunkIndex += 1) {
    const chunk = chunks[chunkIndex];
    const result = await uploadRequest(
      '/api/uploads/images',
      chunk,
      { batch_id: batchId },
      (progress) => {
        const doneInChunk = progress.phase === 'complete' ? chunk.length : progress.done || 0;
        onProgress?.({
          done: Math.min(fileList.length, completedFiles + doneInChunk),
          total: fileList.length,
          phase: progress.phase === 'uploading' ? `uploading chunk ${chunkIndex + 1}/${chunks.length}` : progress.phase,
        });
      },
    );
    completedFiles += chunk.length;
    merged.uploaded += result.uploaded || 0;
    merged.skipped.push(...(result.skipped || []));
    merged.items.push(...(result.items || []));
    onProgress?.({ done: completedFiles, total: fileList.length, phase: `chunk ${chunkIndex + 1}/${chunks.length} complete` });
  }
  onProgress?.({ done: fileList.length, total: fileList.length, phase: 'complete' });
  return merged;
}

export const api = {
  status: () => request('/api/status'),
  datasetState: () => request('/api/dataset/state'),
  batchValidationSummary: () => request('/api/dataset/batch-validation-summary'),
  batchLlmSummaries: () => request('/api/dataset/batch-llm-summaries'),
  generateBatchLlmSummary: (batchKey, force = false) => request(`/api/dataset/batch-llm-summaries/${encodeURIComponent(batchKey)}`, {
    method: 'POST',
    body: JSON.stringify({ force }),
  }),
  deleteDatasetImage: (filename) => request(`/api/dataset/images/${encodeURIComponent(filename)}`, { method: 'DELETE' }),
  metadataFileDiagnostics: () => request('/api/dataset/diagnostics/metadata-files'),
  annotationClasses: () => request('/api/annotation-classes'),
  createAnnotationClass: (name) => request('/api/annotation-classes', {
    method: 'POST',
    body: JSON.stringify({ name }),
  }),
  curatedPositive: () => request('/api/images/curated-positive'),
  imagesByStage: (stage) => request(`/api/images?stage=${encodeURIComponent(stage)}`),
  annotations: (filename) => request(`/api/annotations/${encodeURIComponent(filename)}`),
  metadata: (filename) => request(`/api/metadata/${encodeURIComponent(filename)}`),
  metadataEnrichmentStatus: () => request('/api/metadata-enrichment/status'),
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
  logSam2ReviewEvent: (payload) => request('/api/sam2/review-event', { method: 'POST', body: JSON.stringify(payload) }),
  sam2ReviewSummary: () => request('/api/sam2/review-summary'),
  logAnnotationSession: (session) => request('/api/annotation-sessions', {
    method: 'POST',
    body: JSON.stringify({ session }),
  }),
  metadataReviewSummary: () => request('/api/metadata/review-summary'),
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
  accept: (filename, proposalId, proposal = null, interaction = null, categoryName = 'vape') => request(`/api/annotations/${encodeURIComponent(filename)}/accept`, {
    method: 'POST',
    body: JSON.stringify({ ...(proposalId ? { proposal_id: proposalId } : { proposal }), interaction, category_name: categoryName }),
  }),
  deleteAnnotation: (annotationId) => request(`/api/annotations/${annotationId}`, { method: 'DELETE' }),
  updateAnnotationGeometry: (annotationId, payload) => request(`/api/annotations/${annotationId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  }),
  replace: (annotationId, filename, proposalId, categoryName = 'vape') => request(`/api/annotations/${annotationId}/replace`, {
    method: 'POST',
    body: JSON.stringify({ filename, proposal_id: proposalId, category_name: categoryName }),
  }),
  approveReviewImage: (filename, imageCategory) => request(`/api/curation/${encodeURIComponent(filename)}/approve`, {
    method: 'POST',
    body: JSON.stringify({ image_category: imageCategory }),
  }),
  rejectReviewImage: (filename) => request(`/api/curation/${encodeURIComponent(filename)}/reject`, { method: 'POST' }),
  reclassifyCuratedImage: (filename, imageCategory) => request(`/api/curated/${encodeURIComponent(filename)}/reclassify`, {
    method: 'POST',
    body: JSON.stringify({ image_category: imageCategory }),
  }),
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
  uploadRealImages: (files, onProgress) => uploadImagesChunked(files, onProgress),
  uploadRealVideos: (files, settings, onProgress) => uploadRequest('/api/uploads/videos', files, settings, onProgress),
  syntheticStatus: () => request('/api/synthetic/status'),
  syntheticAssets: () => request('/api/synthetic/assets'),
  uploadSyntheticForegrounds: (files) => uploadRequest('/api/synthetic/assets/foregrounds/upload', files),
  uploadSyntheticBackgrounds: (files) => uploadRequest('/api/synthetic/assets/backgrounds/upload', files),
  importUavvasteBackgrounds: () => request('/api/synthetic/assets/backgrounds/import-uavvaste', { method: 'POST', body: JSON.stringify({}) }),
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
  return `${API_BASE}/api/images/${encodeURIComponent(filename)}/file?v=highres-display-v1`;
}

export function thumbnailUrl(filename, stage = 'curated') {
  if (stage && stage !== 'curated') {
    return `${API_BASE}/api/images/${encodeURIComponent(stage)}/${encodeURIComponent(filename)}/thumbnail`;
  }
  return `${API_BASE}/api/images/${encodeURIComponent(filename)}/thumbnail`;
}
