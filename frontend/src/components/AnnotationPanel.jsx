import { Check, MousePointerClick, Trash2, RefreshCcw, X } from 'lucide-react';

function annotationClassName(annotation) {
  if (annotation?.category_name) return annotation.category_name;
  return Number(annotation?.category_id) === 2 ? 'lighter' : 'vape';
}

function classLabel(className) {
  return String(className || 'vape').replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function AnnotationPanel({
  image,
  annotations,
  point,
  proposal,
  annotationClasses,
  activeClass,
  onActiveClassChange,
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
  showPostAcceptActions,
  canGoNext,
  onStayOnImage,
  onNextUnannotated,
}) {
  const classes = annotationClasses?.length ? annotationClasses : [{ id: 1, name: 'vape', color: '#19e17a' }];
  const activeLabel = classLabel(activeClass);
  const proposalNeedsBoxRefine = Boolean(proposal?.edited_bbox);
  return (
    <section className="annotation-panel">
      <section>
        <h2>Annotation</h2>
        <div className="stat-line"><span>Status</span><strong>{annotations.length > 0 ? 'Annotated' : 'Unannotated'}</strong></div>
        <div className="stat-line"><span>Accepted</span><strong>{annotations.length}</strong></div>
        <div className="stat-line"><span>Current point</span><strong>{point ? `${point.x}, ${point.y}` : 'None'}</strong></div>
        <div className="stat-line"><span>SAM 2</span><strong>{samAvailable ? 'Available' : 'Unavailable'}</strong></div>
        <div className="class-picker" role="group" aria-label="Active annotation class">
          {classes.map((item, index) => (
            <button
              key={item.id || item.name}
              type="button"
              className={`class-chip${activeClass === item.name ? ' selected' : ''}`}
              style={{ '--class-color': item.color || '#19e17a' }}
              title={`Press ${index + 1} for ${classLabel(item.name)}`}
              onClick={() => onActiveClassChange(item.name)}
            >
              <span />
              {classLabel(item.name)}
              {index < 9 ? <kbd>{index + 1}</kbd> : null}
            </button>
          ))}
        </div>
      </section>

      <section className="actions">
        <div className={samAvailable ? 'sam-click-status ok' : 'sam-click-status warn'}>
          <MousePointerClick size={16} />
          <span>{samAvailable ? 'Click the image to run SAM 2' : 'SAM 2 unavailable'}</span>
        </div>
        <button disabled={!proposal || busy || replaceMode || proposalNeedsBoxRefine} onClick={onAccept} title="Enter">
          <Check size={16} /> {proposalNeedsBoxRefine ? 'Enter refines box first' : `Accept as ${activeLabel}`}
        </button>
        <button disabled={!proposal || !replaceMode || busy} onClick={onConfirmReplace}>
          <RefreshCcw size={16} /> Replace as {activeLabel}
        </button>
        <button disabled={busy} onClick={onClear} title="Delete">
          <X size={16} /> Clear
        </button>
      </section>

      {proposal ? (
        <section className="proposal-box">
          <h2>Current Proposal</h2>
          <div className="stat-line"><span>Score</span><strong>{Number(proposal.score || 0).toFixed(3)}</strong></div>
          {proposalNeedsBoxRefine ? (
            <div className="stat-line"><span>Edited box</span><strong>Enter to refine</strong></div>
          ) : null}
          <div className="bbox">{JSON.stringify(proposal.bbox)}</div>
        </section>
      ) : null}

      {showPostAcceptActions ? (
        <section className="next-actions">
          <h2>Next Step</h2>
          <p className="muted">Stay here if this image has another target object, or move to the next unannotated image.</p>
          <div className="split-actions">
            <button disabled={busy} onClick={onStayOnImage}>Annotate another object</button>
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
              className={`${selectedAnnotationId === ann.id ? 'selected' : ''} class-${annotationClassName(ann)}`}
              onClick={() => onSelectAnnotation(ann.id)}
            >
              <span>{classLabel(annotationClassName(ann))} A{index + 1} #{ann.id}</span>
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
