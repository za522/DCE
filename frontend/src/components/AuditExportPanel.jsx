import { AlertTriangle, CheckCircle2, ChevronDown, ChevronRight, Clock, Database, Eye, EyeOff, FileText, Loader2, Play, RotateCcw, Trash2, XCircle, ZoomIn, ZoomOut } from 'lucide-react';
import { Component, useEffect, useMemo, useRef, useState } from 'react';
import { api } from '../api/client.js';
import { imageUrl, thumbnailUrl } from '../api/client.js';
import MetadataStatusBadge from './MetadataStatusBadge.jsx';
import MetadataPanel from './MetadataPanel.jsx';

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

class LightboxErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidUpdate(previousProps) {
    if (previousProps.resetKey !== this.props.resetKey && this.state.error) {
      this.setState({ error: null });
    }
  }

  render() {
    if (this.state.error) {
      return (
        <div className="image-lightbox" role="dialog" aria-modal="true" aria-label="Annotated image preview error">
          <div className="image-lightbox-card">
            <div className="inline-warning">
              Could not render annotation preview: {this.state.error.message}
            </div>
            <button type="button" onClick={this.props.onClose}>Close</button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function polygonPoints(poly, scale) {
  const points = [];
  for (let i = 0; i < poly.length - 1; i += 2) {
    points.push(`${poly[i] * scale.x},${poly[i + 1] * scale.y}`);
  }
  return points.join(' ');
}

function nextWheelZoom(current, event) {
  const magnitude = Math.max(0.08, Math.min(0.55, Math.abs(event.deltaY) / 260));
  const direction = event.deltaY > 0 ? -1 : 1;
  return Math.max(0.1, Math.min(4, Number((current + (direction * magnitude)).toFixed(2))));
}

function zoomViewportAtPointer(viewport, previousZoom, nextZoom, event) {
  if (!viewport || !previousZoom || !nextZoom || previousZoom === nextZoom) return;
  const rect = viewport.getBoundingClientRect();
  const pointerX = Math.max(0, Math.min(viewport.clientWidth, event.clientX - rect.left));
  const pointerY = Math.max(0, Math.min(viewport.clientHeight, event.clientY - rect.top));
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY);
}

function zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY) {
  if (!viewport || !previousZoom || !nextZoom || previousZoom === nextZoom) return;
  const stage = viewport.querySelector('.audit-overlay-stage') || viewport.firstElementChild;
  const previousOffsetX = stage?.offsetLeft || 0;
  const previousOffsetY = stage?.offsetTop || 0;
  const imageX = (viewport.scrollLeft + pointerX - previousOffsetX) / previousZoom;
  const imageY = (viewport.scrollTop + pointerY - previousOffsetY) / previousZoom;
  requestAnimationFrame(() => {
    const nextOffsetX = stage?.offsetLeft || 0;
    const nextOffsetY = stage?.offsetTop || 0;
    viewport.scrollLeft = nextOffsetX + (imageX * nextZoom) - pointerX;
    viewport.scrollTop = nextOffsetY + (imageY * nextZoom) - pointerY;
  });
}

function zoomViewportAtCenter(viewport, previousZoom, nextZoom) {
  if (!viewport) return;
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, viewport.clientWidth / 2, viewport.clientHeight / 2);
}

function annotationClassName(annotation) {
  if (annotation?.category_name) return annotation.category_name;
  return Number(annotation?.category_id) === 2 ? 'lighter' : 'vape';
}

function annotationClassLabel(annotation) {
  const className = annotationClassName(annotation);
  return String(className || 'vape').replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function classColor(className, annotationClasses, annotation = null) {
  return annotation?.category_color
    || annotationClasses?.find((item) => item.name === className)?.color
    || '#19e17a';
}

function AnnotationOverlayPreview({ image, annotations, annotationClasses, showMasks, zoom, onWheelZoom, onFitZoom }) {
  const [size, setSize] = useState({ naturalWidth: 0, naturalHeight: 0 });
  const viewportRef = useRef(null);
  const stageStyle = size.naturalWidth
    ? { width: `${Math.round(size.naturalWidth * zoom)}px` }
    : undefined;

  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return undefined;

    function handleWheel(event) {
      if (!event.ctrlKey && !event.metaKey) return;
      event.preventDefault();
      event.stopPropagation();
      onWheelZoom?.(event, viewport);
    }

    viewport.addEventListener('wheel', handleWheel, { passive: false });
    return () => viewport.removeEventListener('wheel', handleWheel);
  }, [onWheelZoom]);

  return (
    <div
      ref={viewportRef}
      className="audit-overlay-viewport"
    >
      <div className="audit-overlay-stage" style={stageStyle}>
        <img
          src={imageUrl(image.filename)}
          alt={image.filename}
          onLoad={(event) => {
            const img = event.currentTarget;
            const viewport = viewportRef.current;
            setSize({
              naturalWidth: img.naturalWidth,
              naturalHeight: img.naturalHeight,
            });
            if (viewport) {
              const fitX = Math.max(0.1, (viewport.clientWidth - 24) / img.naturalWidth);
              const fitY = Math.max(0.1, (viewport.clientHeight - 24) / img.naturalHeight);
              onFitZoom?.(Math.max(0.1, Math.min(1, Number(Math.min(fitX, fitY).toFixed(2)))));
            }
          }}
        />
        <svg
          className="audit-preview-overlay"
          viewBox={`0 0 ${size.naturalWidth || 1} ${size.naturalHeight || 1}`}
          preserveAspectRatio="none"
        >
          {(annotations || []).map((ann, index) => {
            const className = annotationClassName(ann);
            return (
            <g key={ann.id || index} style={{ '--annotation-color': classColor(className, annotationClasses, ann) }}>
              {showMasks ? (ann.segmentation || []).map((poly, polyIndex) => (
                <polygon key={`${ann.id || index}-${polyIndex}`} points={polygonPoints(poly, { x: 1, y: 1 })} />
              )) : null}
              {ann.bbox?.length === 4 ? (
                <rect
                  x={ann.bbox[0]}
                  y={ann.bbox[1]}
                  width={ann.bbox[2]}
                  height={ann.bbox[3]}
                />
              ) : null}
              {ann.bbox?.length === 4 ? (
                <text x={ann.bbox[0] + 4} y={Math.max(12, ann.bbox[1] - 4)}>
                  {annotationClassLabel(ann)} {index + 1}
                </text>
              ) : null}
            </g>
          );})}
        </svg>
      </div>
    </div>
  );
}

function annotatedGroupLabel(image) {
  const metadata = image.metadata || {};
  if (metadata.upload_batch_id) return `Upload batch ${metadata.upload_batch_id.replace(/^upload_photo_/, '').replace(/^upload_video_/, '')}`;
  if (metadata.upload_source_type === 'uploaded_photo') return 'Uploaded photos';
  if (metadata.upload_source_type === 'uploaded_video_frame') return 'Uploaded video frames';
  if (metadata.source_type === 'web') return `Scraped: ${metadata.query || 'unknown query'}`;
  if (metadata.source_type === 'synthetic') return `Synthetic: ${metadata.synthetic_method || 'generated'}`;
  if (metadata.source_type) return metadata.source_type.replaceAll('_', ' ');
  return 'Untracked source';
}

function annotatedGroupKey(image) {
  const metadata = image.metadata || {};
  if (metadata.upload_batch_id || metadata.batch_id) return metadata.upload_batch_id || metadata.batch_id;
  if (metadata.source_type === 'web') return metadata.query || 'unknown query';
  return metadata.source_type || 'unknown';
}

function makeAnnotatedGroups(items) {
  const groups = new Map();
  items.forEach((image) => {
    const key = annotatedGroupKey(image);
    if (!groups.has(key)) groups.set(key, { key, label: annotatedGroupLabel(image), items: [] });
    groups.get(key).items.push(image);
  });
  return Array.from(groups.values());
}

function groupHasFillableMetadata(items) {
  return items.some((image) => ['not_requested', 'failed', 'unknown'].includes(image.metadata_status?.status || 'unknown'));
}

function formatPercent(value) {
  if (value === null || value === undefined) return 'n/a';
  return `${Math.round(Number(value) * 100)}%`;
}

function formatSeconds(value) {
  if (value === null || value === undefined) return 'n/a';
  const seconds = Number(value);
  if (!Number.isFinite(seconds)) return 'n/a';
  return `${seconds.toFixed(seconds < 10 ? 1 : 0)}s`;
}

function formatSessionSeconds(sessions, key) {
  if (!sessions?.session_count) return 'n/a';
  return formatSeconds(sessions[key]);
}

function fieldLabel(value) {
  return String(value || 'unknown').replaceAll('_', ' ');
}

function MetricBar({ label, value, max = 1, detail, tone = 'green' }) {
  const number = Number(value || 0);
  const denominator = Math.max(Number(max || 1), 1);
  const width = Math.max(0, Math.min(100, (number / denominator) * 100));
  return (
    <div className={`metric-bar ${tone}`}>
      <div className="metric-bar-head">
        <span>{label}</span>
        <strong>{detail ?? number}</strong>
      </div>
      <div className="metric-bar-track">
        <i style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}

function FieldMetricRows({ fields }) {
  const entries = Object.entries(fields || {});
  if (!entries.length) return <p className="muted">No metadata confidence or review rows yet.</p>;
  return (
    <div className="field-metric-grid">
      {entries.map(([field, data]) => (
        <div className="field-metric-card" key={field}>
          <h4>{fieldLabel(field)}</h4>
          <MetricBar
            label="avg confidence"
            value={data.avg_confidence || 0}
            detail={formatPercent(data.avg_confidence)}
          />
          <MetricBar
            label="correction rate"
            value={data.correction_rate || 0}
            detail={formatPercent(data.correction_rate)}
            tone={(data.correction_rate || 0) > 0 ? 'amber' : 'green'}
          />
          <small>{data.reviewed || 0} reviewed · {data.changed || 0} changed · {data.low_confidence || 0} low confidence</small>
        </div>
      ))}
    </div>
  );
}

function TopPairs({ title, pairs, empty }) {
  const entries = Object.entries(pairs || {}).filter(([, count]) => Number(count) > 0).slice(0, 6);
  return (
    <div className="metric-pair-list">
      <h4>{title}</h4>
      {entries.length ? entries.map(([label, count]) => (
        <div key={label}>
          <span>{fieldLabel(label)}</span>
          <strong>{count}</strong>
        </div>
      )) : <p className="muted">{empty}</p>}
    </div>
  );
}

function FieldValueDistributions({ fields }) {
  const entries = Object.entries(fields || {})
    .map(([field, data]) => [field, data?.value_distribution || {}])
    .filter(([, distribution]) => Object.keys(distribution).length > 0);
  if (!entries.length) return <p className="muted">No metadata value distributions yet.</p>;
  return (
    <div className="field-distribution-grid">
      {entries.map(([field, distribution]) => {
        const max = Math.max(1, ...Object.values(distribution).map((value) => Number(value || 0)));
        return (
          <div className="field-distribution-card" key={field}>
            <h4>{fieldLabel(field)}</h4>
            {Object.entries(distribution).slice(0, 6).map(([value, count]) => (
              <MetricBar
                key={`${field}-${value}`}
                label={fieldLabel(value)}
                value={Number(count || 0)}
                max={max}
                detail={count}
              />
            ))}
          </div>
        );
      })}
    </div>
  );
}

function BatchLlmSummaryPanel({ summary, llmSummary, generating, onGenerate, onRegenerate }) {
  const content = llmSummary?.summary || null;
  return (
    <section className="batch-llm-summary">
      <div className="batch-llm-heading">
        <div>
          <h4>LLM Batch Summary</h4>
          {llmSummary?.generated_at ? <span>{llmSummary.model || 'model'} · {llmSummary.generated_at}</span> : null}
        </div>
        <div className="metadata-actions">
          <button className="compact-button secondary" disabled={generating || !summary || Boolean(content)} onClick={onGenerate}>
            {generating ? <Loader2 size={14} className="spin" /> : <FileText size={14} />}
            {content ? 'Stored' : 'Generate'}
          </button>
          <button className="compact-button secondary" disabled={generating || !summary} onClick={onRegenerate}>
            {generating ? <Loader2 size={14} className="spin" /> : <FileText size={14} />}
            Regenerate
          </button>
        </div>
      </div>
      {content ? (
        <div className="batch-llm-content">
          {content.overview ? <p>{content.overview}</p> : null}
          {[
            ['Dataset composition', content.dataset_composition],
            ['Metadata quality', content.metadata_quality],
            ['Annotation quality', content.annotation_quality],
            ['Export readiness', content.export_readiness],
            ['Risks / follow-ups', content.risks_or_followups],
          ].map(([title, items]) => (
            items?.length ? (
              <div key={title}>
                <strong>{title}</strong>
                <ul>
                  {items.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            ) : null
          ))}
          {content.dissertation_note ? (
            <div>
              <strong>Dissertation note</strong>
              <p>{content.dissertation_note}</p>
            </div>
          ) : null}
        </div>
      ) : (
        <p className="muted">Generate once this batch is reviewed/annotated enough to summarise.</p>
      )}
    </section>
  );
}

export function BatchMetricsDetail({ summary }) {
  const metadataMetrics = summary?.metadata?.metrics || {};
  const fields = metadataMetrics.fields || {};
  const annotationSessions = summary?.annotation?.sessions || {};
  const sam2 = summary?.sam2 || {};
  const correctionBreakdown = sam2.correction_breakdown || {};
  const correctionMax = Math.max(1, ...Object.values(correctionBreakdown).map((value) => Number(value || 0)));
  const changedFieldPairs = Object.fromEntries((metadataMetrics.changed_fields_ranked || []).slice(0, 8));
  const confidenceValues = Object.entries(fields).reduce((acc, [field, data]) => {
    acc[field] = data.avg_confidence || 0;
    return acc;
  }, {});
  const confidenceMax = 1;
  const reviewCoverage = metadataMetrics.suggested_field_count
    ? (metadataMetrics.review_rows || 0) / metadataMetrics.suggested_field_count
    : null;

  return (
    <details className="batch-metrics-detail">
      <summary>Detailed metrics</summary>
      <div className="batch-metrics-grid">
        <section>
          <h3>Metadata Quality</h3>
          <div className="metric-kpis">
            <div title="Mean VLM confidence across suggested metadata fields in this batch."><span>Avg confidence</span><strong>{formatPercent(metadataMetrics.avg_confidence)}</strong></div>
            <div title="Human-reviewed fields that matched the AI suggestion."><span>Agreement</span><strong>{formatPercent(metadataMetrics.agreement_rate)}</strong></div>
            <div title="Latest human-reviewed metadata fields that differed from the AI suggestion."><span>Corrections</span><strong>{metadataMetrics.changed_rows || 0}/{metadataMetrics.review_rows || 0}</strong></div>
            <div title="Share of suggested fields that have been explicitly saved/reviewed by a human."><span>Review coverage</span><strong>{formatPercent(reviewCoverage)}</strong></div>
          </div>
          <p className="metric-note">Correction graphs populate after metadata is saved or accepted with AI.</p>
          <FieldMetricRows fields={fields} />
        </section>

        <section>
          <h3>Metadata Distributions</h3>
          <div className="metric-two-col">
            <TopPairs title="Changed fields" pairs={changedFieldPairs} empty="No reviewed metadata corrections logged." />
            <div className="metric-pair-list">
              <h4>Confidence by field</h4>
              {Object.entries(confidenceValues).length ? Object.entries(confidenceValues).map(([field, value]) => (
                <MetricBar key={field} label={fieldLabel(field)} value={value} max={confidenceMax} detail={formatPercent(value)} />
              )) : <p className="muted">No confidence scores yet.</p>}
            </div>
          </div>
          <div className="metric-pair-list">
            <h4>Field value distribution</h4>
            <FieldValueDistributions fields={fields} />
          </div>
        </section>

        <section>
          <h3>SAM2 Interaction</h3>
          <div className="metric-kpis">
            <div title="First-Click Accuracy: accepted SAM2 annotations that needed no correction after the first click."><span>FCA</span><strong>{formatPercent(sam2.first_click_accuracy)}</strong></div>
            <div title="Interaction efficiency: accepted annotations divided by accepted annotations plus correction events."><span>Efficiency</span><strong>{formatPercent(sam2.interaction_efficiency)}</strong></div>
            <div title="Mean time from first SAM2 click to accepted annotation."><span>Mean time</span><strong>{formatSeconds(sam2.mean_time_to_accept_seconds)}</strong></div>
          </div>
          <div className="metric-kpis">
            <div title="Total elapsed time from started annotation sessions for this batch."><span>Batch session time</span><strong>{formatSessionSeconds(annotationSessions, 'total_time_seconds')}</strong></div>
            <div title="Total batch session time divided by accepted annotations in logged sessions."><span>Per annotation</span><strong>{formatSessionSeconds(annotationSessions, 'mean_seconds_per_annotation')}</strong></div>
            <div title="Completed annotation sessions logged for this batch."><span>Sessions</span><strong>{annotationSessions.session_count || 0}</strong></div>
          </div>
          <div className="metric-pair-list">
            <h4>Correction breakdown</h4>
            {Object.entries(correctionBreakdown).map(([key, value]) => (
              <MetricBar key={key} label={fieldLabel(key)} value={value} max={correctionMax} detail={value} tone={Number(value || 0) > 0 ? 'amber' : 'green'} />
            ))}
          </div>
        </section>

        <section>
          <h3>Metadata Corrections</h3>
          {metadataMetrics.correction_examples?.length ? (
            <div className="correction-example-list">
              {metadataMetrics.correction_examples.map((item, index) => (
                <div key={`${item.filename}-${item.field}-${index}`}>
                  <strong>{fieldLabel(item.field)}</strong>
                  <span>{fieldLabel(item.ai_suggested_value)} → {fieldLabel(item.human_final_value)}</span>
                  <small>{formatPercent(item.ai_confidence)} · {item.filename}</small>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted">No AI-vs-human metadata corrections logged for this batch yet.</p>
          )}
        </section>
      </div>
    </details>
  );
}

function BatchSummaryStrip({ summary }) {
  if (!summary) {
    return (
      <div className="batch-summary-strip muted-strip">
        <span>Batch summary will appear after this source has metadata records.</span>
      </div>
    );
  }
  const counts = summary.counts || {};
  const metadata = summary.metadata || {};
  const annotation = summary.annotation || {};
  const annotationSessions = annotation.sessions || {};
  const sam2 = summary.sam2 || {};
  const exportInfo = summary.export || {};
  return (
    <div className="batch-summary-strip" aria-label={`Validation summary for ${summary.label}`}>
      <div>
        <span>Intake</span>
        <strong>{counts.total || 0}</strong>
        <small>{counts.positive || 0} positive · {counts.hard_negative || 0} hard neg · {counts.rejected || 0} rejected</small>
      </div>
      <div>
        <span>Metadata</span>
        <strong>{metadata.done || 0}/{counts.total || 0}</strong>
        <small>{metadata.human_edited || 0} human edited · {metadata.missing_or_failed || 0} missing/failed</small>
      </div>
      <div>
        <span>Annotation</span>
        <strong>{annotation.annotated_positive_images || 0}/{annotation.positive_images || 0}</strong>
        <small>{annotation.coco_annotations || 0} COCO · session {formatSessionSeconds(annotationSessions, 'total_time_seconds')}</small>
      </div>
      <div>
        <span>SAM2</span>
        <strong>FCA {formatPercent(sam2.first_click_accuracy)}</strong>
        <small>
          E {formatPercent(sam2.interaction_efficiency)}
          {' · '}
          {sam2.correction_events || 0} corrections
          {' · '}
          {formatSeconds(sam2.mean_time_to_accept_seconds)}
        </small>
      </div>
      <div>
        <span>YOLO ready</span>
        <strong>{exportInfo.yolo_ready_files || 0}/{exportInfo.training_candidate_files || 0}</strong>
        <small>{exportInfo.hard_negative_yolo_files || 0} empty hard-neg labels</small>
      </div>
    </div>
  );
}

function BatchValidationSummaryPanel({ batchSummary, llmSummaries, generatingBatchKey, onGenerateLlmSummary }) {
  const summaries = batchSummary?.summaries || [];
  const readyCount = summaries.filter((summary) => {
    const annotation = summary.annotation || {};
    const exportInfo = summary.export || {};
    return (annotation.unannotated_positive_images || 0) === 0
      && (exportInfo.training_candidate_files || 0) > 0;
  }).length;
  const missingExportCount = summaries.filter((summary) => {
    const exportInfo = summary.export || {};
    return (exportInfo.training_candidate_files || 0) > 0
      && (exportInfo.yolo_ready_files || 0) < (exportInfo.training_candidate_files || 0);
  }).length;

  return (
    <section className="batch-validation-panel" aria-label="Batch validation summary">
      <div className="selected-title">
        <div>
          <h2>Batch Validation Summary</h2>
          <p>Batch-level accounting is independent of the annotated thumbnail view below.</p>
        </div>
        <div className="batch-validation-totals">
          <div><span>Batches</span><strong>{summaries.length}</strong></div>
          <div><span>Ready</span><strong>{readyCount}</strong></div>
          <div><span>Needs export</span><strong>{missingExportCount}</strong></div>
        </div>
      </div>

      {!batchSummary ? (
        <div className="inline-warning">Batch validation request has not completed yet.</div>
      ) : batchSummary.ok === false ? (
        <div className="inline-warning">Batch validation request failed. Check backend logs before changing filters.</div>
      ) : summaries.length === 0 ? (
        <p className="muted">No batches have metadata records yet.</p>
      ) : (
        <div className="batch-validation-list">
          {summaries.map((summary) => (
            <article className="batch-validation-row" key={`${summary.source_type}-${summary.key}`}>
              <div className="batch-validation-row-head">
                <div>
                  <h3>{summary.label}</h3>
                  <span>{summary.source_type?.replaceAll('_', ' ') || 'source'} · {summary.latest_timestamp || 'no timestamp'}</span>
                </div>
              </div>
              <BatchSummaryStrip summary={summary} />
              <BatchMetricsDetail summary={summary} />
              <BatchLlmSummaryPanel
                summary={summary}
                llmSummary={llmSummaries?.[summary.key]}
                generating={generatingBatchKey === summary.key}
                onGenerate={() => onGenerateLlmSummary?.(summary.key, false)}
                onRegenerate={() => onGenerateLlmSummary?.(summary.key, true)}
              />
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function ResultIcon({ result, running }) {
  if (running) return <Loader2 size={17} className="spin" />;
  if (!result) return <Clock size={17} />;
  if (result.ok) return <CheckCircle2 size={17} />;
  return <XCircle size={17} />;
}

function ScriptResult({ result }) {
  if (!result) return <p className="muted">Waiting for the next guided export run.</p>;
  return (
    <div className={result.ok ? 'script-result ok' : 'script-result bad'}>
      <div className="script-summary">
        <span>Return code: <strong>{result.returncode ?? 'n/a'}</strong></span>
        <span>Duration: <strong>{result.duration_seconds?.toFixed ? result.duration_seconds.toFixed(2) : '0.00'}s</strong></span>
      </div>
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
      <details>
        <summary>Run log</summary>
        <pre>{result.stdout || '(empty)'}</pre>
      </details>
      <details>
        <summary>Error log</summary>
        <pre>{result.stderr || '(empty)'}</pre>
      </details>
    </div>
  );
}

function AnnotatedDatasetGrid({ images, batchSummary, annotationClasses, onFillMetadata, onReannotate, onDeleteImage, onMetadataSaved }) {
  const [query, setQuery] = useState('');
  const [sortMode, setSortMode] = useState('recent');
  const [collapsedGroups, setCollapsedGroups] = useState(new Set());
  const [selectedImage, setSelectedImage] = useState(null);
  const [selectedAnnotations, setSelectedAnnotations] = useState([]);
  const [selectedMetadata, setSelectedMetadata] = useState(null);
  const [selectedMetadataOptions, setSelectedMetadataOptions] = useState({});
  const [selectedSuggestion, setSelectedSuggestion] = useState(null);
  const [overlayZoom, setOverlayZoom] = useState(1);
  const [showMasks, setShowMasks] = useState(true);
  const [loadingAnnotations, setLoadingAnnotations] = useState(false);
  const [metadataBusy, setMetadataBusy] = useState(false);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [annotationError, setAnnotationError] = useState('');
  const lightboxCardRef = useRef(null);
  const summariesByKey = useMemo(() => {
    const map = new Map();
    (batchSummary?.summaries || []).forEach((summary) => {
      map.set(summary.key, summary);
    });
    return map;
  }, [batchSummary]);
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filteredItems = q ? images.filter((image) => image.filename.toLowerCase().includes(q)) : images;
    return [...filteredItems].sort((a, b) => {
      if (sortMode === 'name') return a.filename.localeCompare(b.filename);
      const aTime = Date.parse(a.metadata?.timestamp || '') || 0;
      const bTime = Date.parse(b.metadata?.timestamp || '') || 0;
      if (aTime !== bTime) return bTime - aTime;
      return b.filename.localeCompare(a.filename);
    });
  }, [images, query, sortMode]);

  function toggleGroup(label) {
    setCollapsedGroups((current) => {
      const next = new Set(current);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  }

  useEffect(() => {
    if (!selectedImage) return undefined;
    let cancelled = false;
    setLoadingAnnotations(true);
    setAnnotationError('');
    Promise.all([
      api.annotations(selectedImage.filename),
      api.metadata(selectedImage.filename).catch(() => ({ metadata: selectedImage.metadata || null, options: {} })),
      api.metadataSuggestion(selectedImage.filename).catch(() => null),
    ])
      .then(([annData, metaData, suggestionData]) => {
        if (cancelled) return;
        setSelectedAnnotations(annData.annotations || []);
        setSelectedMetadata(metaData.metadata || selectedImage.metadata || null);
        setSelectedMetadataOptions(metaData.options || {});
        setSelectedSuggestion(suggestionData);
      })
      .catch((err) => {
        if (!cancelled) setAnnotationError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoadingAnnotations(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedImage]);

  useEffect(() => {
    setOverlayZoom(1);
    setShowMasks(true);
  }, [selectedImage?.filename]);

  useEffect(() => {
    if (!selectedImage) return;
    requestAnimationFrame(() => {
      lightboxCardRef.current?.focus();
    });
  }, [selectedImage?.filename]);

  useEffect(() => {
    if (!selectedImage || !filtered.length) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select'].includes(tag);
    }

    function selectOffset(offset) {
      const currentIndex = filtered.findIndex((image) => image.filename === selectedImage.filename);
      if (currentIndex < 0) return;
      const nextIndex = Math.max(0, Math.min(filtered.length - 1, currentIndex + offset));
      if (nextIndex !== currentIndex) setSelectedImage(filtered[nextIndex]);
    }

    function handleKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) return;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
        event.preventDefault();
        selectOffset(1);
      } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
        event.preventDefault();
        selectOffset(-1);
      } else if (event.key === 'Escape') {
        event.preventDefault();
        setSelectedImage(null);
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [selectedImage, filtered]);

  async function saveOverlayMetadata(updates) {
    if (!selectedImage) return;
    setMetadataBusy(true);
    setAnnotationError('');
    try {
      const data = await api.updateMetadata(selectedImage.filename, updates);
      setSelectedMetadata(data.metadata);
      const suggestionData = await api.metadataSuggestion(selectedImage.filename).catch(() => null);
      setSelectedSuggestion(suggestionData);
      await onMetadataSaved?.();
    } catch (err) {
      setAnnotationError(err.message);
    } finally {
      setMetadataBusy(false);
    }
  }

  async function deleteSelectedImage() {
    if (!selectedImage || !onDeleteImage) return;
    const ok = window.confirm(`Archive ${selectedImage.filename} out of the active dataset?`);
    if (!ok) return;
    setDeleteBusy(true);
    setAnnotationError('');
    try {
      await onDeleteImage(selectedImage);
      setSelectedImage(null);
    } catch (err) {
      setAnnotationError(err.message);
    } finally {
      setDeleteBusy(false);
    }
  }

  function setOverlayZoomFromControl(getNextZoom) {
    setOverlayZoom((value) => {
      const nextZoom = getNextZoom(value);
      const viewport = lightboxCardRef.current?.querySelector('.audit-overlay-viewport');
      zoomViewportAtCenter(viewport, value, nextZoom);
      return nextZoom;
    });
  }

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
        <select className="compact-search" value={sortMode} onChange={(event) => setSortMode(event.target.value)}>
          <option value="recent">Recent first</option>
          <option value="name">Name</option>
        </select>
      </div>
      {filtered.length === 0 ? <p className="muted">No annotated images match this view.</p> : null}
      <div className="annotated-group-list">
        {makeAnnotatedGroups(filtered).map((group) => {
          const collapsed = collapsedGroups.has(group.key);
          const summary = summariesByKey.get(group.key);
          return (
            <section className="annotated-group" key={group.key}>
              <div className="annotated-group-heading">
                <button className="annotated-group-toggle" type="button" onClick={() => toggleGroup(group.key)}>
                  {collapsed ? <ChevronRight size={15} /> : <ChevronDown size={15} />}
                  <span>{group.label}</span>
                  <strong>{group.items.length}</strong>
                </button>
                {onFillMetadata ? (
                  <button
                    type="button"
                    className="image-group-action"
                    disabled={!groupHasFillableMetadata(group.items)}
                    title={groupHasFillableMetadata(group.items) ? 'Queue missing or failed metadata for this batch.' : 'Metadata is already suggested, reviewed, queued, or running for this batch.'}
                    onClick={() => onFillMetadata(group.items)}
                  >
                    Fill M
                  </button>
                ) : null}
              </div>
              <BatchSummaryStrip summary={summary} />
              {!collapsed ? (
                <div className="annotated-grid">
                  {group.items.map((image) => {
                    const meta = image.metadata || {};
                    return (
                      <figure key={image.filename}>
                        <button
                          className="annotated-thumb-button"
                          type="button"
                          onClick={() => setSelectedImage(image)}
                          aria-label={`Open ${image.filename}`}
                        >
                          <div className="thumb-with-badge">
                            <img src={thumbnailUrl(image.filename)} alt="" loading="lazy" />
                            <MetadataStatusBadge status={image.metadata_status} compact />
                          </div>
                        </button>
                        <figcaption>
                          <strong>{image.filename}</strong>
                          <span>Backend COCO annotations: {image.annotation_count || 0}</span>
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
              ) : null}
            </section>
          );
        })}
      </div>
      {selectedImage ? (
        <LightboxErrorBoundary resetKey={selectedImage.filename} onClose={() => setSelectedImage(null)}>
          <div
            className="image-lightbox"
            role="dialog"
            aria-modal="true"
            aria-label="Annotated image preview"
            onClick={() => setSelectedImage(null)}
            onWheel={(event) => event.stopPropagation()}
          >
          <div
            ref={lightboxCardRef}
            className="image-lightbox-card"
            tabIndex={-1}
            onClick={(event) => event.stopPropagation()}
            onWheel={(event) => event.stopPropagation()}
          >
            <div className="panel-title-row">
              <div>
                <h2>{selectedImage.filename}</h2>
                <p className="muted">{loadingAnnotations ? 'Loading COCO masks...' : `Backend COCO annotations: ${selectedAnnotations.length}`}</p>
              </div>
              <div className="overlay-actions">
                <button onClick={() => onReannotate?.(selectedImage, 'now')}>Re-annotate now</button>
                <button className="secondary" onClick={() => onReannotate?.(selectedImage, 'later')}>Re-annotate later</button>
                {onDeleteImage ? (
                  <button className="danger-ghost" disabled={deleteBusy} onClick={deleteSelectedImage}>
                    {deleteBusy ? <Loader2 size={15} className="spin" /> : <Trash2 size={15} />}
                    Delete
                  </button>
                ) : null}
                <button onClick={() => setSelectedImage(null)}>Close</button>
              </div>
            </div>
            <div className="overlay-view-controls" aria-label="Annotation preview controls">
              <button type="button" onClick={() => setOverlayZoomFromControl((value) => Math.max(0.1, value - 0.25))} title="Zoom out">
                <ZoomOut size={15} />
              </button>
              <input
                type="range"
                min="0.1"
                max="4"
                step="0.25"
                value={overlayZoom}
                onChange={(event) => setOverlayZoomFromControl(() => Number(event.target.value))}
                aria-label="Image zoom"
              />
              <button type="button" onClick={() => setOverlayZoomFromControl((value) => Math.min(4, value + 0.25))} title="Zoom in">
                <ZoomIn size={15} />
              </button>
              <button type="button" onClick={() => setOverlayZoomFromControl(() => 1)} title="Reset zoom">
                <RotateCcw size={15} />
              </button>
              <span className="overlay-zoom-readout">{Math.round(overlayZoom * 100)}%</span>
              <label className="overlay-mask-toggle">
                <input type="checkbox" checked={showMasks} onChange={(event) => setShowMasks(event.target.checked)} />
                {showMasks ? <Eye size={15} /> : <EyeOff size={15} />}
                <span>Mask</span>
              </label>
            </div>
            {annotationError ? <div className="inline-warning">{annotationError}</div> : null}
            <AnnotationOverlayPreview
              image={selectedImage}
              annotations={selectedAnnotations}
              annotationClasses={annotationClasses}
              showMasks={showMasks}
              zoom={overlayZoom}
              onWheelZoom={(event, viewport) => setOverlayZoom((value) => {
                const nextZoom = nextWheelZoom(value, event);
                zoomViewportAtPointer(viewport, value, nextZoom, event);
                return nextZoom;
              })}
              onFitZoom={setOverlayZoom}
            />
            <div className="focus-bottom-drawer audit-metadata-drawer" aria-label="Failure-mode metadata drawer">
              <div className="focus-bottom-hint">Failure-mode metadata</div>
              <div className="focus-bottom-content" onWheel={(event) => event.stopPropagation()}>
                <MetadataPanel
                  metadata={selectedMetadata}
                  options={selectedMetadataOptions}
                  suggestionStatus={selectedSuggestion}
                  busy={metadataBusy}
                  onSave={saveOverlayMetadata}
                  onRefreshSuggestion={() => selectedImage ? api.metadataSuggestion(selectedImage.filename).then(setSelectedSuggestion) : Promise.resolve()}
                  onRegenerateSuggestion={() => selectedImage ? api.queueMetadataSuggestion(selectedImage.filename, true).then(setSelectedSuggestion) : Promise.resolve()}
                  compact
                />
              </div>
            </div>
          </div>
          </div>
        </LightboxErrorBoundary>
      ) : null}
    </section>
  );
}

export default function AuditExportPanel({
  availability,
  results,
  runningKey,
  onRun,
  onRunAll,
  exportPipeline,
  annotatedImages = [],
  annotationClasses = [],
  batchSummary,
  state,
  onFillMetadata,
  onReannotate,
  onDeleteImage,
  onMetadataSaved,
}) {
  const [llmSummaries, setLlmSummaries] = useState({});
  const [generatingBatchKey, setGeneratingBatchKey] = useState('');
  const [llmError, setLlmError] = useState('');
  const scripts = availability?.scripts || {};
  const coco = state?.coco || {};
  const annotation = state?.annotation || {};
  const auditExport = state?.audit_export || {};

  useEffect(() => {
    api.batchLlmSummaries()
      .then((data) => setLlmSummaries(data.summaries || {}))
      .catch(() => {});
  }, [batchSummary?.summary_count]);

  async function generateLlmSummary(batchKey, force = false) {
    if (!batchKey) return;
    setGeneratingBatchKey(batchKey);
    setLlmError('');
    try {
      const data = await api.generateBatchLlmSummary(batchKey, force);
      if (data.summary) {
        setLlmSummaries((current) => ({ ...current, [batchKey]: data.summary }));
      }
    } catch (err) {
      setLlmError(err.message);
    } finally {
      setGeneratingBatchKey('');
    }
  }

  return (
    <section className="audit-export-panel">
      <div className="selected-title audit-export-title">
        <div>
          <h2>Audit / Export</h2>
          <p>Validate COCO annotations, export real YOLO labels, then build the optional real + synthetic pool.</p>
        </div>
        <button className="primary" disabled={Boolean(runningKey)} onClick={onRunAll}>
          {runningKey ? <Loader2 size={16} className="spin" /> : <Play size={16} />}
          {runningKey ? 'Running export...' : 'Run audit and export'}
        </button>
      </div>

      <div className="export-warning">
        <AlertTriangle size={17} />
        <span>Real COCO stays as the source of truth. YOLO files and reports are regenerated from it.</span>
      </div>

      <div className="collection-metrics">
        <div><span>COCO images</span><strong>{coco.coco_images || 0}</strong></div>
        <div><span>COCO annotations</span><strong>{coco.coco_annotations || 0}</strong></div>
        <div><span>YOLO labels / boxes</span><strong>{auditExport.yolo_label_file_count || 0} / {auditExport.yolo_bbox_count || 0}</strong></div>
      </div>
      <p className="helper-note">Use this once you are happy with the annotated images below. The export rebuilds the real YOLO pool, then builds the optional real + synthetic pool from promoted synthetic samples.</p>

      <div className="export-progress-panel">
        <div className="export-progress-track">
          <div
            className="export-progress-fill"
            style={{
              width: `${Math.round(((exportPipeline?.completed?.length || 0) / TASKS.length) * 100)}%`,
            }}
          />
        </div>
        <div className="export-step-list">
          {TASKS.map((task) => {
            const running = runningKey === task.key;
            const done = exportPipeline?.completed?.includes(task.key);
            const failed = exportPipeline?.failed?.includes(task.key) || (results[task.key] && !results[task.key].ok);
            return (
              <div key={task.key} className={running ? 'running' : done ? 'done' : failed ? 'failed' : ''}>
                <ResultIcon result={results[task.key]} running={running} />
                <span>{task.title}</span>
              </div>
            );
          })}
        </div>
      </div>

      {(annotation.unannotated_positive_images || 0) > 0 ? (
        <div className="not-ready-card">
          <AlertTriangle size={17} />
          <div>
            <strong>{annotation.unannotated_positive_images} curated positive image(s) are not ready yet.</strong>
            <p>Unannotated positives are curated positive images that do not yet have accepted COCO annotations, so they are not ready for export checks.</p>
          </div>
        </div>
      ) : null}

      {llmError ? <div className="inline-warning">{llmError}</div> : null}
      <BatchValidationSummaryPanel
        batchSummary={batchSummary}
        llmSummaries={llmSummaries}
        generatingBatchKey={generatingBatchKey}
        onGenerateLlmSummary={generateLlmSummary}
      />

      <AnnotatedDatasetGrid
        images={annotatedImages}
        batchSummary={batchSummary}
        annotationClasses={annotationClasses}
        onFillMetadata={onFillMetadata}
        onReannotate={onReannotate}
        onDeleteImage={onDeleteImage}
        onMetadataSaved={onMetadataSaved}
      />

      <details className="advanced-export-details">
        <summary><Database size={17} /> Export run details</summary>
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

              <ScriptResult result={result} />
            </article>
          );
        })}
        </div>
      </details>
    </section>
  );
}
