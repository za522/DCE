import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, Database, Loader2 } from 'lucide-react';
import { api } from './api/client.js';
import ImageList from './components/ImageList.jsx';
import ImageCanvas from './components/ImageCanvas.jsx';
import AnnotationPanel from './components/AnnotationPanel.jsx';
import MetadataPanel from './components/MetadataPanel.jsx';
import CoverageDashboard from './components/CoverageDashboard.jsx';
import BatchMetadataPanel from './components/BatchMetadataPanel.jsx';
import BatchConfirmPanel from './components/BatchConfirmPanel.jsx';
import BatchWorkspace from './components/BatchWorkspace.jsx';
import EmptyWorkspace from './components/EmptyWorkspace.jsx';
import CurationPanel from './components/CurationPanel.jsx';
import AuditExportPanel from './components/AuditExportPanel.jsx';
import ImageCollectionPanel from './components/ImageCollectionPanel.jsx';

const EMPTY_IMAGES = { all: [], annotated: [], unannotated: [], counts: {} };

export default function App() {
  const [status, setStatus] = useState(null);
  const [view, setView] = useState('annotation');
  const [images, setImages] = useState(EMPTY_IMAGES);
  const [reviewImages, setReviewImages] = useState([]);
  const [selectedReviewImage, setSelectedReviewImage] = useState(null);
  const [selectedImage, setSelectedImage] = useState(null);
  const [annotations, setAnnotations] = useState([]);
  const [metadata, setMetadata] = useState(null);
  const [metadataOptions, setMetadataOptions] = useState({});
  const [coverage, setCoverage] = useState(null);
  const [exportAvailability, setExportAvailability] = useState(null);
  const [scriptResults, setScriptResults] = useState({});
  const [runningScript, setRunningScript] = useState(null);
  const [collectionConfig, setCollectionConfig] = useState(null);
  const [collectionLastRun, setCollectionLastRun] = useState(null);
  const [querySuggestions, setQuerySuggestions] = useState(null);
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
  const [selectedBatch, setSelectedBatch] = useState(new Set());
  const [pendingBatch, setPendingBatch] = useState(null);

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
    setStatus(statusData);
    setImages(imageData);
    setCoverage(coverageData);
    if (selectedImage && keepSelection) {
      const refreshed = imageData.all.find((item) => item.filename === selectedImage.filename);
      if (refreshed) setSelectedImage(refreshed);
      else setSelectedImage(null);
    }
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
    const [configData, lastRunData] = await Promise.all([
      api.collectionConfig(),
      api.collectionLastRun(),
    ]);
    setCollectionConfig(configData);
    setCollectionLastRun(lastRunData?.ok === false ? null : lastRunData);
    return { configData, lastRunData };
  }

  async function loadSelected(filename) {
    if (!filename) return;
    const [annData, metaData] = await Promise.all([
      api.annotations(filename),
      api.metadata(filename).catch(() => ({ metadata: null })),
    ]);
    setAnnotations(annData.annotations || []);
    setMetadata(metaData.metadata);
    setMetadataOptions(metaData.options || {});
  }

  useEffect(() => {
    Promise.all([refreshPools(false), refreshReviewImages(false), refreshExportStatus(), refreshCollectionStatus()]).catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!selectedImage) return;
    setPoint(null);
    setProposal(null);
    setProposalId(null);
    setSelectedAnnotationId(null);
    setReplaceMode(false);
    loadSelected(selectedImage.filename).catch((err) => setError(err.message));
  }, [selectedImage?.filename]);

  useEffect(() => {
    const selected = images.all.filter((image) => selectedBatch.has(image.filename));
    if (selected.length === 0) {
      setSelectedImage(null);
      setAnnotations([]);
      setMetadata(null);
      clearPrompt();
      setSelectedAnnotationId(null);
      setReplaceMode(false);
      return;
    }
    if (selected.length === 1) {
      setSelectedImage(selected[0]);
      return;
    }
    clearPrompt();
    setSelectedAnnotationId(null);
    setReplaceMode(false);
  }, [images.all, selectedBatch]);

  const selectedAnnotation = useMemo(
    () => annotations.find((ann) => ann.id === selectedAnnotationId),
    [annotations, selectedAnnotationId],
  );

  const selectedBatchImages = useMemo(
    () => images.all.filter((image) => selectedBatch.has(image.filename)),
    [images.all, selectedBatch],
  );

  const batchPreviewImages = useMemo(() => {
    if (!pendingBatch) return [];
    return pendingBatch.scope === 'filtered' ? filteredImages.all : selectedBatchImages;
  }, [filteredImages.all, pendingBatch, selectedBatchImages]);
  const mode = selectedBatch.size >= 2 ? 'batch' : (selectedBatch.size === 1 && selectedImage ? 'single' : 'empty');

  async function runSam() {
    if (!selectedImage || !point) return;
    setBusy(true);
    setError('');
    try {
      const data = await api.propose({
        filename: selectedImage.filename,
        prompt_type: 'point',
        point,
      });
      setProposal(data.proposal);
      setProposalId(data.proposal_id);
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
      await Promise.all([loadSelected(selectedImage.filename), refreshPools(true)]);
      clearPrompt();
      setNotice('Accepted annotation appended.');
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
      const coverageData = await api.metadataCoverage();
      setCoverage(coverageData);
      setNotice('Metadata saved.');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function applyBatchMetadata() {
    if (!pendingBatch) return;
    const filenames = batchPreviewImages.map((image) => image.filename);
    if (filenames.length === 0) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const result = await api.updateMetadataBatch({
        filenames,
        updates: pendingBatch.updates,
        overwrite: pendingBatch.overwrite,
      });
      if (selectedImage) {
        await loadSelected(selectedImage.filename);
      }
      const coverageData = await api.metadataCoverage();
      setCoverage(coverageData);
      setNotice(`Batch metadata updated ${result.updated_count} image(s); skipped ${result.skipped_count}.`);
      setPendingBatch(null);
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
      yolo_export: api.runYoloExport,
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

  function toggleBatch(filename) {
    setSelectedBatch((current) => {
      const next = new Set(current);
      if (next.has(filename)) next.delete(filename);
      else next.add(filename);
      return next;
    });
  }

  function selectSingleImage(image) {
    setSelectedBatch(new Set([image.filename]));
  }

  function selectVisibleImages() {
    setSelectedBatch((current) => {
      const next = new Set(current);
      filteredImages.all.forEach((image) => next.add(image.filename));
      return next;
    });
  }

  function clearPrompt() {
    setPoint(null);
    setProposal(null);
    setProposalId(null);
  }

  function clearBatchSelection() {
    setSelectedBatch(new Set());
    setPendingBatch(null);
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>UAVape Annotation</h1>
          <p>SAM-assisted COCO annotation for curated positive images.</p>
        </div>
        <nav className="view-tabs" aria-label="Workspace">
          <button className={view === 'annotation' ? 'selected' : ''} onClick={() => setView('annotation')}>Annotation</button>
          <button className={view === 'review' ? 'selected' : ''} onClick={() => setView('review')}>Review</button>
          <button className={view === 'collection' ? 'selected' : ''} onClick={() => setView('collection')}>Collect</button>
          <button className={view === 'audit' ? 'selected' : ''} onClick={() => setView('audit')}>Audit / Export</button>
        </nav>
        <div className="status-strip">
          <span>{status?.review_images ?? reviewImages.length} review</span>
          <span><Database size={16} /> {images.counts.all || 0} positives</span>
          <span>{images.counts.unannotated || 0} unannotated</span>
          <span>{images.counts.annotated || 0} annotated</span>
          <span>{status?.coco_annotations ?? 0} COCO anns</span>
          <span className={status?.sam2?.available ? 'ok' : 'bad'}>{status?.sam2?.available ? 'SAM 2 ready' : 'SAM 2 unavailable'}</span>
        </div>
      </header>

      {error ? <div className="error"><AlertCircle size={18} /> {error}</div> : null}
      {notice ? <div className="notice">{notice}</div> : null}
      {busy ? <div className="busy"><Loader2 size={18} className="spin" /> Working...</div> : null}

      {view === 'annotation' ? (
        <main>
          <ImageList
            images={filteredImages}
            selectedFilename={mode === 'single' ? selectedImage?.filename : null}
            selectedBatch={selectedBatch}
            filterText={filterText}
            onFilter={setFilterText}
            onSelect={selectSingleImage}
            onToggleBatch={toggleBatch}
            onSelectVisible={selectVisibleImages}
            onClearBatch={clearBatchSelection}
          />
          <section className="workspace">
            {mode === 'empty' ? <EmptyWorkspace /> : null}
            {mode === 'single' ? (
              <>
                <div className="selected-title">
                  <div>
                    <h2>{selectedImage?.filename || 'No image selected'}</h2>
                    <p>{annotations.length} accepted annotation(s){selectedAnnotation ? ` | selected #${selectedAnnotation.id}` : ''}</p>
                  </div>
                </div>
                <ImageCanvas
                  image={selectedImage}
                  imageSize={imageSize}
                  onImageSize={setImageSize}
                  annotations={annotations}
                  proposal={proposal}
                  point={point}
                  selectedAnnotationId={selectedAnnotationId}
                  onClickPoint={(nextPoint) => {
                    setPoint(nextPoint);
                    setProposal(null);
                    setProposalId(null);
                  }}
                />
                <MetadataPanel metadata={metadata} options={metadataOptions} busy={busy} onSave={saveMetadata} />
              </>
            ) : null}
            {mode === 'batch' ? <BatchWorkspace images={selectedBatchImages} /> : null}
            <CoverageDashboard coverage={coverage} />
          </section>
          <aside className="panel">
            {mode === 'empty' ? (
              <section>
                <h2>Controls</h2>
                <p className="muted">Select one image for annotation, or select multiple checkboxes for batch metadata.</p>
              </section>
            ) : null}
            {mode === 'single' ? (
              <AnnotationPanel
                image={selectedImage}
                annotations={annotations}
                point={point}
                proposal={proposal}
                selectedAnnotationId={selectedAnnotationId}
                replaceMode={replaceMode}
                samAvailable={Boolean(status?.sam2?.available)}
                busy={busy}
                onRunSam={runSam}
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
              />
            ) : null}
            {mode === 'batch' ? (
              <BatchMetadataPanel
                options={metadataOptions}
                selectedCount={selectedBatch.size}
                filteredCount={filteredImages.all.length}
                selectedPreviewImages={selectedBatchImages}
                filteredPreviewImages={filteredImages.all}
                busy={busy}
                onConfirm={setPendingBatch}
              />
            ) : null}
          </aside>
        </main>
      ) : null}

      {view === 'review' ? (
        <main className="review-main">
          <section className="workspace">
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
            <AuditExportPanel
              availability={exportAvailability}
              results={scriptResults}
              runningKey={runningScript}
              onRun={runExportTask}
            />
          </section>
        </main>
      ) : null}

      {view === 'collection' ? (
        <main className="review-main">
          <section className="workspace">
            <ImageCollectionPanel
              config={collectionConfig}
              lastRun={collectionLastRun}
              busy={busy}
              suggestions={querySuggestions}
              onSuggest={getQuerySuggestions}
              onRun={runCollection}
              onForceIngest={forceIngestDuplicate}
            />
          </section>
        </main>
      ) : null}
      <BatchConfirmPanel
        pending={pendingBatch}
        images={batchPreviewImages}
        busy={busy}
        onCancel={() => setPendingBatch(null)}
        onApply={applyBatchMetadata}
      />
    </div>
  );
}
