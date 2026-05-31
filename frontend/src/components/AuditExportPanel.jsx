import { AlertTriangle, CheckCircle2, Clock, FileText, Loader2, Play, XCircle } from 'lucide-react';
import { useMemo, useState } from 'react';
import { imageUrl, thumbnailUrl } from '../api/client.js';

const TASKS = [
  {
    key: 'annotation_audit',
    title: 'Annotation Audit',
    description: 'Checks COCO annotation structure, category IDs, bbox bounds, and missing/invalid labels.',
    runLabel: 'Run annotation audit',
    statusKey: 'annotation_audit',
  },
  {
    key: 'duplicate_audit',
    title: 'Duplicate Audit',
    description: 'Checks dataset-level duplicate and near-duplicate images across review/curated/rejected.',
    runLabel: 'Run duplicate image audit',
    statusKey: 'duplicate_audit',
    warning: 'Duplicate audit is report-only. It does not delete or merge images.',
  },
  {
    key: 'yolo_export',
    title: 'COCO to YOLO Export',
    description: 'Exports accepted COCO annotations into a YOLO-ready annotation pool.',
    runLabel: 'Run YOLO export',
    statusKey: 'yolo_export',
    warning: 'Split-based YOLO export is deferred. This panel creates an unsplit YOLO-ready annotation pool.',
  },
  {
    key: 'mixed_yolo_export',
    title: 'Real + Synthetic YOLO Pool',
    description: 'Builds a separate YOLO pool from the real export plus promoted synthetic samples.',
    runLabel: 'Build mixed YOLO pool',
    statusKey: 'mixed_yolo_export',
    warning: 'Uses only promoted synthetic images. COCO and the real-only YOLO export are not modified.',
  },
  {
    key: 'manifest',
    title: 'Manifest Generation',
    description: 'Creates a CSV inventory of images, metadata, splits and label status. YOLO does not use this directly; it is for dataset tracking and reporting.',
    runLabel: 'Generate manifest',
    statusKey: 'manifest',
  },
  {
    key: 'dataset_report',
    title: 'Dataset Report',
    description: 'Summarises dataset composition, metadata coverage, class balance and failure-mode distribution.',
    runLabel: 'Generate dataset report',
    statusKey: 'dataset_report',
  },
];

function ResultIcon({ result, running }) {
  if (running) return <Loader2 size={17} className="spin" />;
  if (!result) return <Clock size={17} />;
  if (result.ok) return <CheckCircle2 size={17} />;
  return <XCircle size={17} />;
}

function ScriptResult({ result }) {
  if (!result) return <p className="muted">Not run yet.</p>;
  return (
    <div className={result.ok ? 'script-result ok' : 'script-result bad'}>
      <div className="script-summary">
        <span>Return code: <strong>{result.returncode ?? 'n/a'}</strong></span>
        <span>Duration: <strong>{result.duration_seconds?.toFixed ? result.duration_seconds.toFixed(2) : '0.00'}s</strong></span>
        <span>Finished: <strong>{result.finished_at || 'unknown'}</strong></span>
      </div>
      <div className="script-command">{result.command || result.script}</div>
      {result.summary ? (
        <div className="script-metrics">
          {Object.entries(result.summary).map(([key, value]) => (
            <div key={key}><span>{key.replaceAll('_', ' ')}</span><strong>{String(value)}</strong></div>
          ))}
        </div>
      ) : null}
      {result.artifacts?.length ? (
        <div className="script-artifacts">
          <strong>Generated report:</strong> {result.artifacts.join(', ')}
        </div>
      ) : null}
      <details open>
        <summary>stdout</summary>
        <pre>{result.stdout || '(empty)'}</pre>
      </details>
      <details>
        <summary>stderr</summary>
        <pre>{result.stderr || '(empty)'}</pre>
      </details>
    </div>
  );
}

function AnnotatedDatasetGrid({ images }) {
  const [query, setQuery] = useState('');
  const [selectedImage, setSelectedImage] = useState(null);
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? images.filter((image) => image.filename.toLowerCase().includes(q)) : images;
  }, [images, query]);

  return (
    <section className="annotated-dataset-panel">
      <div className="selected-title">
        <div>
          <h2>Annotated Dataset</h2>
          <p>Images with accepted COCO annotations, ready for audit/export checks.</p>
        </div>
        <input
          className="compact-search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search annotated images"
        />
      </div>
      {filtered.length === 0 ? <p className="muted">No annotated images match this view.</p> : null}
      <div className="annotated-grid">
        {filtered.map((image) => {
          const meta = image.metadata || {};
          return (
            <figure key={image.filename}>
              <button
                className="annotated-thumb-button"
                type="button"
                onClick={() => setSelectedImage(image)}
                aria-label={`Open ${image.filename}`}
              >
              <img src={thumbnailUrl(image.filename)} alt="" loading="lazy" />
              </button>
              <figcaption>
                <strong>{image.filename}</strong>
                <span>{image.annotation_count || 0} annotation(s)</span>
                <div className="thumb-badges">
                  <span>{meta.surface || 'surface unknown'}</span>
                  <span>{meta.lighting || 'lighting unknown'}</span>
                  <span>{meta.image_category || meta.category || 'category unknown'}</span>
                </div>
              </figcaption>
            </figure>
          );
        })}
      </div>
      {selectedImage ? (
        <div className="image-lightbox" role="dialog" aria-modal="true" aria-label="Annotated image preview" onClick={() => setSelectedImage(null)}>
          <div className="image-lightbox-card" onClick={(event) => event.stopPropagation()}>
            <div className="panel-title-row">
              <div>
                <h2>{selectedImage.filename}</h2>
                <p className="muted">{selectedImage.annotation_count || 0} accepted COCO annotation(s)</p>
              </div>
              <button onClick={() => setSelectedImage(null)}>Close</button>
            </div>
            <img src={imageUrl(selectedImage.filename)} alt={selectedImage.filename} />
          </div>
        </div>
      ) : null}
    </section>
  );
}

export default function AuditExportPanel({ availability, results, runningKey, onRun, annotatedImages = [], state }) {
  const scripts = availability?.scripts || {};
  const coco = state?.coco || {};
  const annotation = state?.annotation || {};
  const auditExport = state?.audit_export || {};

  return (
    <section className="audit-export-panel">
      <div className="selected-title">
        <div>
          <h2>Audit / Export</h2>
          <p>Run existing validation and export scripts without changing pipeline logic.</p>
        </div>
      </div>

      <div className="export-warning">
        <AlertTriangle size={17} />
        <span>Split-based YOLO export is deferred. This panel creates an unsplit YOLO-ready annotation pool.</span>
      </div>

      <div className="collection-metrics">
        <div><span>COCO images</span><strong>{coco.coco_images || 0}</strong></div>
        <div><span>COCO annotations</span><strong>{coco.coco_annotations || 0}</strong></div>
        <div><span>YOLO labels / boxes</span><strong>{auditExport.yolo_label_file_count || 0} / {auditExport.yolo_bbox_count || 0}</strong></div>
      </div>
      <p className="helper-note">COCO images = image records registered in coco_master.json. COCO annotations = accepted vape object annotations; one image can have multiple annotations. YOLO labels / boxes = exported pool label files and bounding boxes. Train/val/test splitting will be handled later in the model-training workflow.</p>

      <div className="not-ready-card">
        <AlertTriangle size={17} />
        <div>
          <strong>{annotation.unannotated_positive_images || 0} curated positive image(s) are not ready yet.</strong>
          <p>Unannotated positives are curated positive images that do not yet have accepted COCO annotations, so they are not ready for export checks.</p>
        </div>
      </div>

      <AnnotatedDatasetGrid images={annotatedImages} />

      <div className="script-cards">
        {TASKS.map((task) => {
          const scriptInfo = scripts[task.statusKey] || {};
          const available = scriptInfo.available !== false;
          const running = runningKey === task.key;
          const result = results[task.key];
          return (
            <article className="script-card" key={task.key}>
              <div className="script-card-head">
                <FileText size={18} />
                <div>
                  <h2>{task.title}</h2>
                  <p className="muted">{task.description}</p>
                </div>
                <ResultIcon result={result} running={running} />
              </div>

              {task.warning ? <div className="inline-warning">{task.warning}</div> : null}
              {!available ? <div className="inline-warning">Unavailable: {scriptInfo.script || 'script missing'}</div> : null}

              <button className="primary" disabled={!available || runningKey !== null} onClick={() => onRun(task.key)}>
                {running ? <Loader2 size={16} className="spin" /> : <Play size={16} />}
                {running ? 'Running...' : task.runLabel}
              </button>

              <ScriptResult result={result} />
            </article>
          );
        })}
      </div>
    </section>
  );
}
