import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AlertCircle, Database, Home, Loader2, Power, UploadCloud } from 'lucide-react';
import { api } from './api/client.js';
import ImageList from './components/ImageList.jsx';
import ImageCanvas from './components/ImageCanvas.jsx';
import AnnotationPanel from './components/AnnotationPanel.jsx';
import MetadataPanel, { METADATA_FIELDS } from './components/MetadataPanel.jsx';
import CoverageDashboard from './components/CoverageDashboard.jsx';
import EmptyWorkspace from './components/EmptyWorkspace.jsx';
import CurationPanel from './components/CurationPanel.jsx';
import AuditExportPanel from './components/AuditExportPanel.jsx';
import ImageCollectionPanel from './components/ImageCollectionPanel.jsx';
import PipelineOverview from './components/PipelineOverview.jsx';
import AiProposalPanel from './components/AiProposalPanel.jsx';

const EMPTY_IMAGES = { all: [], annotated: [], unannotated: [], hard_negatives: [], counts: {} };
const PREFETCHABLE_METADATA_STATUSES = new Set(['not_requested', 'failed', 'unknown']);
const DEFAULT_ANNOTATION_CLASSES = [
  { id: 1, name: 'vape', color: '#19e17a' },
  { id: 2, name: 'lighter', color: '#f59e0b' },
];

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

function formatDuration(ms) {
  const totalSeconds = Math.max(0, Math.floor((ms || 0) / 1000));
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, '0')}`;
}

function formatRate(value) {
  return typeof value === 'number' ? `${Math.round(value * 100)}%` : 'n/a';
}

function formatMetricSeconds(value) {
  return typeof value === 'number' ? `${value.toFixed(value < 10 ? 1 : 0)}s` : 'n/a';
}

function isMeaningfulMetadataValue(value) {
  return value !== undefined && value !== null && value !== '' && value !== 'unknown' && value !== 'Unknown';
}

function metadataReadiness(metadata, suggestionStatus = null) {
  if (!metadata) {
    return {
      ready: false,
      filled: 0,
      total: METADATA_FIELDS.length,
      missing: METADATA_FIELDS,
    };
  }
  const suggestionFields = suggestionStatus?.status === 'suggested'
    ? (suggestionStatus.suggestion?.fields || {})
    : {};
  const missing = METADATA_FIELDS.filter((field) => {
    if (isMeaningfulMetadataValue(metadata[field])) return false;
    const suggestedValue = suggestionFields[field]?.value;
    return !isMeaningfulMetadataValue(suggestedValue);
  });
  return {
    ready: missing.length === 0,
    filled: METADATA_FIELDS.length - missing.length,
    total: METADATA_FIELDS.length,
    missing,
  };
}

function imageBatchKey(image) {
  const metadata = image?.metadata || {};
  return metadata.upload_batch_id || metadata.batch_id || metadata.query || metadata.source_type || 'unknown';
}

function imageBatchLabel(image) {
  const metadata = image?.metadata || {};
  if (metadata.upload_batch_id) return `Upload batch ${metadata.upload_batch_id.replace(/^upload_photo_/, '').replace(/^upload_video_/, '')}`;
  if (metadata.query) return `Scrape: ${metadata.query}`;
  return String(metadata.source_type || 'unknown').replaceAll('_', ' ');
}

function AnnotationMeasurementPanel({
  sessionActive,
  elapsedMs,
  sam2Summary,
  metadataSummary,
  sessionStats,
}) {
  return (
    <section className="measurement-panel tool-panel">
      <div className="measurement-head">
        <div>
          <h2>Measurement</h2>
          <p className="muted">Live process metrics for method/evaluation.</p>
        </div>
        <strong>{sessionActive ? formatDuration(elapsedMs) : '0:00'}</strong>
      </div>
      <div className="measurement-grid">
        <div>
          <span>Session anns</span>
          <strong>{sessionStats?.acceptedAnnotations || 0}</strong>
          <small>{sessionStats?.annotatedFilenames?.length || 0} image(s)</small>
        </div>
        <div>
          <span>SAM2 FCA</span>
          <strong>{formatRate(sam2Summary?.first_click_accuracy)}</strong>
          <small>{sam2Summary?.accepted_with_interaction_history || 0} logged</small>
        </div>
        <div>
          <span>SAM2 efficiency</span>
          <strong>{formatRate(sam2Summary?.interaction_efficiency)}</strong>
          <small>{sam2Summary?.correction_events || 0} corrections</small>
        </div>
        <div>
          <span>SAM2 accept</span>
          <strong>{formatRate(sam2Summary?.accept_rate)}</strong>
          <small>{sam2Summary?.proposal_accepted || 0}/{sam2Summary?.proposal_created || 0}</small>
        </div>
        <div>
          <span>Mean time</span>
          <strong>{formatMetricSeconds(sam2Summary?.mean_time_to_accept_seconds)}</strong>
          <small>per accepted annotation</small>
        </div>
        <div>
          <span>Metadata agreement</span>
          <strong>{formatRate(metadataSummary?.ai_human_agreement_rate)}</strong>
          <small>{metadataSummary?.unchanged_rows || 0}/{metadataSummary?.review_rows || 0} fields</small>
        </div>
        <div>
          <span>Metadata changed</span>
          <strong>{formatRate(metadataSummary?.metadata_correction_rate)}</strong>
          <small>{metadataSummary?.changed_rows || 0} edited fields</small>
        </div>
      </div>
    </section>
  );
}

function RelabelPanel({ image, busy, onRelabel, compact = false }) {
  if (!image) return null;
  return (
    <section className={compact ? 'relabel-panel compact-relabel-panel' : 'relabel-panel tool-panel'}>
      <div className="relabel-copy">
        <h2>Relabel</h2>
        {!compact ? <p className="muted">Correct images that entered annotation with the wrong class.</p> : null}
      </div>
      <div className="relabel-actions">
        <button disabled={busy} onClick={() => onRelabel('positive')}>Positive <kbd>U</kbd></button>
        <button disabled={busy} onClick={() => onRelabel('negative')}>Negative <kbd>I</kbd></button>
        <button disabled={busy} onClick={() => onRelabel('hard_negative')}>Hard negative <kbd>O</kbd></button>
        <button className="danger" disabled={busy} onClick={() => onRelabel('reject')}>Reject <kbd>P</kbd></button>
      </div>
    </section>
  );
}

function resultStatus(result) {
  if (!result) return 'Not run this session';
  return result.ok ? `Passed (${result.returncode})` : `Failed (${result.returncode ?? 'n/a'})`;
}

function unionBbox(boxA, boxB) {
  if (!boxA || !boxB || boxA.length !== 4 || boxB.length !== 4) return boxA || boxB || null;
  const [ax, ay, aw, ah] = boxA;
  const [bx, by, bw, bh] = boxB;
  const x1 = Math.min(ax, bx);
  const y1 = Math.min(ay, by);
  const x2 = Math.max(ax + aw, bx + bw);
  const y2 = Math.max(ay + ah, by + bh);
  return [x1, y1, x2 - x1, y2 - y1].map((value) => Math.round(value));
}

function bboxToXyxy(box) {
  if (!box || box.length !== 4) return null;
  const [x, y, w, h] = box;
  return [x, y, x + w, y + h].map((value) => Math.round(value));
}

function clampSegmentationToBbox(segmentation = [], bbox = null) {
  if (!bbox || bbox.length !== 4 || !segmentation?.length) return segmentation || [];
  const [x, y, w, h] = bbox.map(Number);
  const x2 = x + w;
  const y2 = y + h;
  return segmentation.map((poly) => {
    const nextPoly = [];
    for (let index = 0; index < poly.length - 1; index += 2) {
      nextPoly.push(Math.round(Math.max(x, Math.min(Number(poly[index]) || 0, x2))));
      nextPoly.push(Math.round(Math.max(y, Math.min(Number(poly[index + 1]) || 0, y2))));
    }
    return nextPoly;
  });
}

function mergeSam2Proposals(existingProposal, addedProposal, promptPoints) {
  if (!existingProposal || !addedProposal) return existingProposal || addedProposal || null;
  const existingSegmentation = existingProposal.segmentation || [];
  const addedSegmentation = addedProposal.segmentation || [];
  return {
    ...existingProposal,
    source: 'sam2',
    backend: 'sam2',
    status: 'proposal',
    prompt_type: 'points',
    proposal_id: null,
    point_coords: promptPoints[promptPoints.length - 1],
    prompt_points: promptPoints,
    bbox: unionBbox(existingProposal.bbox, addedProposal.bbox),
    segmentation: [...existingSegmentation, ...addedSegmentation],
    score: Math.min(Number(existingProposal.score || 0), Number(addedProposal.score || 0)),
    merged_from_proposals: [
      ...(existingProposal.merged_from_proposals || [existingProposal.proposal_id].filter(Boolean)),
      addedProposal.proposal_id,
    ].filter(Boolean),
  };
}

function withProposalClass(proposal, className) {
  if (!proposal || !className) return proposal;
  return {
    ...proposal,
    category_name: className,
    class_name: className,
  };
}

function wait(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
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
  const [reviewMetadata, setReviewMetadata] = useState(null);
  const [reviewMetadataOptions, setReviewMetadataOptions] = useState({});
  const [reviewMetadataSuggestion, setReviewMetadataSuggestion] = useState(null);
  const [coverage, setCoverage] = useState(null);
  const [exportAvailability, setExportAvailability] = useState(null);
  const [scriptResults, setScriptResults] = useState({});
  const [runningScript, setRunningScript] = useState(null);
  const [exportPipeline, setExportPipeline] = useState({ active: false, completed: [], failed: [] });
  const [collectionConfig, setCollectionConfig] = useState(null);
  const [collectionLastRun, setCollectionLastRun] = useState(null);
  const [syntheticStatus, setSyntheticStatus] = useState(null);
  const [syntheticCleanupPreview, setSyntheticCleanupPreview] = useState(null);
  const [syntheticTransformPreview, setSyntheticTransformPreview] = useState(null);
  const [querySuggestions, setQuerySuggestions] = useState(null);
  const [sam2ReviewSummary, setSam2ReviewSummary] = useState(null);
  const [metadataReviewSummary, setMetadataReviewSummary] = useState(null);
  const [batchValidationSummary, setBatchValidationSummary] = useState(null);
  const [aiProposalConfig, setAiProposalConfig] = useState(null);
  const [aiProposalQueue, setAiProposalQueue] = useState(null);
  const [aiPromptPlan, setAiPromptPlan] = useState(null);
  const [aiLastGenerateResult, setAiLastGenerateResult] = useState(null);
  const [modelSession, setModelSession] = useState(null);
  const [showDinoBoxes, setShowDinoBoxes] = useState(false);
  const [point, setPoint] = useState(null);
  const [samPromptPoints, setSamPromptPoints] = useState([]);
  const [proposal, setProposal] = useState(null);
  const [proposalId, setProposalId] = useState(null);
  const [selectedAnnotationId, setSelectedAnnotationId] = useState(null);
  const [pendingAnnotationEdit, setPendingAnnotationEdit] = useState(null);
  const [replaceMode, setReplaceMode] = useState(false);
  const [activeAnnotationClass, setActiveAnnotationClass] = useState('vape');
  const [annotationClasses, setAnnotationClasses] = useState(DEFAULT_ANNOTATION_CLASSES);
  const [newAnnotationClassName, setNewAnnotationClassName] = useState('');
  const [addingAnnotationClass, setAddingAnnotationClass] = useState(false);
  const [imageSize, setImageSize] = useState({ naturalWidth: 0, naturalHeight: 0, displayWidth: 0, displayHeight: 0 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [filterText, setFilterText] = useState('');
  const [showPostAcceptActions, setShowPostAcceptActions] = useState(false);
  const [pushedBackFilenames, setPushedBackFilenames] = useState([]);
  const [reannotationLaterFilenames, setReannotationLaterFilenames] = useState([]);
  const [metadataRefreshFilenames, setMetadataRefreshFilenames] = useState([]);
  const [annotationNavigationList, setAnnotationNavigationList] = useState({ activeTab: 'unannotated', items: [] });
  const [aiReviewBatch, setAiReviewBatch] = useState(null);
  const [aiBatchProgress, setAiBatchProgress] = useState(null);
  const [sessionStartedAt, setSessionStartedAt] = useState(null);
  const [sessionElapsedMs, setSessionElapsedMs] = useState(0);
  const [annotationSessionStats, setAnnotationSessionStats] = useState(null);
  const [sam2Interaction, setSam2Interaction] = useState(null);
  const queuedMetadataImages = useRef(new Set());
  const selectedImageRef = useRef(null);
  const selectedReviewImageRef = useRef(null);

  useEffect(() => {
    selectedImageRef.current = selectedImage;
  }, [selectedImage]);

  useEffect(() => {
    selectedReviewImageRef.current = selectedReviewImage;
  }, [selectedReviewImage]);

  function orderWithPushedBack(items) {
    if (!pushedBackFilenames.length) return items;
    const pushedSet = new Set(pushedBackFilenames);
    const byFilename = new Map(items.map((image) => [image.filename, image]));
    return [
      ...items.filter((image) => !pushedSet.has(image.filename)),
      ...pushedBackFilenames.map((filename) => byFilename.get(filename)).filter(Boolean),
    ];
  }

  const filteredImages = useMemo(() => {
    const query = filterText.trim().toLowerCase();
    const filter = (items) => query
      ? items.filter((image) => image.filename.toLowerCase().includes(query))
      : items;
    const annotatedByFilename = new Map((images.annotated || []).map((image) => [image.filename, image]));
    const queuedReannotations = reannotationLaterFilenames
      .map((filename) => annotatedByFilename.get(filename))
      .filter(Boolean)
      .map((image) => ({
        ...image,
        reannotationQueued: true,
      }));
    const baseUnannotated = filter(images.unannotated || []);
    const baseUnannotatedNames = new Set(baseUnannotated.map((image) => image.filename));
    const unannotated = orderWithPushedBack(filter([
      ...queuedReannotations.filter((image) => !baseUnannotatedNames.has(image.filename)),
      ...baseUnannotated,
    ]));
    const annotated = filter(images.annotated || []);
    const hardNegatives = filter(images.hard_negatives || []);
    return {
      ...images,
      unannotated,
      annotated,
      hard_negatives: hardNegatives,
      all: [...unannotated, ...annotated, ...hardNegatives],
    };
  }, [filterText, images, pushedBackFilenames, reannotationLaterFilenames]);

  async function refreshBatchValidationSummary() {
    return api.batchValidationSummary().then(setBatchValidationSummary).catch(() => null);
  }

  async function refreshAnnotationClasses() {
    try {
      const data = await api.annotationClasses();
      const nextClasses = data.classes?.length ? data.classes : DEFAULT_ANNOTATION_CLASSES;
      setAnnotationClasses(nextClasses);
      if (!nextClasses.some((item) => item.name === activeAnnotationClass)) {
        setActiveAnnotationClass(nextClasses[0]?.name || 'vape');
      }
      return nextClasses;
    } catch {
      setAnnotationClasses(DEFAULT_ANNOTATION_CLASSES);
      if (!DEFAULT_ANNOTATION_CLASSES.some((item) => item.name === activeAnnotationClass)) {
        setActiveAnnotationClass('vape');
      }
      return DEFAULT_ANNOTATION_CLASSES;
    }
  }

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
    await refreshBatchValidationSummary();
    return { statusData, imageData, coverageData, stateData };
  }

  async function refreshReviewImages(keepSelection = true) {
    const data = await api.imagesByStage('review');
    const nextImages = data.images || [];
    setReviewImages(nextImages);
    const currentSelectedReviewImage = selectedReviewImageRef.current;
    if (currentSelectedReviewImage && keepSelection) {
      const refreshed = nextImages.find((item) => item.filename === currentSelectedReviewImage.filename);
      if (selectedReviewImageRef.current?.filename === currentSelectedReviewImage.filename) {
        if (refreshed) setSelectedReviewImage(refreshed);
        else setSelectedReviewImage(nextImages[0] || null);
      }
    } else if (!currentSelectedReviewImage && nextImages.length) {
      setSelectedReviewImage(nextImages[0]);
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

  async function refreshMeasurementSummaries() {
    const [sam2Data, metadataData] = await Promise.all([
      api.sam2ReviewSummary().catch(() => null),
      api.metadataReviewSummary().catch(() => null),
    ]);
    setSam2ReviewSummary(sam2Data);
    setMetadataReviewSummary(metadataData);
    return { sam2Data, metadataData };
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
    if (suggestionData?.status === 'suggested') {
      const refreshedMeta = await api.metadata(filename).catch(() => null);
      if (refreshedMeta?.metadata) {
        setMetadata(refreshedMeta.metadata);
        setMetadataOptions(refreshedMeta.options || {});
      }
    }
    if (['not_requested', 'failed', 'unknown'].includes(suggestionData?.status || 'not_requested')) {
      queuedMetadataImages.current.add(filename);
      const queued = await api.queueMetadataSuggestion(filename, suggestionData?.status === 'failed');
      setMetadataSuggestion(queued);
      setMetadataRefreshFilenames((current) => (
        current.includes(filename) ? current : [...current, filename]
      ));
    }
  }

  async function loadSelectedReviewMetadata(filename) {
    if (!filename) return;
    const [metaData, suggestionData] = await Promise.all([
      api.metadata(filename).catch(() => ({ metadata: null, options: {} })),
      api.metadataSuggestion(filename).catch(() => null),
    ]);
    setReviewMetadata(metaData.metadata);
    setReviewMetadataOptions(metaData.options || {});
    setReviewMetadataSuggestion(suggestionData);
  }

  useEffect(() => {
    Promise.all([refreshPools(false), refreshReviewImages(false), refreshExportStatus(), refreshCollectionStatus(), refreshAiProposalStatus(null), refreshMeasurementSummaries(), refreshAnnotationClasses()]).catch((err) => setError(err.message));
  }, []);

  async function addAnnotationClass(event) {
    event.preventDefault();
    const name = newAnnotationClassName.trim();
    if (!name) return;
    setAddingAnnotationClass(true);
    setError('');
    try {
      const result = await api.createAnnotationClass(name);
      const nextClasses = await refreshAnnotationClasses();
      const normalisedName = result.category?.name
        || nextClasses.find((item) => item.name === name)?.name
        || name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
      setActiveAnnotationClass(normalisedName);
      setNewAnnotationClassName('');
      setNotice(result.created ? `Added annotation tag: ${normalisedName}.` : `Annotation tag already exists: ${normalisedName}.`);
    } catch (err) {
      setError(err.message === 'Not Found'
        ? 'Add tag needs the backend server to be restarted once so the new class-registry endpoint is available.'
        : err.message);
    } finally {
      setAddingAnnotationClass(false);
    }
  }

  function changeActiveAnnotationClass(className) {
    setActiveAnnotationClass(className);
    setProposal((current) => withProposalClass(current, className));
  }

  useEffect(() => {
    if (!sessionStartedAt) {
      setSessionElapsedMs(0);
      return undefined;
    }
    const timer = window.setInterval(() => {
      setSessionElapsedMs(Date.now() - sessionStartedAt);
    }, 1000);
    setSessionElapsedMs(Date.now() - sessionStartedAt);
    return () => window.clearInterval(timer);
  }, [sessionStartedAt]);

  useEffect(() => {
    if (!selectedImage) return;
    setPoint(null);
    setProposal(null);
    setProposalId(null);
    setSelectedAnnotationId(null);
    setPendingAnnotationEdit(null);
    setReplaceMode(false);
    setShowPostAcceptActions(false);
    setMetadataSuggestion(null);
    loadSelected(selectedImage.filename).catch((err) => setError(err.message));
    refreshAiProposalStatus(selectedImage.filename).catch(() => {});
  }, [selectedImage?.filename]);

  useEffect(() => {
    if (view !== 'audit') return;
    Promise.all([
      refreshPools(true),
      refreshExportStatus(),
      refreshMeasurementSummaries(),
    ]).catch((err) => setError(err.message));
  }, [view]);

  useEffect(() => {
    if (view !== 'review' || !selectedReviewImage) return;
    setReviewMetadataSuggestion(null);
    loadSelectedReviewMetadata(selectedReviewImage.filename).catch((err) => setError(err.message));
  }, [view, selectedReviewImage?.filename]);

  useEffect(() => {
    if (!selectedImage || !metadataSuggestion || !['queued', 'running'].includes(metadataSuggestion.status)) return undefined;
    const filename = selectedImage.filename;
    const timer = window.setInterval(() => {
      api.metadataSuggestion(filename)
        .then(async (nextSuggestion) => {
          setMetadataSuggestion(nextSuggestion);
          if (nextSuggestion?.status === 'suggested') {
            const metaData = await api.metadata(filename).catch(() => null);
            if (metaData?.metadata && filename === selectedImageRef.current?.filename) {
              setMetadata(metaData.metadata);
              setMetadataOptions(metaData.options || {});
            }
          }
        })
        .catch(() => {});
    }, 2000);
    return () => window.clearInterval(timer);
  }, [metadataSuggestion?.status, selectedImage?.filename]);

  useEffect(() => {
    if (!selectedReviewImage || !reviewMetadataSuggestion || !['queued', 'running'].includes(reviewMetadataSuggestion.status)) return undefined;
    const filename = selectedReviewImage.filename;
    const timer = window.setInterval(() => {
      api.metadataSuggestion(filename)
        .then(setReviewMetadataSuggestion)
        .catch(() => {});
    }, 2000);
    return () => window.clearInterval(timer);
  }, [reviewMetadataSuggestion?.status, selectedReviewImage?.filename]);

  useEffect(() => {
    if (!metadataRefreshFilenames.length) return undefined;
    let cancelled = false;
    const tick = async () => {
      const statuses = await Promise.all(metadataRefreshFilenames.map((filename) => (
        api.metadataSuggestion(filename).then(
          (status) => ({ filename, status }),
          () => ({ filename, status: { status: 'failed' } }),
        )
      )));
      if (cancelled) return;
      const stillActive = statuses
        .filter(({ status }) => ['queued', 'running'].includes(status?.status))
        .map(({ filename }) => filename);
      await Promise.all([refreshPools(false), refreshReviewImages(true)]);
      if (cancelled) return;
      if (selectedImage) {
        api.metadataSuggestion(selectedImage.filename).then(setMetadataSuggestion).catch(() => {});
      }
      if (selectedReviewImage) {
        api.metadataSuggestion(selectedReviewImage.filename).then(setReviewMetadataSuggestion).catch(() => {});
      }
      setMetadataRefreshFilenames(stillActive);
    };
    const timer = window.setInterval(tick, 3000);
    tick().catch(() => {});
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [metadataRefreshFilenames.join('|'), selectedImage?.filename, selectedReviewImage?.filename]);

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

  const aiDraftFilenames = useMemo(() => new Set(
    (aiProposalQueue?.proposals || [])
      .filter((draft) => ['draft', 'needs_review', 'refined'].includes(draft.status))
      .map((draft) => draft.filename),
  ), [aiProposalQueue]);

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
  const selectedMetadataReadiness = useMemo(
    () => metadataReadiness(metadata, metadataSuggestion),
    [metadata, metadataSuggestion],
  );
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

  async function startAnnotationSession(nextMode) {
    setBusy(true);
    setError('');
    setNotice(nextMode === 'sam2' ? 'Starting SAM2 mode...' : 'Starting DINO + SAM2 mode...');
    try {
      const startedAtMs = Date.now();
      const result = await api.startModelSession(nextMode);
      setModelSession(result);
      setSessionStartedAt(startedAtMs);
      setAnnotationSessionStats({
        sessionId: `annotation_${startedAtMs}`,
        mode: nextMode,
        startedAtMs,
        startedAt: new Date(startedAtMs).toISOString(),
        batchKey: imageBatchKey(selectedImage),
        batchLabel: imageBatchLabel(selectedImage),
        acceptedAnnotations: 0,
        annotatedFilenames: [],
      });
      await refreshAiProposalStatus(selectedImage?.filename);
      setNotice(nextMode === 'sam2'
        ? 'SAM2 mode is warm. Point prompts should now skip model cold start.'
        : 'DINO + SAM2 mode is warm. DINO and SAM2 are preloaded for this annotation session.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function logCompletedAnnotationSession(finishedAtMs = Date.now()) {
    if (!annotationSessionStats?.startedAtMs) return null;
    if (!annotationSessionStats.acceptedAnnotations) return null;
    const durationSeconds = Math.max(0, (finishedAtMs - annotationSessionStats.startedAtMs) / 1000);
    if (durationSeconds <= 0 && !annotationSessionStats.acceptedAnnotations) return null;
    return api.logAnnotationSession({
      session_id: annotationSessionStats.sessionId,
      mode: annotationSessionStats.mode,
      batch_key: annotationSessionStats.batchKey,
      batch_label: annotationSessionStats.batchLabel,
      started_at: annotationSessionStats.startedAt,
      finished_at: new Date(finishedAtMs).toISOString(),
      duration_seconds: durationSeconds,
      accepted_annotations: annotationSessionStats.acceptedAnnotations || 0,
      unique_images_annotated: annotationSessionStats.annotatedFilenames?.length || 0,
      filenames: annotationSessionStats.annotatedFilenames || [],
    }).catch(() => null);
  }

  function recordSessionAnnotationAccept(image, count = 1) {
    if (!image) return;
    setAnnotationSessionStats((current) => {
      if (!current) return current;
      const filenames = current.annotatedFilenames || [];
      return {
        ...current,
        batchKey: current.batchKey === 'unknown' ? imageBatchKey(image) : current.batchKey,
        batchLabel: current.batchLabel === 'unknown' ? imageBatchLabel(image) : current.batchLabel,
        acceptedAnnotations: (current.acceptedAnnotations || 0) + count,
        annotatedFilenames: filenames.includes(image.filename) ? filenames : [...filenames, image.filename],
      };
    });
  }

  async function endAnnotationSession() {
    setBusy(true);
    setError('');
    setNotice('Ending model session...');
    try {
      const finishedAtMs = Date.now();
      await logCompletedAnnotationSession(finishedAtMs);
      const result = await api.endModelSession();
      setModelSession(result);
      setSessionStartedAt(null);
      setSessionElapsedMs(0);
      setAnnotationSessionStats(null);
      setNotice('Model session ended.');
      await refreshBatchValidationSummary();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function runSam(nextPoint = point, promptPoints = null, options = {}) {
    if (!selectedImage || !nextPoint) return;
    const { preserveExistingOnEmpty = false } = options;
    const sameInteractionImage = sam2Interaction?.filename === selectedImage.filename;
    const sessionId = sam2Interaction?.filename === selectedImage.filename
      ? sam2Interaction.sessionId
      : `sam2_${selectedImage.filename}_${Date.now()}`;
    const isCorrection = Boolean(
      sameInteractionImage
      && ((sam2Interaction.clickCountBeforeAccept || 0) > 0 || proposal || proposalId),
    );
    const startedAt = sameInteractionImage ? sam2Interaction.startedAt : Date.now();
    const activePoints = promptPoints?.length ? promptPoints : [nextPoint];
    const payload = activePoints.length > 1
      ? {
          filename: selectedImage.filename,
          prompt_type: 'points',
          points: activePoints,
        }
      : {
          filename: selectedImage.filename,
          prompt_type: 'point',
          point: nextPoint,
        };
    setBusy(true);
    setError('');
    try {
      const data = await api.propose(payload);
      if (!data.proposal && preserveExistingOnEmpty) {
        setNotice('SAM2 could not merge those points into a better proposal, so the previous proposal was kept.');
        return;
      }
      setProposal(withProposalClass(data.proposal, activeAnnotationClass));
      setProposalId(data.proposal_id);
      setSam2Interaction((current) => {
        const sameImage = current?.filename === selectedImage.filename;
        return {
          sessionId,
          filename: selectedImage.filename,
          startedAt,
          clickCountBeforeAccept: (sameImage ? current.clickCountBeforeAccept : 0) + 1,
          correctiveClickCount: (sameImage ? current.correctiveClickCount : 0) + (isCorrection ? 1 : 0),
          shiftClickCount: sameImage ? current.shiftClickCount : 0,
          polygonEditCount: sameImage ? current.polygonEditCount : 0,
          clearCount: sameImage ? current.clearCount : 0,
        };
      });
      setShowPostAcceptActions(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function refineProposalFromEditedBox() {
    if (!selectedImage || !proposal?.edited_bbox || !proposal?.bbox) return false;
    const box = bboxToXyxy(proposal.bbox);
    if (!box) return false;
    const sameInteractionImage = sam2Interaction?.filename === selectedImage.filename;
    const sessionId = sameInteractionImage
      ? sam2Interaction.sessionId
      : `sam2_${selectedImage.filename}_${Date.now()}`;
    const startedAt = sameInteractionImage ? sam2Interaction.startedAt : Date.now();
    setBusy(true);
    setError('');
    setNotice('Refining SAM2 mask from edited box...');
    try {
      const data = await api.propose({
        filename: selectedImage.filename,
        prompt_type: 'box',
        box,
      });
      if (!data.proposal) {
        setNotice('SAM2 did not return a mask for the edited box. The edited box is still visible.');
        return false;
      }
      const constrainedBbox = proposal.bbox;
      setProposal(withProposalClass({
        ...data.proposal,
        bbox: constrainedBbox,
        segmentation: clampSegmentationToBbox(data.proposal.segmentation || [], constrainedBbox),
        area: Math.round((constrainedBbox?.[2] || 0) * (constrainedBbox?.[3] || 0)),
        refined_from_bbox: true,
        manual_bbox_prompt: box,
        bbox_constraint: constrainedBbox,
      }, proposal.category_name || activeAnnotationClass));
      setProposalId(null);
      setSam2Interaction((current) => {
        const sameImage = current?.filename === selectedImage.filename;
        return {
          sessionId,
          filename: selectedImage.filename,
          startedAt,
          clickCountBeforeAccept: sameImage ? current.clickCountBeforeAccept || 1 : 1,
          correctiveClickCount: (sameImage ? current.correctiveClickCount : 0) + 1,
          shiftClickCount: sameImage ? current.shiftClickCount : 0,
          polygonEditCount: (sameImage ? current.polygonEditCount : 0) + 1,
          clearCount: sameImage ? current.clearCount : 0,
        };
      });
      setShowPostAcceptActions(false);
      setNotice('SAM2 refined the mask from your edited box. Press Enter again to accept.');
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function savePendingAnnotationEdit() {
    if (!selectedImage || !pendingAnnotationEdit?.id || !pendingAnnotationEdit?.bbox) return false;
    setBusy(true);
    setError('');
    setNotice('Saving adjusted annotation bbox...');
    try {
      await api.updateAnnotationGeometry(pendingAnnotationEdit.id, {
        bbox: pendingAnnotationEdit.bbox,
        segmentation: pendingAnnotationEdit.segmentation || [],
      });
      await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshMeasurementSummaries(),
      ]);
      setSelectedAnnotationId(pendingAnnotationEdit.id);
      setPendingAnnotationEdit(null);
      setNotice('Adjusted annotation saved.');
      return true;
    } catch (err) {
      setError(err.message);
      return false;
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

  async function generateAiDraftsForBatch(group) {
    const filenames = (group?.items || [])
      .filter((image) => (image.metadata?.image_category || image.metadata?.category || 'positive') === 'positive')
      .map((image) => image.filename)
      .filter(Boolean);
    if (!filenames.length) {
      setNotice('No positive images in this batch for AI draft labels.');
      return;
    }
    setBusy(true);
    setError('');
    setNotice(`Generating AI draft labels for ${filenames.length} image(s). COCO will not change until review.`);
    setAiBatchProgress({
      label: group.label,
      current: 0,
      total: filenames.length,
      filename: '',
      phase: 'Starting AI label batch',
    });
    try {
      if (!aiModeActive) {
        setAiBatchProgress((current) => current ? { ...current, phase: 'Starting AI mode' } : current);
        const startedAtMs = Date.now();
        const session = await api.startModelSession('grounded_sam2');
        setModelSession(session);
        setSessionStartedAt(startedAtMs);
        setAnnotationSessionStats({
          sessionId: `annotation_${startedAtMs}`,
          mode: 'grounded_sam2',
          startedAtMs,
          startedAt: new Date(startedAtMs).toISOString(),
          batchKey: group.key || 'unknown',
          batchLabel: group.label || 'unknown',
          acceptedAnnotations: 0,
          annotatedFilenames: [],
        });
      }
      let lastResult = null;
      for (let index = 0; index < filenames.length; index += 1) {
        const filename = filenames[index];
        const progress = {
          label: group.label,
          current: index + 1,
          total: filenames.length,
          filename,
          phase: 'Running DINO + SAM2',
        };
        setAiBatchProgress(progress);
        setNotice(`Generating AI draft labels ${index + 1}/${filenames.length}: ${filename}`);
        await wait(75);
        lastResult = await api.generateAiProposals({
          filenames: [filename],
          limit: 1,
        });
        setAiLastGenerateResult(lastResult);
        await refreshAiProposalStatus(filename);
      }
      const statusData = await refreshAiProposalStatus(filenames[0]);
      const drafts = (statusData.queueData?.proposals || [])
        .filter((draft) => filenames.includes(draft.filename) && ['draft', 'needs_review', 'refined'].includes(draft.status));
      const firstDraftFilename = drafts[0]?.filename || filenames[0];
      const firstImage = (images.all || []).find((image) => image.filename === firstDraftFilename)
        || (group.items || []).find((image) => image.filename === firstDraftFilename)
        || group.items?.[0]
        || null;
      setAiReviewBatch({
        label: group.label,
        filenames,
        startedAt: Date.now(),
      });
      if (firstImage) {
        setSelectedImage(firstImage);
        setView('annotation');
      }
      setShowDinoBoxes(true);
      setNotice(`Batch AI draft generation finished. ${drafts.length} active draft proposal(s) are ready to review. Press Enter to accept and advance.`);
      setAiBatchProgress({
        label: group.label,
        current: filenames.length,
        total: filenames.length,
        filename: '',
        phase: `Done. ${drafts.length} active draft proposal(s) ready.`,
        done: true,
      });
    } catch (err) {
      setError(err.message);
      setAiBatchProgress((current) => current ? { ...current, phase: `Failed: ${err.message}`, failed: true } : current);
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
      recordSessionAnnotationAccept(selectedImage, 1);
      await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshAiProposalStatus(selectedImage.filename),
        refreshMeasurementSummaries(),
      ]);
      setNotice('AI draft accepted into COCO review annotations.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function nextAiReviewImage(currentFilename = selectedImage?.filename, proposals = aiProposalQueue?.proposals || []) {
    if (!aiReviewBatch?.filenames?.length) return null;
    const activeDraftsByFilename = new Set(
      proposals
        .filter((draft) => ['draft', 'needs_review', 'refined'].includes(draft.status))
        .map((draft) => draft.filename),
    );
    const ordered = aiReviewBatch.filenames;
    const startIndex = Math.max(0, ordered.indexOf(currentFilename));
    const rotated = [...ordered.slice(startIndex + 1), ...ordered.slice(0, startIndex + 1)];
    const nextFilename = rotated.find((filename) => filename !== currentFilename && activeDraftsByFilename.has(filename))
      || rotated.find((filename) => filename !== currentFilename);
    return (images.all || []).find((image) => image.filename === nextFilename) || null;
  }

  const navigateSelectedImage = useCallback((direction) => {
    const list = annotationNavigationList.items?.length
      ? annotationNavigationList.items
      : filteredImages.all?.length
        ? filteredImages.all
        : images.all || [];
    if (!list.length) {
      setNotice('No images available to navigate.');
      return;
    }
    const currentFilename = selectedImage?.filename;
    const currentIndex = Math.max(0, list.findIndex((image) => image.filename === currentFilename));
    const nextIndex = (currentIndex + direction + list.length) % list.length;
    const nextImage = list[nextIndex];
    if (!nextImage || nextImage.filename === currentFilename) return;
    setPoint(null);
    setSamPromptPoints([]);
    setProposal(null);
    setProposalId(null);
    setSam2Interaction(null);
    setSelectedImage(nextImage);
    setShowPostAcceptActions(false);
    setNotice(`Selected ${nextImage.filename}.`);
  }, [annotationNavigationList, filteredImages, images, selectedImage]);
  const annotationNavigationItems = annotationNavigationList.items?.length
    ? annotationNavigationList.items
    : filteredImages.all?.length
      ? filteredImages.all
      : images.all || [];
  function nextImageFromActiveQueue(currentFilename = selectedImage?.filename, refreshedImageData = null) {
    const activeList = annotationNavigationItems.length
      ? annotationNavigationItems
      : filteredImages.all?.length
        ? filteredImages.all
        : images.all || [];
    if (!activeList.length) return null;
    const currentIndex = Math.max(0, activeList.findIndex((image) => image.filename === currentFilename));
    const rotated = [...activeList.slice(currentIndex + 1), ...activeList.slice(0, currentIndex)];
    const stillActiveByFilename = new Map(
      [
        ...(refreshedImageData?.unannotated || []),
        ...(refreshedImageData?.annotated || []),
        ...(refreshedImageData?.hard_negatives || []),
        ...(refreshedImageData?.all || []),
      ].map((image) => [image.filename, image]),
    );
    const nextCandidate = rotated.find((image) => image.filename !== currentFilename && (
      !refreshedImageData || stillActiveByFilename.has(image.filename)
    ));
    return nextCandidate
      ? (stillActiveByFilename.get(nextCandidate.filename) || nextCandidate)
      : null;
  }
  const selectedNavigationIndex = selectedImage?.filename
    ? annotationNavigationItems.findIndex((image) => image.filename === selectedImage.filename)
    : -1;
  const annotationNavigationPosition = selectedNavigationIndex >= 0
    ? { current: selectedNavigationIndex + 1, total: annotationNavigationItems.length }
    : null;

  async function acceptAllAiDrafts(proposalIds = null, { advanceWithinBatch = false } = {}) {
    const ids = proposalIds || selectedAiDrafts.map((draft) => draft.proposal_id);
    if (!selectedImage || ids.length === 0) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await Promise.all(ids.map((proposalId) => api.acceptAiProposal(proposalId)));
      recordSessionAnnotationAccept(selectedImage, ids.length);
      await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshAiProposalStatus(selectedImage.filename),
        refreshMeasurementSummaries(),
      ]);
      setNotice(`Accepted ${ids.length} AI draft label(s).`);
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
      await refreshMeasurementSummaries();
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
      await refreshMeasurementSummaries();
      setNotice(`Cleared ${proposalIds.length} AI draft proposal(s) for this image. COCO was not changed.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function acceptProposal({ showNextActions = true } = {}) {
    if (!selectedImage || (!proposalId && !proposal)) return;
    setBusy(true);
    setError('');
    try {
      const interaction = sam2Interaction?.filename === selectedImage.filename
        ? {
            session_id: sam2Interaction.sessionId,
            click_count_before_accept: sam2Interaction.clickCountBeforeAccept || 1,
            corrective_click_count: sam2Interaction.correctiveClickCount || 0,
            shift_click_count: sam2Interaction.shiftClickCount || 0,
            polygon_edit_count: sam2Interaction.polygonEditCount || 0,
            clear_count: sam2Interaction.clearCount || 0,
            first_click_success: !(sam2Interaction.correctiveClickCount || sam2Interaction.shiftClickCount || sam2Interaction.polygonEditCount || sam2Interaction.clearCount),
            time_to_accept_seconds: Math.max(0, (Date.now() - (sam2Interaction.startedAt || Date.now())) / 1000),
          }
        : null;
      const proposalClass = proposal?.category_name || proposal?.class_name || activeAnnotationClass;
      await api.accept(selectedImage.filename, proposalId, proposalId ? null : withProposalClass(proposal, proposalClass), interaction, proposalClass);
      recordSessionAnnotationAccept(selectedImage, 1);
      const [, refreshResult] = await Promise.all([
        loadSelected(selectedImage.filename),
        refreshPools(true),
        refreshMeasurementSummaries(),
      ]);
      clearPrompt();
      setNotice('Accepted annotation appended.');
      setShowPostAcceptActions(showNextActions);
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (view !== 'annotation' || !sam2ModeActive) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select'].includes(tag);
    }

    function handleSam2KeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) {
        return;
      }

      if (/^[1-9]$/.test(event.key)) {
        const nextClass = annotationClasses[Number(event.key) - 1];
        if (nextClass?.name) {
          event.preventDefault();
          changeActiveAnnotationClass(nextClass.name);
          setNotice(`Active annotation class: ${nextClass.name.replaceAll('_', ' ')}`);
        }
        return;
      }

      if (event.key === 'Enter' && pendingAnnotationEdit && !busy) {
        event.preventDefault();
        savePendingAnnotationEdit();
        return;
      }

      if (event.key === 'Enter' && proposal?.edited_bbox && !busy) {
        event.preventDefault();
        refineProposalFromEditedBox();
        return;
      }

      if (event.key === 'Enter' && proposal && !busy && !replaceMode) {
        event.preventDefault();
        acceptProposal();
      }

      if (['ArrowRight', 'ArrowDown'].includes(event.key) && !busy && !replaceMode) {
        event.preventDefault();
        navigateSelectedImage(1);
      }

      if (['ArrowLeft', 'ArrowUp'].includes(event.key) && !busy && !replaceMode) {
        event.preventDefault();
        navigateSelectedImage(-1);
      }

      if ((event.key === 'Delete' || event.key === 'Backspace') && proposal && !busy) {
        event.preventDefault();
        clearCurrentSam2Proposal('keyboard_delete');
      }
    }

    window.addEventListener('keydown', handleSam2KeyDown);
    return () => window.removeEventListener('keydown', handleSam2KeyDown);
  }, [view, sam2ModeActive, annotationClasses, proposal, proposalId, pendingAnnotationEdit, busy, replaceMode, acceptProposal, refineProposalFromEditedBox, savePendingAnnotationEdit, navigateSelectedImage]);

  useEffect(() => {
    if (view !== 'annotation' || sam2ModeActive || !pendingAnnotationEdit) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select'].includes(tag);
    }

    function handlePendingAnnotationKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) {
        return;
      }
      if (event.key === 'Enter' && !busy) {
        event.preventDefault();
        savePendingAnnotationEdit();
      }
    }

    window.addEventListener('keydown', handlePendingAnnotationKeyDown);
    return () => window.removeEventListener('keydown', handlePendingAnnotationKeyDown);
  }, [view, sam2ModeActive, pendingAnnotationEdit, busy, savePendingAnnotationEdit]);

  useEffect(() => {
    if (view !== 'annotation' || (!aiModeActive && !aiReviewBatch)) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select'].includes(tag);
    }

    function handleAiReviewKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) {
        return;
      }
      if (event.key === 'Enter' && !busy && selectedAiDrafts.length) {
        event.preventDefault();
        acceptAllAiDrafts(null, { advanceWithinBatch: false });
        return;
      }

      if (['ArrowRight', 'ArrowDown'].includes(event.key) && !busy) {
        event.preventDefault();
        navigateSelectedImage(1);
      }

      if (['ArrowLeft', 'ArrowUp'].includes(event.key) && !busy) {
        event.preventDefault();
        navigateSelectedImage(-1);
      }
    }

    window.addEventListener('keydown', handleAiReviewKeyDown);
    return () => window.removeEventListener('keydown', handleAiReviewKeyDown);
  }, [view, aiModeActive, aiReviewBatch, busy, selectedAiDrafts, acceptAllAiDrafts, navigateSelectedImage]);

  async function deleteAnnotation(annotationId = selectedAnnotationId) {
    if (!annotationId || !selectedImage) return;
    setBusy(true);
    setError('');
    try {
      await api.deleteAnnotation(annotationId);
      await Promise.all([loadSelected(selectedImage.filename), refreshPools(true)]);
      await refreshMeasurementSummaries();
      setPendingAnnotationEdit((current) => current?.id === annotationId ? null : current);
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
      await api.replace(selectedAnnotationId, selectedImage.filename, proposalId, activeAnnotationClass);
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
      const [coverageData] = await Promise.all([
        api.metadataCoverage(),
        refreshPools(true),
        refreshReviewImages(true),
      ]);
      setCoverage(coverageData);
      setNotice(data.metadata_review_rows_logged
        ? `Metadata saved. Logged ${data.metadata_review_rows_logged} AI-vs-human review row(s).`
        : 'Metadata saved.');
      await refreshMeasurementSummaries();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function saveReviewMetadata(updates) {
    if (!selectedReviewImage) return;
    setBusy(true);
    setError('');
    try {
      const data = await api.updateMetadata(selectedReviewImage.filename, updates);
      setReviewMetadata(data.metadata);
      setReviewImages((items) => items.map((item) => (
        item.filename === selectedReviewImage.filename
          ? { ...item, metadata: data.metadata }
          : item
      )));
      setSelectedReviewImage((current) => (
        current?.filename === selectedReviewImage.filename
          ? { ...current, metadata: data.metadata }
          : current
      ));
      const suggestionData = await api.metadataSuggestion(selectedReviewImage.filename).catch(() => null);
      setReviewMetadataSuggestion(suggestionData);
      const [coverageData] = await Promise.all([
        api.metadataCoverage(),
        refreshReviewImages(true),
        refreshPools(true),
      ]);
      setCoverage(coverageData);
      setNotice(data.metadata_review_rows_logged
        ? `Review metadata saved. Logged ${data.metadata_review_rows_logged} AI-vs-human review row(s).`
        : 'Review metadata saved.');
      await refreshMeasurementSummaries();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function curateReviewImage(image, action, imageCategory = null) {
    if (!image) return;
    const previousReviewImages = reviewImages;
    const previousSelectedReviewImage = selectedReviewImage;
    const currentIndex = reviewImages.findIndex((item) => item.filename === image.filename);
    const optimisticReviewImages = reviewImages.filter((item) => item.filename !== image.filename);
    const optimisticFallback = optimisticReviewImages[currentIndex]
      || optimisticReviewImages[Math.max(0, currentIndex - 1)]
      || optimisticReviewImages[0]
      || null;
    setReviewImages(optimisticReviewImages);
    setSelectedReviewImage(optimisticFallback);
    setBusy(true);
    setError('');
    setNotice('');
    try {
      if (action === 'approve') {
        const result = await api.approveReviewImage(image.filename, imageCategory);
        const updated = result.metadata || {};
        const suggestion = result.metadata_suggestion;
        setNotice(`Approved ${image.filename}: ${updated.image_category || imageCategory}. ${suggestion?.status === 'queued' || suggestion?.status === 'running' ? 'Metadata enrichment queued.' : suggestion?.message || ''}`);
      } else {
        const result = await api.rejectReviewImage(image.filename);
        const updated = result.metadata || {};
        setNotice(`Rejected ${image.filename}: stage=${updated.curation_stage || 'rejected'}, category=${updated.image_category || updated.category || 'unknown'}, local_path=${updated.local_path || 'unknown'}.`);
      }
      const [nextReview] = await Promise.all([
        refreshReviewImages(false),
        refreshPools(true),
      ]);
      const fallback = nextReview[currentIndex] || nextReview[Math.max(0, currentIndex - 1)] || nextReview[0] || null;
      setSelectedReviewImage(fallback);
    } catch (err) {
      setReviewImages(previousReviewImages);
      setSelectedReviewImage(previousSelectedReviewImage);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (view !== 'review' || !selectedReviewImage || busy) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select', 'button'].includes(tag);
    }

    function handleReviewKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) {
        return;
      }

      const key = event.key.toLowerCase();
      if (key === 'u') {
        event.preventDefault();
        curateReviewImage(selectedReviewImage, 'approve', 'positive');
      } else if (key === 'i') {
        event.preventDefault();
        curateReviewImage(selectedReviewImage, 'approve', 'negative');
      } else if (key === 'o') {
        event.preventDefault();
        curateReviewImage(selectedReviewImage, 'approve', 'hard_negative');
      } else if (key === 'p') {
        event.preventDefault();
        curateReviewImage(selectedReviewImage, 'reject');
      }
    }

    window.addEventListener('keydown', handleReviewKeyDown);
    return () => window.removeEventListener('keydown', handleReviewKeyDown);
  }, [view, selectedReviewImage, busy, curateReviewImage]);

  async function reclassifySelectedImage(imageCategory) {
    if (!selectedImage) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const currentFilename = selectedImage.filename;
      const result = await api.reclassifyCuratedImage(selectedImage.filename, imageCategory);
      const refreshResult = await refreshPools(false);
      setAnnotations([]);
      setProposal(null);
      setProposalId(null);
      setPoint(null);
      setSamPromptPoints([]);
      setSelectedAnnotationId(null);
      const nextImage = imageCategory === 'positive'
        ? refreshResult.imageData.all.find((item) => item.filename === currentFilename)
        : nextImageFromActiveQueue(currentFilename, refreshResult.imageData)
          || findNextUnannotated(refreshResult.imageData, currentFilename)
          || refreshResult.imageData?.unannotated?.[0]
          || refreshResult.imageData?.annotated?.[0]
          || refreshResult.imageData?.hard_negatives?.[0]
          || null;
      setSelectedImage(nextImage || null);
      setNotice(nextImage
        ? `Relabelled ${result.filename} as ${imageCategory}. Next: ${nextImage.filename}.`
        : `Relabelled ${result.filename} as ${imageCategory}. Removed ${result.annotations_removed || 0} annotation(s).`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (view !== 'annotation' || mode !== 'single' || !selectedImage || busy) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select'].includes(tag);
    }

    function handleAnnotationRelabelKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) {
        return;
      }

      const key = event.key.toLowerCase();
      if (key === 'u') {
        event.preventDefault();
        reclassifySelectedImage('positive');
      } else if (key === 'i') {
        event.preventDefault();
        reclassifySelectedImage('negative');
      } else if (key === 'o') {
        event.preventDefault();
        reclassifySelectedImage('hard_negative');
      } else if (key === 'p') {
        event.preventDefault();
        reclassifySelectedImage('reject');
      }
    }

    window.addEventListener('keydown', handleAnnotationRelabelKeyDown);
    return () => window.removeEventListener('keydown', handleAnnotationRelabelKeyDown);
  }, [view, mode, selectedImage, busy, reclassifySelectedImage]);

  async function fillMissingMetadataForImages(groupImages) {
    const filenames = (groupImages || []).map((image) => image.filename).filter(Boolean);
    if (!filenames.length) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const statuses = await Promise.all(
        filenames.map((filename) => api.metadataSuggestion(filename).then(
          (status) => ({ filename, status }),
          () => ({ filename, status: { status: 'not_requested' } }),
        )),
      );
      const candidates = statuses.filter(({ status }) => (
        !status || ['not_requested', 'failed'].includes(status.status)
      ));
      await Promise.all(candidates.map(({ filename, status }) => (
        api.queueMetadataSuggestion(filename, status?.status === 'failed')
      )));
      if (candidates.length) {
        setMetadataRefreshFilenames((current) => Array.from(new Set([
          ...current,
          ...candidates.map(({ filename }) => filename),
        ])));
        await Promise.all([refreshPools(true), refreshReviewImages(true)]);
      } else {
        await Promise.all([refreshPools(true), refreshReviewImages(true)]);
      }
      if (selectedImage) {
        api.metadataSuggestion(selectedImage.filename).then(setMetadataSuggestion).catch(() => {});
      }
      setNotice(candidates.length
        ? `Queued metadata enrichment for ${candidates.length} image(s). Existing suggested/reviewed/running metadata was skipped.`
        : 'No missing metadata in this batch. Existing suggested/reviewed/running metadata was skipped.');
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

  async function runExportWorkflow() {
    const runners = {
      annotation_audit: api.runAnnotationAudit,
      duplicate_audit: api.runDuplicateAudit,
      yolo_export: api.runYoloExport,
      mixed_yolo_export: api.runMixedYoloExport,
      manifest: api.runManifestExport,
      dataset_report: api.runDatasetReport,
    };
    const steps = Object.keys(runners);
    setExportPipeline({ active: true, completed: [], failed: [] });
    setError('');
    setNotice('Running audit and export workflow...');
    for (const taskKey of steps) {
      setRunningScript(taskKey);
      try {
        const result = await runners[taskKey]();
        setScriptResults((current) => ({ ...current, [taskKey]: result }));
        setExportPipeline((current) => ({
          ...current,
          completed: [...current.completed, taskKey],
          failed: result.ok ? current.failed : [...current.failed, taskKey],
        }));
        if (!result.ok) break;
      } catch (err) {
        setError(err.message);
        setExportPipeline((current) => ({
          ...current,
          completed: [...current.completed, taskKey],
          failed: [...current.failed, taskKey],
        }));
        break;
      } finally {
        setRunningScript(null);
      }
    }
    await Promise.all([refreshPools(true), refreshExportStatus(), refreshData()]).catch(() => {});
    setExportPipeline((current) => ({ ...current, active: false }));
    setNotice('Audit and export workflow finished. Check the progress row and advanced logs if anything failed.');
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

  async function uploadSyntheticAssets(kind, files) {
    if (!files?.length) return null;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = kind === 'foreground'
        ? await api.uploadSyntheticForegrounds(files)
        : await api.uploadSyntheticBackgrounds(files);
      const statusData = await api.syntheticStatus();
      setSyntheticStatus(statusData);
      setNotice(kind === 'foreground'
        ? `Uploaded ${result.uploaded || 0} vape cutout(s).`
        : `Uploaded ${result.uploaded || 0} background image(s).`);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function importUavvasteBackgrounds() {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.importUavvasteBackgrounds();
      const statusData = await api.syntheticStatus();
      setSyntheticStatus(statusData);
      setNotice(`Imported ${result.imported || 0} UAVVaste background(s), skipped ${result.skipped || 0} duplicate(s).`);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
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

  async function uploadRealImages(files, onProgress) {
    if (!files?.length) return null;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.uploadRealImages(files, onProgress);
      await Promise.all([refreshReviewImages(true), refreshPools(true)]);
      const skipped = result.skipped || [];
      const heicFailures = skipped.filter((item) => item.reason === 'heic_decode_failed');
      setNotice(heicFailures.length
        ? `Uploaded ${result.uploaded || 0} image(s) into Review. ${heicFailures.length} HEIC file(s) could not be decoded; see skipped reasons below.`
        : `Uploaded ${result.uploaded || 0} image(s) into Review. Skipped ${skipped.length}.`);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function uploadRealVideos(files, settings, onProgress) {
    if (!files?.length) return null;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.uploadRealVideos(files, settings, onProgress);
      await Promise.all([refreshReviewImages(true), refreshPools(true)]);
      setNotice(`Extracted ${result.extracted || 0} video frame(s) into Review.`);
      return result;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  function selectSingleImage(image) {
    setSelectedImage(image);
  }

  function reviewAiBatch(group) {
    const filenames = (group?.items || []).map((image) => image.filename).filter(Boolean);
    const firstFilename = filenames.find((filename) => aiDraftFilenames.has(filename)) || filenames[0];
    const firstImage = (group?.items || []).find((image) => image.filename === firstFilename) || null;
    setAiReviewBatch({ label: group.label, filenames, startedAt: Date.now() });
    if (firstImage) {
      setSelectedImage(firstImage);
      setView('annotation');
    }
    setNotice(`Reviewing AI draft labels for ${group.label}. Press Enter to accept current drafts and advance.`);
  }

  function reannotateFromAudit(image, mode = 'now') {
    if (!image) return;
    if (mode === 'later') {
      setReannotationLaterFilenames((current) => (
        current.includes(image.filename) ? current : [...current, image.filename]
      ));
      setNotice(`Queued ${image.filename} for re-annotation in the annotation tab.`);
      return;
    }
    setReannotationLaterFilenames((current) => current.filter((filename) => filename !== image.filename));
    setSelectedImage(image);
    setView('annotation');
  }

  async function deleteImageFromAudit(image) {
    if (!image?.filename) return null;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.deleteDatasetImage(image.filename);
      await Promise.all([
        refreshPools(false),
        refreshReviewImages(true),
        refreshExportStatus(),
        refreshMeasurementSummaries(),
        api.metadataCoverage().then(setCoverage),
        api.batchValidationSummary().then(setBatchValidationSummary),
      ]);
      setNotice(`Archived ${image.filename}. Removed ${result.coco?.annotations_removed || 0} COCO annotation(s) from the active dataset.`);
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setBusy(false);
    }
  }

  function clearPrompt() {
    setPoint(null);
    setSamPromptPoints([]);
    setProposal(null);
    setProposalId(null);
    setShowPostAcceptActions(false);
    setSam2Interaction(null);
  }

  function clearCurrentSam2Proposal(reason = 'user_cleared') {
    if (proposal || proposalId) {
      const nextInteraction = sam2Interaction?.filename === selectedImage?.filename ? {
        ...sam2Interaction,
        clearCount: (sam2Interaction.clearCount || 0) + 1,
      } : null;
      api.logSam2ReviewEvent({
        event: 'proposal_cleared',
        filename: selectedImage?.filename,
        proposal_id: proposalId,
        proposal,
        reason,
        interaction: nextInteraction ? {
          session_id: nextInteraction.sessionId,
          click_count_before_accept: nextInteraction.clickCountBeforeAccept || 0,
          corrective_click_count: nextInteraction.correctiveClickCount || 0,
          shift_click_count: nextInteraction.shiftClickCount || 0,
          polygon_edit_count: nextInteraction.polygonEditCount || 0,
          clear_count: nextInteraction.clearCount || 0,
        } : null,
      }).catch(() => {});
      if (nextInteraction) setSam2Interaction(nextInteraction);
    }
    setPoint(null);
    setSamPromptPoints([]);
    setProposal(null);
    setProposalId(null);
    setShowPostAcceptActions(false);
    setReplaceMode(false);
    setNotice('Current SAM2 proposal cleared.');
  }

  function findNextUnannotated(imageData = images, currentFilename = selectedImage?.filename) {
    const list = orderWithPushedBack(imageData?.unannotated || []);
    if (list.length === 0) return null;
    return list.find((image) => image.filename !== currentFilename) || list[0] || null;
  }

  function goToNextUnannotated({ pushCurrentToBack = false } = {}) {
    const currentFilename = selectedImage?.filename;
    const ordered = orderWithPushedBack(images.unannotated || []);
    const list = pushCurrentToBack && currentFilename
      ? [
          ...ordered.filter((image) => image.filename !== currentFilename),
          ...ordered.filter((image) => image.filename === currentFilename),
        ]
      : ordered;
    const nextImage = list.find((image) => image.filename !== currentFilename) || list[0] || null;
    if (!nextImage) {
      setNotice('No unannotated images available.');
      return;
    }
    if (pushCurrentToBack && currentFilename) {
      setPushedBackFilenames((current) => [...current.filter((filename) => filename !== currentFilename), currentFilename]);
      clearPrompt();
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
          <button className={view === 'home' ? 'selected' : ''} onClick={() => setView('home')}><Home size={16} /> Home</button>
          <button className={view === 'data_acquisition' ? 'selected' : ''} onClick={() => setView('data_acquisition')}><UploadCloud size={16} /> Data Acquisition</button>
          <button className={view === 'review' ? 'selected' : ''} onClick={() => setView('review')}>Review</button>
          <button className={view === 'annotation' ? 'selected' : ''} onClick={() => setView('annotation')}>Annotate</button>
          <button className={view === 'audit' ? 'selected' : ''} onClick={() => setView('audit')}>Audit / Export</button>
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
      {(notice || aiBatchProgress || busy) ? (
        <div className={view === 'annotation' ? 'toast-overlay annotation-toast-overlay' : 'toast-overlay'} aria-live="polite">
          {notice ? <div className="notice">{notice}</div> : null}
          {aiBatchProgress ? (
            <div className={aiBatchProgress.failed ? 'ai-batch-progress failed' : aiBatchProgress.done ? 'ai-batch-progress done' : 'ai-batch-progress'}>
              <div>
                <strong>{aiBatchProgress.label}</strong>
                <span>{aiBatchProgress.phase}</span>
                {aiBatchProgress.filename ? <small>{aiBatchProgress.filename}</small> : null}
              </div>
              <div className="ai-batch-progress-meter">
                <span>{aiBatchProgress.current}/{aiBatchProgress.total}</span>
                <div><i style={{ width: `${Math.round(((aiBatchProgress.current || 0) / Math.max(1, aiBatchProgress.total || 1)) * 100)}%` }} /></div>
              </div>
              {(aiBatchProgress.done || aiBatchProgress.failed) ? (
                <button type="button" onClick={() => setAiBatchProgress(null)}>Dismiss</button>
              ) : null}
            </div>
          ) : null}
          {busy ? <div className="busy"><Loader2 size={16} className="spin" /> Working...</div> : null}
        </div>
      ) : null}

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
        <main className="annotation-focus-main">
          <aside className="focus-drawer focus-drawer-left" aria-label="Image queue drawer">
            <div className="focus-edge-hint focus-edge-hint-left">Images</div>
            <div className="focus-drawer-content">
              <ImageList
                images={filteredImages}
                selectedFilename={mode === 'single' ? selectedImage?.filename : null}
                filterText={filterText}
                onFilter={setFilterText}
                onSelect={selectSingleImage}
                onFillMetadata={fillMissingMetadataForImages}
                onBatchAiLabel={generateAiDraftsForBatch}
                onReviewAiBatch={reviewAiBatch}
                onNavigationListChange={setAnnotationNavigationList}
                keyboardNavigationEnabled={!sam2ModeActive && !aiModeActive && !aiReviewBatch}
                aiDraftFilenames={aiDraftFilenames}
              />
            </div>
          </aside>
          <section className="workspace annotation-workspace">
            {mode === 'empty' ? <EmptyWorkspace /> : null}
            {mode === 'single' ? (
              <>
                <div className="selected-title">
                  <form className="add-tag-form" onSubmit={addAnnotationClass}>
                    <label>
                      <span>Add tag</span>
                      <input
                        value={newAnnotationClassName}
                        onChange={(event) => setNewAnnotationClassName(event.target.value)}
                        placeholder="e.g. battery"
                        disabled={addingAnnotationClass || busy}
                      />
                    </label>
                    <button type="submit" disabled={addingAnnotationClass || busy || !newAnnotationClassName.trim()}>
                      {addingAnnotationClass ? 'Adding' : 'Save'}
                    </button>
                  </form>
                  <div className="annotation-title-copy">
                    <h2>{selectedImage?.filename || 'No image selected'}</h2>
                    <p>
                      {annotations.length} accepted annotation(s){selectedAnnotation ? ` | selected #${selectedAnnotation.id}` : ''}
                    </p>
                  </div>
                  <RelabelPanel image={selectedImage} busy={busy} onRelabel={reclassifySelectedImage} compact />
                  {aiReviewBatch ? (
                    <div className="ai-review-pill">
                      <strong>Review AI</strong>
                      <span>{aiReviewBatch.label}</span>
                    </div>
                  ) : null}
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
                  annotationClasses={annotationClasses}
                  point={point}
                  promptPoints={samPromptPoints}
                  activeClass={activeAnnotationClass}
                  selectedAnnotationId={selectedAnnotationId}
                  pendingAnnotationEdit={pendingAnnotationEdit}
                  navigationPosition={annotationNavigationPosition}
                  metadataReadiness={selectedMetadataReadiness}
                  onSelectAnnotation={(annotationId) => setSelectedAnnotationId(annotationId)}
                  onChangeAcceptedAnnotation={(nextAnnotation) => {
                    setPendingAnnotationEdit(nextAnnotation);
                    setSelectedAnnotationId(nextAnnotation.id);
                    setNotice('Accepted bbox adjusted. Press Enter to save this edit.');
                  }}
                  onClearProposal={() => clearCurrentSam2Proposal('frame_x')}
                  onDeleteAnnotation={deleteAnnotation}
                  onRejectAiDraft={rejectAiDraft}
                  proposalEditingEnabled={sam2ModeActive && Boolean(proposal)}
                  onChangeProposal={(nextProposal) => {
                    setProposal(nextProposal);
                    setProposalId(null);
                    setSam2Interaction((current) => current?.filename === selectedImage?.filename ? {
                      ...current,
                      polygonEditCount: (current.polygonEditCount || 0) + 1,
                    } : current);
                    api.logSam2ReviewEvent({
                      event: 'polygon_edited',
                      filename: selectedImage?.filename,
                      proposal_id: proposalId,
                      proposal: nextProposal,
                      interaction: sam2Interaction?.filename === selectedImage?.filename ? {
                        session_id: sam2Interaction.sessionId,
                        polygon_edit_count: (sam2Interaction.polygonEditCount || 0) + 1,
                      } : null,
                    }).catch(() => {});
                    setNotice(nextProposal?.edited_bbox
                      ? 'BBox edited. Press Enter to refine SAM2 from this box.'
                      : 'Polygon edited. Accept will save the refined mask.');
                  }}
                  onClickPoint={(nextPoint, clickMeta = {}) => {
                    if (busy || !sam2ModeActive || !status?.sam2?.available) return;
                    const nextPromptPoints = clickMeta.shiftKey && proposal
                      ? [...(samPromptPoints.length ? samPromptPoints : [point].filter(Boolean)), nextPoint]
                      : [nextPoint];
                    if (clickMeta.shiftKey && proposal) {
                      setSam2Interaction((current) => current?.filename === selectedImage?.filename ? {
                        ...current,
                        shiftClickCount: (current.shiftClickCount || 0) + 1,
                      } : current);
                      setPoint(nextPoint);
                      setSamPromptPoints(nextPromptPoints);
                      setShowPostAcceptActions(false);
                      setBusy(true);
                      setError('');
                      api.propose({
                        filename: selectedImage.filename,
                        prompt_type: 'point',
                        point: nextPoint,
                      }).then((data) => {
                        if (!data.proposal) {
                          setNotice('SAM2 did not return a mask for the added point, so the previous proposal was kept.');
                          return;
                        }
                        const mergedProposal = withProposalClass(
                          mergeSam2Proposals(proposal, data.proposal, nextPromptPoints),
                          proposal.category_name || proposal.class_name || activeAnnotationClass,
                        );
                        setProposal(mergedProposal);
                        setProposalId(null);
                        setNotice(`Merged the existing ${mergedProposal.category_name?.replaceAll('_', ' ') || 'object'} proposal with the Shift-click proposal. Review before accepting.`);
                      }).catch((err) => {
                        setError(err.message);
                      }).finally(() => {
                        setBusy(false);
                      });
                      return;
                    }
                    setPoint(nextPoint);
                    setSamPromptPoints(nextPromptPoints);
                    if (!clickMeta.shiftKey) {
                      setProposal(null);
                      setProposalId(null);
                    }
                    setShowPostAcceptActions(false);
                    runSam(nextPoint, nextPromptPoints, { preserveExistingOnEmpty: clickMeta.shiftKey });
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
                <div className="focus-bottom-drawer annotation-metadata-drawer" aria-label="Failure-mode metadata drawer">
                  <div className="focus-bottom-hint">Failure-mode metadata</div>
                  <div className="focus-bottom-content">
                    <MetadataPanel
                      metadata={metadata}
                      options={metadataOptions}
                      suggestionStatus={metadataSuggestion}
                      busy={busy}
                      onSave={saveMetadata}
                      onRefreshSuggestion={() => selectedImage ? api.metadataSuggestion(selectedImage.filename).then(setMetadataSuggestion) : Promise.resolve()}
                      onRegenerateSuggestion={() => selectedImage ? api.queueMetadataSuggestion(selectedImage.filename, true).then(setMetadataSuggestion) : Promise.resolve()}
                    />
                  </div>
                </div>
              </>
            ) : null}
            <CoverageDashboard coverage={coverage} />
          </section>
          <aside className="focus-drawer focus-drawer-right" aria-label="Annotation tools drawer">
            <div className="focus-edge-hint focus-edge-hint-right">Tools</div>
            <div className="focus-drawer-content panel">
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
                  {!sessionActive ? (
                    <>
                      <button className="primary" disabled={busy} onClick={() => startAnnotationSession('sam2')}>Go into SAM2 mode</button>
                      <button className="primary" disabled={busy} onClick={() => startAnnotationSession('grounded_sam2')}>Go into AI mode</button>
                    </>
                  ) : null}
                  {sessionActive ? (
                    <button className="secondary danger-soft" disabled={busy} onClick={endAnnotationSession}>End session</button>
                  ) : null}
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
                  annotationClasses={annotationClasses}
                  activeClass={activeAnnotationClass}
                  onActiveClassChange={changeActiveAnnotationClass}
                  selectedAnnotationId={selectedAnnotationId}
                  replaceMode={replaceMode}
                  samAvailable={Boolean(status?.sam2?.available)}
                  busy={busy || !sam2ModeActive}
                  onAccept={acceptProposal}
                  onClear={() => clearCurrentSam2Proposal('panel_clear')}
                  onSelectAnnotation={setSelectedAnnotationId}
                  onDelete={() => deleteAnnotation()}
                  onStartReplace={() => {
                    setReplaceMode(true);
                    clearPrompt();
                  }}
                  onConfirmReplace={confirmReplace}
                  showPostAcceptActions={showPostAcceptActions}
                  canGoNext={Boolean(findNextUnannotated(images))}
                  onStayOnImage={() => {
                    setShowPostAcceptActions(false);
                    setNotice(`Ready to annotate another ${activeAnnotationClass} in this image.`);
                  }}
                  onNextUnannotated={goToNextUnannotated}
                />
              </div>
            ) : null}
            {mode === 'single' && (aiModeActive || aiReviewBatch) ? (
              <div className={aiModeActive || aiReviewBatch ? 'tool-panel active-tool' : 'tool-panel'}>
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
                  busy={busy || (!aiModeActive && !aiReviewBatch)}
                  onGenerate={generateAiDrafts}
                  onRefresh={() => refreshAiProposalStatus(selectedImage?.filename)}
                  onAccept={acceptAiDraft}
                  onAcceptAll={(proposalIds) => acceptAllAiDrafts(proposalIds, { advanceWithinBatch: Boolean(aiReviewBatch) })}
                  onReject={rejectAiDraft}
                  onRejectAll={rejectAllAiDrafts}
                />
              </div>
            ) : null}
            {mode === 'single' ? (
              <AnnotationMeasurementPanel
                sessionActive={sessionActive}
                elapsedMs={sessionElapsedMs}
                sam2Summary={sam2ReviewSummary}
                metadataSummary={metadataReviewSummary}
                sessionStats={annotationSessionStats}
              />
            ) : null}
            </div>
          </aside>
        </main>
      ) : null}

      {view === 'review' ? (
        <main className="review-main review-focus-main">
          <section className="workspace review-focus-page">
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
              metadata={reviewMetadata}
              metadataOptions={reviewMetadataOptions}
              metadataSuggestion={reviewMetadataSuggestion}
              onSaveMetadata={saveReviewMetadata}
              onRefreshMetadataSuggestion={() => selectedReviewImage
                ? api.metadataSuggestion(selectedReviewImage.filename).then(setReviewMetadataSuggestion)
                : Promise.resolve()}
              onRegenerateMetadataSuggestion={() => selectedReviewImage
                ? api.queueMetadataSuggestion(selectedReviewImage.filename, true).then(setReviewMetadataSuggestion)
                : Promise.resolve()}
            />
            <CoverageDashboard coverage={coverage} />
          </section>
        </main>
      ) : null}

      {view === 'audit' ? (
        <main className="review-main">
          <section className="workspace">
            <AuditExportPanel
              availability={exportAvailability}
              results={scriptResults}
              runningKey={runningScript}
              onRun={runExportTask}
              onRunAll={runExportWorkflow}
              exportPipeline={exportPipeline}
              annotatedImages={images.annotated || []}
              annotationClasses={annotationClasses}
              batchSummary={batchValidationSummary}
              state={datasetState}
              onFillMetadata={fillMissingMetadataForImages}
              onReannotate={reannotateFromAudit}
              onDeleteImage={deleteImageFromAudit}
              onMetadataSaved={() => Promise.all([
                refreshPools(true),
                refreshReviewImages(true),
                api.metadataCoverage().then(setCoverage),
                api.batchValidationSummary().then(setBatchValidationSummary),
              ])}
            />
          </section>
        </main>
      ) : null}

      {view === 'data_acquisition' ? (
        <main className="review-main">
          <section className="workspace">
            <StatusSummary title="Data Acquisition Status">
              <MiniMetric label="URLs found last run" value={datasetState?.collect?.last_run_urls_found || 0} />
              <MiniMetric label="Accepted into Review last run" value={datasetState?.collect?.last_run_accepted_into_review || 0} />
              <MiniMetric label="Duplicates skipped last run" value={datasetState?.collect?.last_run_duplicates_skipped || 0} />
              <MiniMetric label="Current Review queue" value={datasetState?.collect?.current_review_queue_count ?? reviewImages.length} />
              <MiniMetric label="Synthetic pending" value={syntheticStatus?.counts?.pending_generated_images || 0} />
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
              onUploadSyntheticAssets={uploadSyntheticAssets}
              onImportUavvasteBackgrounds={importUavvasteBackgrounds}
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
              onUploadRealImages={uploadRealImages}
              onUploadRealVideos={uploadRealVideos}
              workflow="both"
            />
          </section>
        </main>
      ) : null}
    </div>
  );
}
