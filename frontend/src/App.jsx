import { useEffect, useMemo, useState } from 'react';
import { AlertCircle, Database, Loader2 } from 'lucide-react';
import { api } from './api/client.js';
import ImageList from './components/ImageList.jsx';
import ImageCanvas from './components/ImageCanvas.jsx';
import AnnotationPanel from './components/AnnotationPanel.jsx';
import MetadataPanel from './components/MetadataPanel.jsx';

const EMPTY_IMAGES = { all: [], annotated: [], unannotated: [], counts: {} };

export default function App() {
  const [status, setStatus] = useState(null);
  const [images, setImages] = useState(EMPTY_IMAGES);
  const [selectedImage, setSelectedImage] = useState(null);
  const [annotations, setAnnotations] = useState([]);
  const [metadata, setMetadata] = useState(null);
  const [point, setPoint] = useState(null);
  const [proposal, setProposal] = useState(null);
  const [proposalId, setProposalId] = useState(null);
  const [selectedAnnotationId, setSelectedAnnotationId] = useState(null);
  const [replaceMode, setReplaceMode] = useState(false);
  const [imageSize, setImageSize] = useState({ naturalWidth: 0, naturalHeight: 0, displayWidth: 0, displayHeight: 0 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function refreshPools(keepSelection = true) {
    const [statusData, imageData] = await Promise.all([api.status(), api.curatedPositive()]);
    setStatus(statusData);
    setImages(imageData);
    if (!selectedImage || !keepSelection) {
      const first = imageData.unannotated[0] || imageData.annotated[0] || null;
      setSelectedImage(first);
    } else {
      const refreshed = imageData.all.find((item) => item.filename === selectedImage.filename);
      if (refreshed) setSelectedImage(refreshed);
    }
  }

  async function loadSelected(filename) {
    if (!filename) return;
    const [annData, metaData] = await Promise.all([
      api.annotations(filename),
      api.metadata(filename).catch(() => ({ metadata: null })),
    ]);
    setAnnotations(annData.annotations || []);
    setMetadata(metaData.metadata);
  }

  useEffect(() => {
    refreshPools(false).catch((err) => setError(err.message));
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

  const selectedAnnotation = useMemo(
    () => annotations.find((ann) => ann.id === selectedAnnotationId),
    [annotations, selectedAnnotationId],
  );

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
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function clearPrompt() {
    setPoint(null);
    setProposal(null);
    setProposalId(null);
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>UAVape Annotation</h1>
          <p>SAM-assisted COCO annotation for curated positive images.</p>
        </div>
        <div className="status-strip">
          <span><Database size={16} /> {images.counts.all || 0} positives</span>
          <span>{images.counts.unannotated || 0} unannotated</span>
          <span>{images.counts.annotated || 0} annotated</span>
          <span>{status?.coco_annotations ?? 0} COCO anns</span>
          <span className={status?.sam2?.available ? 'ok' : 'bad'}>{status?.sam2?.available ? 'SAM 2 ready' : 'SAM 2 unavailable'}</span>
        </div>
      </header>

      {error ? <div className="error"><AlertCircle size={18} /> {error}</div> : null}
      {busy ? <div className="busy"><Loader2 size={18} className="spin" /> Working...</div> : null}

      <main>
        <ImageList images={images} selectedFilename={selectedImage?.filename} onSelect={setSelectedImage} />
        <section className="workspace">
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
          <MetadataPanel metadata={metadata} />
        </section>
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
      </main>
    </div>
  );
}
