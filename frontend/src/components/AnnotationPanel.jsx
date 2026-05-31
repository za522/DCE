import { Check, MousePointerClick, Trash2, RefreshCcw, X } from 'lucide-react';

export default function AnnotationPanel({
  image,
  annotations,
  point,
  proposal,
  selectedAnnotationId,
  replaceMode,
  samAvailable,
  busy,
  onAccept,
  onClear,
  onSelectAnnotation,
  onDelete,
  onStartReplace,
  onConfirmReplace,
  autoAdvance,
  onToggleAutoAdvance,
  showPostAcceptActions,
  canGoNext,
  onStayOnImage,
  onNextUnannotated,
}) {
  return (
    <section className="annotation-panel">
      <section>
        <h2>Annotation</h2>
        <div className="stat-line"><span>Status</span><strong>{annotations.length > 0 ? 'Annotated' : 'Unannotated'}</strong></div>
        <div className="stat-line"><span>Accepted</span><strong>{annotations.length}</strong></div>
        <div className="stat-line"><span>Current point</span><strong>{point ? `${point.x}, ${point.y}` : 'None'}</strong></div>
        <div className="stat-line"><span>SAM 2</span><strong>{samAvailable ? 'Available' : 'Unavailable'}</strong></div>
        <label className="inline-toggle">
          <input type="checkbox" checked={autoAdvance} onChange={(event) => onToggleAutoAdvance(event.target.checked)} />
          <span>Auto-advance to next unannotated image after Accept</span>
        </label>
      </section>

      <section className="actions">
        <div className={samAvailable ? 'sam-click-status ok' : 'sam-click-status warn'}>
          <MousePointerClick size={16} />
          <span>{samAvailable ? 'Click the image to run SAM 2' : 'SAM 2 unavailable'}</span>
        </div>
        <button disabled={!proposal || busy || replaceMode} onClick={onAccept}>
          <Check size={16} /> Accept as new
        </button>
        <button disabled={!proposal || !replaceMode || busy} onClick={onConfirmReplace}>
          <RefreshCcw size={16} /> Confirm replace
        </button>
        <button disabled={busy} onClick={onClear}>
          <X size={16} /> Clear
        </button>
      </section>

      {proposal ? (
        <section className="proposal-box">
          <h2>Current Proposal</h2>
          <div className="stat-line"><span>Score</span><strong>{Number(proposal.score || 0).toFixed(3)}</strong></div>
          <div className="bbox">{JSON.stringify(proposal.bbox)}</div>
        </section>
      ) : null}

      {showPostAcceptActions ? (
        <section className="next-actions">
          <h2>Next Step</h2>
          <p className="muted">Stay here if this image has another vape, or move to the next unannotated image.</p>
          <div className="split-actions">
            <button disabled={busy} onClick={onStayOnImage}>Annotate another vape</button>
            <button className="primary" disabled={busy || !canGoNext} onClick={onNextUnannotated}>Next unannotated image</button>
          </div>
        </section>
      ) : null}

      <section>
        <h2>Existing Annotations</h2>
        {annotations.length === 0 ? <p className="muted">No accepted annotations yet.</p> : null}
        <div className="annotation-rows">
          {annotations.map((ann, index) => (
            <button
              key={ann.id}
              className={selectedAnnotationId === ann.id ? 'selected' : ''}
              onClick={() => onSelectAnnotation(ann.id)}
            >
              <span>A{index + 1} #{ann.id}</span>
              <small>{JSON.stringify(ann.bbox)}</small>
            </button>
          ))}
        </div>
        <div className="split-actions">
          <button disabled={!selectedAnnotationId || busy} onClick={onDelete}>
            <Trash2 size={16} /> Delete
          </button>
          <button disabled={!selectedAnnotationId || busy} onClick={onStartReplace}>
            <RefreshCcw size={16} /> Replace
          </button>
        </div>
        {replaceMode ? <p className="replace-note">Replace mode is active. Click a new point on the image, then confirm replace.</p> : null}
      </section>
    </section>
  );
}
