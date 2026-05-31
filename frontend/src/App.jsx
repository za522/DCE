import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AlertCircle, Database, Loader2, Power } from 'lucide-react';
import { api } from './api/client.js';
import ImageList from './components/ImageList.jsx';
import ImageCanvas from './components/ImageCanvas.jsx';
import AnnotationPanel from './components/AnnotationPanel.jsx';
import MetadataPanel from './components/MetadataPanel.jsx';
import CoverageDashboard from './components/CoverageDashboard.jsx';
import EmptyWorkspace from './components/EmptyWorkspace.jsx';
import CurationPanel from './components/CurationPanel.jsx';
import AuditExportPanel from './components/AuditExportPanel.jsx';
import ImageCollectionPanel from './components/ImageCollectionPanel.jsx';
import PipelineOverview from './components/PipelineOverview.jsx';
import AiProposalPanel from './components/AiProposalPanel.jsx';

const EMPTY_IMAGES = { all: [], annotated: [], unannotated: [], counts: {} };

function MiniMetric({ label, value }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value ?? 0}</strong>
    </div>
  );
}

function StatusSummary({ title, children }) {
  return (
    <section className="local-status-summary">
      <h2>{title}</h2>
      <div className="pipeline-metrics">{children}</div>
    </section>
  );
}

function resultStatus(result) {
  if (!result) return 'Not run this session';
  return result.ok ? `Passed (${result.returncode})` : `Failed (${result.returncode ?? 'n/a'})`;
}

export default function App() {
  const [status, setStatus] = useState(null);
  const [datasetState, setDatasetState] = useState(null);
  const [metadataDiagnostics, setMetadataDiagnostics] = useState(null);
  const [view, setView] = useState('home');
  const [images, setImages] = useState(EMPTY_IMAGES);
  const [reviewImages, setReviewImages] = useState([]);
  const [selectedReviewImage, setSelectedReviewImage] = useState(null);
  const [selectedImage, setSelectedImage] = useState(null);
  const [annotations, setAnnotations] = useState([]);
  const [metadata, setMetadata] = useState(null);
  const [metadataOptions, setMetadataOptions] = useState({});
  const [metadataSuggestion, setMetadataSuggestion] = useState(null);
  const [coverage, setCoverage] = useState(null);
  const [exportAvailability, setExportAvailability] = useState(null);
  const [scriptResults, setScriptResults] = useState({});
  const [runningScript, setRunningScript] = useState(null);
  const [collectionConfig, setCollectionConfig] = useState(null);
  const [collectionLastRun, setCollectionLastRun] = useState(null);
  const [syntheticStatus, setSyntheticStatus] = useState(null);
  const [syntheticCleanupPreview, setSyntheticCleanupPreview] = useState(null);
  const [syntheticTransformPreview, setSyntheticTransformPreview] = useState(null);
  const [querySuggestions, setQuerySuggestions] = useState(null);
  const [aiProposalConfig, setAiProposalConfig] = useState(null);
  const [aiProposalQueue, setAiProposalQueue] = useState(null);
  const [aiPromptPlan, setAiPromptPlan] = useState(null);
  const [aiLastGenerateResult, setAiLastGenerateResult] = useState(null);
  const [modelSession, setModelSession] = useState(null);
  const [showDinoBoxes, setShowDinoBoxes] = useState(false);
  const [point, setPoint] = useState(null);
  const [proposal, setProposal] = useState(null);
  const [proposalId, setProposalId] = useState(null);
  const [selectedAnnotationId, setSelectedAnnotationId] = useState(null);
  const [replaceMode, setReplaceMode] = useState(false);
  const [imageSize, setImageSize] = useState({ naturalWidth: 0, naturalHeight: 0, displayWidth: 0, displayHeight: 0 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [filterText, setFilterText] = useState('');
  const [autoAdvanceAfterAccept, setAutoAdvanceAfterAccept] = useState(false);
  const [showPostAcceptActions, setShowPostAcceptActions] = useState(false);
  const queuedMetadataImages = useRef(new Set());

  const filteredImages = useMemo(() => {
    const query = filterText.trim().toLowerCase();
    const filter = (items) => query
      ? items.filter((image) => image.filename.toLowerCase().includes(query))
      : items;
    const unannotated = filter(images.unannotated || []);
    const annotated = filter(images.annotated || []);
    return {
      ...images,
      unannotated,
      annotated,
      all: [...unannotated, ...annotated],
    };
  }, [filterText, images]);

  async function refreshPools(keepSelection = true) {
    const [statusData, imageData, coverageData] = await Promise.all([
      api.status(),
      api.curatedPositive(),
      api.metadataCoverage(),
    ]);
    const stateData = statusData.dataset_state || await api.datasetState();
    setStatus(statusData);
    setDatasetState(stateData);
    setImages(imageData);
    setCoverage(coverageData);
    api.metadataFileDiagnostics().then(setMetadataDiagnostics).catch(() => {});
    if (selectedImage && keepSelection) {
      const refreshed = imageData.all.find((item) => item.filename === selectedImage.filename);
      if (refreshed) setSelectedImage(refreshed);
      else setSelectedImage(null);
    }
    return { statusData, imageData, coverageData, stateData };
  }

  async function refreshReviewImages(keepSelection = true) {
    const data = await api.imagesByStage('review');
    const nextImages = data.images || [];
    setReviewImages(nextImages);
    if (selectedReviewImage && keepSelection) {
      const refreshed = nextImages.find((item) => item.filename === selectedReviewImage.filename);
      if (refreshed) setSelectedReviewImage(refreshed);
      else setSelectedReviewImage(nextImages[0] || null);
    }
    return nextImages;
  }

  async function refreshExportStatus() {
    const data = await api.exportStatus();
    setExportAvailability(data);
    return data;
  }

  async function refreshCollectionStatus() {
    const [configData, lastRunData, syntheticData] = await Promise.all([
      api.collectionConfig(),
      api.collectionLastRun(),
      api.syntheticStatus().catch(() => null),
    ]);
    setCollectionConfig(configData);
    setCollectionLastRun(lastRunData?.ok === false ? null : lastRunData);
    setSyntheticStatus(syntheticData);
    return { configData, lastRunData, syntheticData };
  }

  const refreshSyntheticCleanupPreview = useCallback(async (payload = {}) => {
    try {
      const data = await api.syntheticCleanupPreview(payload);
      setSyntheticCleanupPreview(data);
      return data;
    } catch (err) {
      setError(err.message);
      return null;
    }
  }, []);

  async function refreshAiProposalStatus(filename = selectedImage?.filename) {
    const [configData, queueData, promptData, sessionData] = await Promise.all([
      api.aiProposalConfig(),
      api.aiProposalQueue({ limit: 200 }),
      filename ? api.aiProposalPrompts(filename).catch(() => null) : Promise.resolve(null),
      api.modelSessionStatus().catch(() => null),
    ]);
    setAiProposalConfig(configData);
    setAiProposalQueue(queueData);
    setAiPromptPlan(promptData);
    setModelSession(sessionData);
    return { configData, queueData, promptData, sessionData };
  }

  async function loadSelected(filename) {
    if (!filename) return;
    const [annData, metaData, suggestionData] = await Promise.all([
      api.annotations(filename),
      api.metadata(filename).catch(() => ({ metadata: null })),
      api.metadataSuggestion(filename).catch(() => null),
    ]);
    setAnnotations(annData.annotations || []);
    setMetadata(metaData.metadata);
    setMetadataOptions(metaData.options || {});
    setMetadataSuggestion(suggestionData);
  }

  useEffect(() => {
    Promise.all([refreshPools(false), refreshReviewImages(false), refreshExportStatus(), refreshCollectionStatus(), refreshAiProposalStatus(null)]).catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedImage) return;
    setPoint(null);
    setProposal(null);
    setProposalId(null);
    setSelectedAnnotationId(null);
    setReplaceMode(false);
    setShowPostAcceptActions(false);
    setMetadataSuggestion(null);
    loadSelected(selectedImage.filename).catch((err) => setError(err.message));
    refreshAiProposalStatus(selectedImage.filename).catch(() => {});
  }, [selectedImage?.filename]);

  useEffect(() => {
    if (!selectedImage || !metadataSuggestion || !['queued', 'running'].includes(metadataSuggestion.status)) return undefined;
    const filename = selectedImage.filename;
    const timer = window.setInterval(() => {
      api.metadataSuggestion(filename)
        .then(setMetadataSuggestion)
        .catch(() => {});
    }, 2000);
    return () => window.clearInterval(timer);
  }, [metadataSuggestion?.status, selectedImage?.filename]);

  const selectedAnnotation = useMemo(
    () => annotations.find((ann) => ann.id === selectedAnnotationId),
    [annotations, selectedAnnotationId],
  );

  const selectedAiDrafts = useMemo(
    () => selectedImage
      ? (aiProposalQueue?.proposals || []).filter((draft) => (
        draft.filename === selectedImage.filename
        && ['draft', 'needs_review', 'refined'].includes(draft.status)
      ))
      : [],
    [aiProposalQueue, selectedImage],
  );

  const selectedDinoBoxes = useMemo(() => {
    if (!selectedImage) return [];
    const lastResult = (aiLastGenerateResult?.grounding_results || [])
      .find((result) => result.filename === selectedImage.filename);
    if (lastResult?.raw_candidates?.length) return lastResult.raw_candidates;
    if (lastResult?.candidates?.length) return lastResult.candidates;
    return selectedAiDrafts
      .map((draft) => draft.grounding)
      .filter(Boolean);
  }, [aiLastGenerateResult, selectedAiDrafts, selectedImage]);

  const mode = selectedImage ? 'single' : 'empty';
  const activeMode = modelSession?.active_mode && modelSession.active_mode !== 'off' ? modelSession.active_mode : 'off';
  const sam2ModeActive = activeMode === 'sam2';
  const aiModeActive = activeMode === 'grounded_sam2';
  const sessionActive = activeMode !== 'off';

  function maybeQueueMetadataSuggestion(filename = selectedImage?.filename) {
    if (!filename || queuedMetadataImages.current.has(filename)) return Promise.resolve(null);
    queuedMetadataImages.current.add(filename);
    return api.queueMetadataSuggestion(filename)
      .then((result) => {
        if (filename === selectedImage?.filename) {
          setMetadataSuggestion(result);
        }
        return result;
      })
      .catch((err) => {
        queuedMetadataImages.current.delete(filename);
        throw err;
      });
  }

  useEffect(() => {
    if (!selectedImage || view !== 'annotation' || !sessionActive) return;
    if (metadataSuggestion && ['queued', 'running', 'suggested', 'failed'].includes(metadataSuggestion.status)) {
      queuedMetadataImages.current.add(selectedImage.filename);
      return;
    }
    maybeQueueMetadataSuggestion(selectedImage.filename).catch(() => {});
  }, [metadataSuggestion?.status, selectedImage?.filename, sessionActive, view]);

  async function startAnnotationSession(nextMode) {
    setBusy(true);
    setError('');
    setNotice(nextMode === 'sam2' ? 'Starting SAM2 mode...' : 'Starting DINO + SAM2 mode...');
    try {
      const result = await api.startModelSession(nextMode);
      setModelSession(result);
      await refreshAiProposalStatus(selectedImage?.filename);
      await maybeQueueMetadataSuggestion(selectedImage?.filename).catch(() => {});
      setNotice(nextMode === 'sam2'
        ? 'SAM2 mode is warm. Point prompts should now skip model cold start.'
        : 'DINO + SAM2 mode is warm. DINO and SAM2 are preloaded for this annotation session.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function endAnnotationSession() {
    setBusy(true);
    setError('');
    setNotice('Ending model session...');
    try {
      const result = await api.endModelSession();
      setModelSession(result);
      setNotice('Model session ended.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runSam(nextPoint = point) {
    if (!selectedImage || !nextPoint) return;
    setBusy(true);
    setError('');
    try {
      const data = await api.propose({
        filename: selectedImage.filename,
        prompt_type: 'point',
        point: nextPoint,
      });
      setProposal(data.proposal);
      setProposalId(data.proposal_id);
      setShowPostAcceptActions(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function generateAiDrafts() {
    if (!selectedImage) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.generateAiProposals({
        filenames: [selectedImage.filename],
        prompts: aiPromptPlan?.prompts || undefined,
        limit: 1,
      });
      setAiLastGenerateResult(result);
      await refreshAiProposalStatus(selectedImage.filename);
      const count = result.generated ?? 0;
      setShowDinoBoxes(true);
      setNotice(result.message || `Generated ${count} draft proposal(s). Raw DINO boxes and SAM2 draft masks are shown separately on the image.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function acceptAiDraft(proposalId) {
    if (!selectedImage || !proposalId) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api.acceptAiProposal(proposalId);
      await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshAiProposalStatus(selectedImage.filename),
      ]);
      setNotice('AI draft accepted into COCO review annotations.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function acceptAllAiDrafts() {
    if (!selectedImage || selectedAiDrafts.length === 0) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await Promise.all(selectedAiDrafts.map((draft) => api.acceptAiProposal(draft.proposal_id)));
      const [, refreshResult] = await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshAiProposalStatus(selectedImage.filename),
      ]);
      const nextImage = findNextUnannotated(refreshResult.imageData, selectedImage.filename);
      if (nextImage) {
        setSelectedImage(nextImage);
        setAiLastGenerateResult(null);
        setShowDinoBoxes(false);
        setNotice(`Accepted ${selectedAiDrafts.length} AI draft label(s). Advanced to ${nextImage.filename}.`);
      } else {
        setNotice(`Accepted ${selectedAiDrafts.length} AI draft label(s). No unannotated images left.`);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function rejectAiDraft(proposalId) {
    if (!proposalId) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api.rejectAiProposal(proposalId, 'user_rejected');
      await refreshAiProposalStatus(selectedImage?.filename);
      setNotice('AI draft rejected. COCO was not changed.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function rejectAllAiDrafts(proposalIds) {
    if (!selectedImage || !proposalIds?.length) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await Promise.all(proposalIds.map((id) => api.rejectAiProposal(id, 'user_cleared_image_drafts')));
      setAiLastGenerateResult(null);
      setShowDinoBoxes(false);
      await refreshAiProposalStatus(selectedImage.filename);
      setNotice(`Cleared ${proposalIds.length} AI draft proposal(s) for this image. COCO was not changed.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function acceptProposal() {
    if (!selectedImage || !proposalId) return;
    setBusy(true);
    setError('');
    try {
      await api.accept(selectedImage.filename, proposalId);
      const [, refreshResult] = await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
      ]);
      clearPrompt();
      const nextImage = findNextUnannotated(refreshResult.imageData, selectedImage.filename);
      if (autoAdvanceAfterAccept && nextImage) {
        setSelectedImage(nextImage);
        setNotice(`Accepted annotation appended. Advanced to ${nextImage.filename}.`);
        setShowPostAcceptActions(false);
      } else {
        setNotice('Accepted annotation appended.');
        setShowPostAcceptActions(true);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function deleteSelected() {
    if (!selectedAnnotationId || !selectedImage) return;
    setBusy(true);
    setError('');
    try {
      await api.deleteAnnotation(selectedAnnotationId);
      await Promise.all([loadSelected(selectedImage.filename), refreshPools(true)]);
      setSelectedAnnotationId(null);
      setReplaceMode(false);
      setNotice('Annotation deleted.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmReplace() {
    if (!selectedAnnotationId || !selectedImage || !proposalId) return;
    setBusy(true);
    setError('');
    try {
      await api.replace(selectedAnnotationId, selectedImage.filename, proposalId);
      await Promise.all([loadSelected(selectedImage.filename), refreshPools(true)]);
      clearPrompt();
      setSelectedAnnotationId(null);
      setReplaceMode(false);
      setNotice('Annotation replaced.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function saveMetadata(updates) {
    if (!selectedImage) return;
    setBusy(true);
    setError('');
    try {
      const data = await api.updateMetadata(selectedImage.filename, updates);
      setMetadata(data.metadata);
      const suggestionData = await api.metadataSuggestion(selectedImage.filename).catch(() => null);
      setMetadataSuggestion(suggestionData);
      const coverageData = await api.metadataCoverage();
      setCoverage(coverageData);
      setNotice(data.metadata_review_rows_logged
        ? `Metadata saved. Logged ${data.metadata_review_rows_logged} AI-vs-human review row(s).`
        : 'Metadata saved.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function curateReviewImage(image, action, imageCategory = null) {
    if (!image) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      if (action === 'approve') {
        const result = await api.approveReviewImage(image.filename, imageCategory);
        const updated = result.metadata || {};
        setNotice(`Approved ${image.filename}: stage=${updated.curation_stage || 'curated'}, category=${updated.image_category || imageCategory}, object_class=${updated.object_class || 'unknown'}, label_status=${updated.label_status || 'unknown'}.`);
      } else {
        const result = await api.rejectReviewImage(image.filename);
        const updated = result.metadata || {};
        setNotice(`Rejected ${image.filename}: stage=${updated.curation_stage || 'rejected'}, category=${updated.image_category || updated.category || 'unknown'}, local_path=${updated.local_path || 'unknown'}.`);
      }
      const [nextReview] = await Promise.all([
        refreshReviewImages(false),
        refreshPools(true),
      ]);
      const currentIndex = reviewImages.findIndex((item) => item.filename === image.filename);
      const fallback = nextReview[currentIndex] || nextReview[Math.max(0, currentIndex - 1)] || nextReview[0] || null;
      setSelectedReviewImage(fallback);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runExportTask(taskKey) {
    const runners = {
      annotation_audit: api.runAnnotationAudit,
      duplicate_audit: api.runDuplicateAudit,
      yolo_export: api.runYoloExport,
      mixed_yolo_export: api.runMixedYoloExport,
      manifest: api.runManifestExport,
      dataset_report: api.runDatasetReport,
    };
    if (!runners[taskKey]) return;
    setRunningScript(taskKey);
    setError('');
    setNotice('');
    try {
      const result = await runners[taskKey]();
      setScriptResults((current) => ({ ...current, [taskKey]: result }));
      setNotice(`${result.label || taskKey} ${result.ok ? 'completed' : 'failed'} with return code ${result.returncode ?? 'n/a'}.`);
      await refreshPools(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningScript(null);
    }
  }

  async function getQuerySuggestions(payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.querySuggestions(payload);
      setQuerySuggestions(result);
      setNotice(`Generated query suggestions using ${result.mode}.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runCollection(payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.scrapeAndIngest(payload);
      setCollectionLastRun(result);
      await Promise.all([refreshReviewImages(true), refreshPools(true), refreshCollectionStatus()]);
      setNotice(`Collection run accepted ${result.summary?.accepted_into_review || 0} image(s) into Review.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runSyntheticGeneration(payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.generateSynthetic(payload);
      const statusData = await api.syntheticStatus();
      setSyntheticStatus(statusData);
      setNotice(`Generated ${result.generated || 0} synthetic image(s). They are separate from curated real data.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function previewSyntheticTransforms(payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.syntheticTransformPreview(payload);
      setSyntheticTransformPreview(result);
      setNotice(`Prepared ${result.items?.length || 0} transform preview(s). These are temporary and were not added to the dataset.`);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function setSyntheticDecision(action, filenameOrFilenames) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      let result;
      if (action === 'promote') {
        result = await api.promoteSyntheticImage(filenameOrFilenames);
        setNotice(`Promoted ${filenameOrFilenames} into the synthetic YOLO pool.`);
      } else if (action === 'reject') {
        result = await api.rejectSyntheticImage(filenameOrFilenames);
        setNotice(`Rejected ${filenameOrFilenames} from synthetic promotion.`);
      } else if (action === 'reset') {
        result = await api.resetSyntheticImageDecision(filenameOrFilenames);
        setNotice(`Reset synthetic review decision for ${filenameOrFilenames}.`);
      } else if (action === 'promote_visible') {
        result = await api.promoteVisibleSyntheticImages(filenameOrFilenames);
        setNotice(`Promoted ${result.promoted || 0} visible synthetic image(s).`);
      }
      const statusData = await api.syntheticStatus();
      setSyntheticStatus(statusData);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function cleanSyntheticCutouts(payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.cleanSyntheticCutouts(payload);
      const [statusData] = await Promise.all([
        api.syntheticStatus(),
        refreshSyntheticCleanupPreview(payload),
      ]);
      setSyntheticStatus(statusData);
      setNotice(`Cleaned ${result.cleaned || 0} flagged cutout(s). Future synthetic runs will prefer cleaned copies when available.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function cleanSyntheticCutout(filename, payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api.cleanSyntheticCutout(filename, payload);
      const [statusData] = await Promise.all([
        api.syntheticStatus(),
        refreshSyntheticCleanupPreview(payload),
      ]);
      setSyntheticStatus(statusData);
      setNotice(`Cleaned copy saved for ${filename}. Original file was not changed.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function resetSyntheticCutout(filename, payload) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api.resetSyntheticCutout(filename);
      const [statusData] = await Promise.all([
        api.syntheticStatus(),
        refreshSyntheticCleanupPreview(payload),
      ]);
      setSyntheticStatus(statusData);
      setNotice(`Removed cleaned copy for ${filename}. Synthetic generation will use the original.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function forceIngestDuplicate(detail) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.forceIngestDuplicate({
        candidate_path: detail.candidate_path,
        matched: detail,
        category: detail.category || collectionLastRun?.category || 'positive',
      });
      setCollectionLastRun(result.last_run || collectionLastRun);
      await Promise.all([refreshReviewImages(true), refreshPools(true), refreshCollectionStatus()]);
      setNotice(`Force ingested ${result.review_filename} into Review.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function selectSingleImage(image) {
    setSelectedImage(image);
  }

  function clearPrompt() {
    setPoint(null);
    setProposal(null);
    setProposalId(null);
    setShowPostAcceptActions(false);
  }

  function findNextUnannotated(imageData = images, currentFilename = selectedImage?.filename) {
    const list = imageData?.unannotated || [];
    if (list.length === 0) return null;
    return list.find((image) => image.filename !== currentFilename) || list[0] || null;
  }

  function goToNextUnannotated() {
    const nextImage = findNextUnannotated(images);
    if (!nextImage) {
      setNotice('No unannotated images available.');
      return;
    }
    setSelectedImage(nextImage);
    setShowPostAcceptActions(false);
    setNotice(`Selected next unannotated image: ${nextImage.filename}.`);
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>UAVape Dataset Engine</h1>
          <p>From web image collection to SAM-assisted COCO annotation and YOLO-ready export.</p>
        </div>
        <nav className="view-tabs" aria-label="Workspace">
          <button className={view === 'home' ? 'selected' : ''} onClick={() => setView('home')}>Home / Pipeline</button>
          <button className={view === 'collection' ? 'selected' : ''} onClick={() => setView('collection')}>1 Collect</button>
          <button className={view === 'review' ? 'selected' : ''} onClick={() => setView('review')}>2 Review</button>
          <button className={view === 'annotation' ? 'selected' : ''} onClick={() => setView('annotation')}>3 Annotate</button>
          <button className={view === 'audit' ? 'selected' : ''} onClick={() => setView('audit')}>4 Audit / Export</button>
        </nav>
        <div className="status-strip">
          <span>{datasetState?.review?.review_queue_count ?? status?.review_images ?? reviewImages.length} review</span>
          <span><Database size={16} /> {datasetState?.annotation?.curated_positive_count ?? images.counts.all ?? 0} positives</span>
          <span>{datasetState?.annotation?.unannotated_positive_images ?? images.counts.unannotated ?? 0} unannotated</span>
          <span>{datasetState?.annotation?.annotated_positive_images ?? images.counts.annotated ?? 0} annotated</span>
          <span>{datasetState?.coco?.coco_annotations ?? status?.coco_annotations ?? 0} COCO anns</span>
          <span className={status?.sam2?.available ? 'ok' : 'bad'}>{status?.sam2?.available ? 'SAM 2 ready' : 'SAM 2 unavailable'}</span>
        </div>
      </header>

      {error ? <div className="error"><AlertCircle size={18} /> {error}</div> : null}
      {notice ? <div className="notice">{notice}</div> : null}
      {busy ? <div className="busy"><Loader2 size={18} className="spin" /> Working...</div> : null}

      {view === 'home' ? (
        <main className="review-main">
          <section className="workspace">
            <PipelineOverview
              state={datasetState}
              scriptResults={scriptResults}
              diagnostics={metadataDiagnostics}
            />
            <CoverageDashboard coverage={coverage} />
          </section>
        </main>
      ) : null}

      {view === 'annotation' ? (
        <main>
          <ImageList
            images={filteredImages}
            selectedFilename={mode === 'single' ? selectedImage?.filename : null}
            filterText={filterText}
            onFilter={setFilterText}
            onSelect={selectSingleImage}
          />
          <section className="workspace">
            {mode === 'empty' ? <EmptyWorkspace /> : null}
            {mode === 'single' ? (
              <>
                <div className="selected-title">
                  <div>
                    <h2>{selectedImage?.filename || 'No image selected'}</h2>
                    <p>
                      {annotations.length} accepted annotation(s){selectedAnnotation ? ` | selected #${selectedAnnotation.id}` : ''}
                    </p>
                  </div>
                </div>
                <ImageCanvas
                  image={selectedImage}
                  imageSize={imageSize}
                  onImageSize={setImageSize}
                  annotations={annotations}
                  aiDrafts={selectedAiDrafts}
                  dinoBoxes={selectedDinoBoxes}
                  showDinoBoxes={showDinoBoxes}
                  proposal={proposal}
                  point={point}
                  selectedAnnotationId={selectedAnnotationId}
                  onRejectAiDraft={rejectAiDraft}
                  onClickPoint={(nextPoint) => {
                    if (busy || !sam2ModeActive || !status?.sam2?.available) return;
                    setPoint(nextPoint);
                    setProposal(null);
                    setProposalId(null);
                    setShowPostAcceptActions(false);
                    runSam(nextPoint);
                  }}
                  aiDraftEditingEnabled={aiModeActive && !busy}
                  onMoveAiDraft={async (proposalId, boxXyxy) => {
                    if (!aiModeActive || !proposalId) return;
                    setBusy(true);
                    setError('');
                    setNotice('Adjusting AI draft box and rerunning SAM2...');
                    try {
                      await api.adjustAiProposalBox(proposalId, boxXyxy);
                      await refreshAiProposalStatus(selectedImage?.filename);
                      setNotice('AI draft box adjusted. Review the updated mask before accepting.');
                    } catch (err) {
                      setError(err.message);
                    } finally {
                      setBusy(false);
                    }
                  }}
                />
                <MetadataPanel
                  metadata={metadata}
                  options={metadataOptions}
                  suggestionStatus={metadataSuggestion}
                  busy={busy}
                  onSave={saveMetadata}
                  onRefreshSuggestion={() => selectedImage ? api.metadataSuggestion(selectedImage.filename).then(setMetadataSuggestion) : Promise.resolve()}
                onRegenerateSuggestion={() => selectedImage ? api.queueMetadataSuggestion(selectedImage.filename, true).then(setMetadataSuggestion) : Promise.resolve()}
                />
              </>
            ) : null}
            <CoverageDashboard coverage={coverage} />
          </section>
          <aside className="panel">
            {mode === 'empty' ? (
              <section>
                <h2>Controls</h2>
                <p className="muted">Select one image to annotate and review metadata.</p>
              </section>
            ) : null}
            {mode === 'single' ? (
              <section className="model-session-panel tool-panel session-control-panel">
                <div className="tool-panel-heading">
                  <span className="tool-step"><Power size={16} /></span>
                  <div>
                    <h2>Session</h2>
                    <p>Choose one active annotation mode.</p>
                  </div>
                </div>
                <div className={sessionActive ? 'ai-status ok' : 'ai-status warn'}>
                  <strong>{sessionActive ? `${aiModeActive ? 'AI mode' : 'SAM2 mode'} active` : 'No mode active'}</strong>
                  <span>
                    SAM2 {modelSession?.sam2?.running ? 'loaded' : 'cold'}
                    {' | '}
                    DINO {modelSession?.groundingdino?.running ? 'loaded' : 'cold'}
                  </span>
                </div>
                <div className="session-actions">
                  <button className="primary" disabled={busy || sessionActive} onClick={() => startAnnotationSession('sam2')}>Go into SAM2 mode</button>
                  <button className="primary" disabled={busy || sessionActive} onClick={() => startAnnotationSession('grounded_sam2')}>Go into AI mode</button>
                  <button className="secondary danger-soft" disabled={busy || !sessionActive} onClick={endAnnotationSession}>End session</button>
                </div>
              </section>
            ) : null}
            {mode === 'single' && sam2ModeActive ? (
              <div className={sam2ModeActive ? 'tool-panel active-tool' : 'tool-panel'}>
                <div className="tool-panel-heading">
                  <span className="tool-step">2</span>
                  <div>
                    <h2>SAM2</h2>
                    <p>Click-to-mask manual proposals.</p>
                  </div>
                </div>
                <AnnotationPanel
                image={selectedImage}
                annotations={annotations}
                point={point}
                proposal={proposal}
                selectedAnnotationId={selectedAnnotationId}
                replaceMode={replaceMode}
                samAvailable={Boolean(status?.sam2?.available)}
                busy={busy || !sam2ModeActive}
                onAccept={acceptProposal}
                onClear={() => {
                  clearPrompt();
                  setReplaceMode(false);
                }}
                onSelectAnnotation={setSelectedAnnotationId}
                onDelete={deleteSelected}
                onStartReplace={() => {
                  setReplaceMode(true);
                  clearPrompt();
                }}
                onConfirmReplace={confirmReplace}
                autoAdvance={autoAdvanceAfterAccept}
                onToggleAutoAdvance={setAutoAdvanceAfterAccept}
                showPostAcceptActions={showPostAcceptActions}
                canGoNext={Boolean(findNextUnannotated(images))}
                onStayOnImage={() => {
                  setShowPostAcceptActions(false);
                  setNotice('Ready to annotate another vape in this image.');
                }}
                onNextUnannotated={goToNextUnannotated}
              />
              </div>
            ) : null}
            {mode === 'single' && aiModeActive ? (
              <div className={aiModeActive ? 'tool-panel active-tool' : 'tool-panel'}>
                <div className="tool-panel-heading">
                  <span className="tool-step">3</span>
                  <div>
                    <h2>AI Mode</h2>
                    <p>DINO boxes plus SAM2 draft masks.</p>
                  </div>
                </div>
                <AiProposalPanel
                image={selectedImage}
                config={aiProposalConfig}
                queue={aiProposalQueue}
                promptPlan={aiPromptPlan}
                lastGenerateResult={aiLastGenerateResult}
                showDinoBoxes={showDinoBoxes}
                onToggleDinoBoxes={setShowDinoBoxes}
                busy={busy || !aiModeActive}
                onGenerate={generateAiDrafts}
                onRefresh={() => refreshAiProposalStatus(selectedImage?.filename)}
                onAccept={acceptAiDraft}
                onAcceptAll={acceptAllAiDrafts}
                onReject={rejectAiDraft}
                onRejectAll={rejectAllAiDrafts}
              />
              </div>
            ) : null}
          </aside>
        </main>
      ) : null}

      {view === 'review' ? (
        <main className="review-main">
          <section className="workspace">
            <StatusSummary title="Review Status">
              <MiniMetric label="Review queue" value={datasetState?.review?.review_queue_count ?? status?.review_images ?? reviewImages.length} />
              <MiniMetric label="Curated positives" value={datasetState?.review?.curated_positive_count || 0} />
              <MiniMetric label="Curated negatives" value={datasetState?.review?.curated_negative_count || 0} />
              <MiniMetric label="Curated hard negatives" value={datasetState?.review?.curated_hard_negative_count || 0} />
              <MiniMetric label="Rejected files" value={datasetState?.review?.rejected_count || status?.rejected_images || 0} />
            </StatusSummary>
            <CurationPanel
              images={reviewImages}
              selectedImage={selectedReviewImage}
              busy={busy}
              onSelect={setSelectedReviewImage}
              onApprove={(image, imageCategory) => curateReviewImage(image, 'approve', imageCategory)}
              onReject={(image) => curateReviewImage(image, 'reject')}
            />
            <CoverageDashboard coverage={coverage} />
          </section>
        </main>
      ) : null}

      {view === 'audit' ? (
        <main className="review-main">
          <section className="workspace">
            <StatusSummary title="Audit / Export Status">
              <MiniMetric label="COCO images" value={datasetState?.coco?.coco_images || status?.coco_images || 0} />
              <MiniMetric label="COCO annotations" value={datasetState?.coco?.coco_annotations || status?.coco_annotations || 0} />
              <MiniMetric label="YOLO labels / boxes" value={`${datasetState?.audit_export?.yolo_label_file_count || 0} / ${datasetState?.audit_export?.yolo_bbox_count || 0}`} />
              <MiniMetric label="Annotation audit" value={resultStatus(scriptResults.annotation_audit)} />
              <MiniMetric label="Duplicate audit" value={resultStatus(scriptResults.duplicate_audit)} />
              <MiniMetric label="YOLO export" value={resultStatus(scriptResults.yolo_export)} />
            </StatusSummary>
            <AuditExportPanel
              availability={exportAvailability}
              results={scriptResults}
              runningKey={runningScript}
              onRun={runExportTask}
              annotatedImages={images.annotated || []}
              state={datasetState}
            />
          </section>
        </main>
      ) : null}

      {view === 'collection' ? (
        <main className="review-main">
          <section className="workspace">
            <StatusSummary title="Collect Status">
              <MiniMetric label="URLs found last run" value={datasetState?.collect?.last_run_urls_found || 0} />
              <MiniMetric label="Accepted into Review last run" value={datasetState?.collect?.last_run_accepted_into_review || 0} />
              <MiniMetric label="Duplicates skipped last run" value={datasetState?.collect?.last_run_duplicates_skipped || 0} />
              <MiniMetric label="Current Review queue" value={datasetState?.collect?.current_review_queue_count ?? reviewImages.length} />
              <MiniMetric
                label="Review folder vs metadata"
                value={!datasetState ? 'loading' : (datasetState.review.folder_counts.review === datasetState.review.metadata_stage_counts.review ? 'match' : 'mismatch')}
              />
            </StatusSummary>
            <ImageCollectionPanel
              config={collectionConfig}
              lastRun={collectionLastRun}
              synthetic={syntheticStatus}
              state={datasetState}
              busy={busy}
              suggestions={querySuggestions}
              onSuggest={getQuerySuggestions}
              onRun={runCollection}
              onGenerateSynthetic={runSyntheticGeneration}
              onPreviewSyntheticTransforms={previewSyntheticTransforms}
              syntheticTransformPreview={syntheticTransformPreview}
              onSyntheticDecision={setSyntheticDecision}
              onCleanSyntheticCutouts={cleanSyntheticCutouts}
              onCleanSyntheticCutout={cleanSyntheticCutout}
              onResetSyntheticCutout={resetSyntheticCutout}
              onPreviewSyntheticCleanup={refreshSyntheticCleanupPreview}
              syntheticCleanupPreview={syntheticCleanupPreview}
              onRefreshSynthetic={() => api.syntheticStatus().then(setSyntheticStatus)}
              onForceIngest={forceIngestDuplicate}
            />
          </section>
        </main>
      ) : null}
    </div>
  );
}
