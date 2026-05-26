import { ArrowRight, CheckCircle2, Database, FileSearch, Images, Search } from 'lucide-react';

const STAGES = [
  {
    title: 'Collect',
    icon: Search,
    className: 'stage-1',
    steps: [[1, 'Query prompts'], [2, 'Scrape to staging'], [3, 'Ingest + validate'], [4, 'Deduplicate']],
  },
  {
    title: 'Review',
    icon: Images,
    className: 'stage-2',
    steps: [[5, 'Review queue'], [6, 'Approve positive / negative / hard_negative or reject'], [7, 'Add/check failure-mode metadata']],
  },
  {
    title: 'Annotate',
    icon: FileSearch,
    className: 'stage-3',
    steps: [[8, 'SAM 2 proposal'], [9, 'Accept COCO annotation']],
  },
  {
    title: 'Audit / Export',
    icon: Database,
    className: 'stage-4',
    steps: [[10, 'Audit COCO'], [11, 'Duplicate audit'], [12, 'Export YOLO labels/dataset.yaml']],
  },
  {
    title: 'YOLO-ready Dataset',
    icon: CheckCircle2,
    className: 'stage-5',
    steps: [[13, 'Train / Evaluate YOLO model']],
  },
];

const COMPOSITION_LABELS = [
  ['positive', 'Positive'],
  ['hard_negative', 'Hard negative'],
  ['negative', 'Clean negative'],
];

function Metric({ label, value }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value ?? 0}</strong>
    </div>
  );
}

function pct(value) {
  return `${Math.round((value || 0) * 100)}%`;
}

function statusText(result) {
  if (!result) return 'Not run this session';
  return result.ok ? `Passed (${result.returncode})` : `Failed (${result.returncode ?? 'n/a'})`;
}

function StageCounts({ title, children }) {
  return (
    <section className="stage-count-card">
      <h2>{title}</h2>
      <div className="pipeline-metrics">{children}</div>
    </section>
  );
}

function StackedRatioBar({ title, values }) {
  return (
    <div className="stacked-ratio">
      <h3>{title}</h3>
      <div className="stacked-ratio-track">
        {COMPOSITION_LABELS.map(([key, label]) => {
          const value = pct(values[key]);
          return (
            <span
              key={key}
              className={`ratio-${key}`}
              style={{ width: value }}
              title={`${label}: ${value}`}
            >
              {label} {value}
            </span>
          );
        })}
      </div>
      <div className="ratio-legend">
        {COMPOSITION_LABELS.map(([key, label]) => (
          <span key={key}><i className={`ratio-${key}`} /> {label}</span>
        ))}
      </div>
    </div>
  );
}

function DatasetComposition({ composition }) {
  const counts = {
    positive: composition?.positive_count || 0,
    hard_negative: composition?.hard_negative_count || 0,
    negative: composition?.negative_count || 0,
  };
  const ratios = {
    positive: composition?.positive_ratio || 0,
    hard_negative: composition?.hard_negative_ratio || 0,
    negative: composition?.negative_ratio || 0,
  };
  const recommended = composition?.recommended_ratios || { positive: 0.65, hard_negative: 0.25, negative: 0.10 };
  return (
    <section className="composition-panel">
      <div className="selected-title">
        <div>
          <h2>Dataset Composition</h2>
          <p>Curated positives + curated hard negatives + curated clean negatives. Review and rejected images are excluded.</p>
        </div>
      </div>
      <div className="stacked-ratio-grid">
        <StackedRatioBar title="Current dataset composition" values={ratios} />
        <StackedRatioBar title="Recommended target" values={recommended} />
      </div>
      <div className="category-stats-grid">
        {COMPOSITION_LABELS.map(([key, label]) => (
          <div key={key}>
            <h2>{label}</h2>
            <Metric label="curated dataset count" value={counts[key]} />
            <Metric label="current ratio" value={pct(ratios[key])} />
            <Metric label="recommended ratio" value={pct(recommended[key])} />
            <Metric label="needed to target" value={composition?.needed_to_target?.[key] || 0} />
          </div>
        ))}
      </div>
    </section>
  );
}

function DiagnosticsPanel({ diagnostics }) {
  if (!diagnostics) return null;
  const sections = [
    ['missing_file_records', 'Metadata Records With Missing Files'],
    ['orphan_files_without_metadata', 'Image Files Without Metadata'],
    ['exact_duplicate_metadata_paths', 'Exact Duplicate Metadata Paths'],
    ['cross_stage_filename_collisions', 'Documented Cross-Stage Filename Collisions'],
    ['stage_mismatches', 'Stage Mismatches'],
  ];
  return (
    <section className="consistency-panel">
      <div className="selected-title">
        <div>
          <h2>Metadata / Folder Diagnostics</h2>
          <p>Diagnostics only: no files or metadata have been changed.</p>
        </div>
      </div>
      <div className="diagnostic-explainer">
        <p><strong>Orphan file</strong> = an image exists on disk but has no metadata record.</p>
        <p><strong>Exact duplicate metadata path</strong> = more than one metadata record references the same file path.</p>
        <p><strong>Cross-stage filename collision</strong> = the same basename exists in more than one stage folder; these are documented, not automatically removed.</p>
        <p><strong>Stage mismatch</strong> = metadata curation_stage disagrees with the folder location.</p>
      </div>
      <div className="pipeline-metrics">
        {Object.entries(diagnostics.summary || {}).map(([key, value]) => (
          <Metric key={key} label={key.replaceAll('_', ' ')} value={value} />
        ))}
      </div>
      {sections.map(([key, title]) => {
        const rows = diagnostics[key] || [];
        return (
          <details key={key}>
            <summary>{title} ({rows.length}{diagnostics.truncated?.[key] ? '+' : ''})</summary>
            {rows.length === 0 ? <p className="muted">None found.</p> : null}
            {rows.length ? <pre>{JSON.stringify(rows.slice(0, 50), null, 2)}</pre> : null}
          </details>
        );
      })}
    </section>
  );
}

export default function PipelineOverview({ state, scriptResults, diagnostics }) {
  const collect = state?.collect || {};
  const review = state?.review || {};
  const composition = state?.composition || {};
  const annotation = state?.annotation || {};
  const coco = state?.coco || {};
  const auditExport = state?.audit_export || {};
  const warnings = state?.consistency_warnings || [];

  return (
    <section className="pipeline-overview">
      <div className="selected-title">
        <div>
          <h2>Pipeline Overview</h2>
          <p>UAVape is an end-to-end dataset construction engine, from collection to YOLO-ready export.</p>
        </div>
      </div>

      <div className="pipeline-flow grouped-flow" aria-label="UAVape dataset pipeline">
        {STAGES.map((stage, stageIndex) => {
          const Icon = stage.icon;
          return (
            <div className="pipeline-flow-item" key={stage.title}>
              <article className={`pipeline-stage ${stage.className}`}>
                <Icon size={20} />
                <h3>{stage.title}</h3>
                <ol>
                  {stage.steps.map(([number, step]) => (
                    <li key={step}><span>{number}</span>{step}</li>
                  ))}
                </ol>
              </article>
              {stageIndex < STAGES.length - 1 ? <ArrowRight className="pipeline-arrow" size={18} /> : null}
            </div>
          );
        })}
      </div>

      <div className="stage-counts-grid">
        <StageCounts title="Collect">
          <div className="pipeline-helper-card">
            Staging is a temporary holding area for newly scraped images. Each scrape run creates a batch of candidate images. The ingest step validates that batch, removes duplicates/corrupt/low-resolution files, and only accepted images are moved into the Review queue.
          </div>
          <details className="stat-collapse">
            <summary>Last scrape run stats</summary>
            <div className="pipeline-metrics nested-metrics">
              <Metric label="URLs found" value={collect.last_run_urls_found} />
              <Metric label="Downloaded" value={collect.last_run_downloaded} />
              <Metric label="Failed" value={collect.last_run_failed} />
              <Metric label="Accepted into Review" value={collect.last_run_accepted_into_review} />
              <Metric label="Duplicates skipped" value={collect.last_run_duplicates_skipped} />
              <Metric label="Weak warnings" value={collect.last_run_weak_warnings} />
            </div>
          </details>
          <details className="stat-collapse">
            <summary>Total collection stats</summary>
            <div className="pipeline-metrics nested-metrics">
              <Metric label="Scrape runs" value={collect.total_scrape_runs} />
              <Metric label="URLs found" value={collect.total_urls_found_across_runs} />
              <Metric label="Downloaded" value={collect.total_downloaded_across_runs} />
              <Metric label="Accepted into Review" value={collect.total_accepted_into_review_across_runs} />
              <Metric label="Duplicates skipped" value={collect.total_duplicates_skipped_across_runs} />
            </div>
          </details>
          <Metric label="Current Review queue" value={collect.current_review_queue_count} />
        </StageCounts>

        <StageCounts title="Review">
          <Metric label="Review queue" value={review.review_queue_count} />
          <Metric label="Curated" value={review.curated_count} />
          <Metric label="Rejected" value={review.rejected_count} />
          <Metric label="Curated positives" value={review.curated_positive_count} />
          <Metric label="Curated negatives" value={review.curated_negative_count} />
          <Metric label="Curated hard negatives" value={review.curated_hard_negative_count} />
        </StageCounts>

        <StageCounts title="Annotate">
          <Metric label="Curated positives" value={annotation.curated_positive_count} />
          <Metric label="Annotated positives" value={annotation.annotated_positive_images} />
          <Metric label="Unannotated positives" value={annotation.unannotated_positive_images} />
          <Metric label="Total COCO annotations" value={annotation.total_coco_annotations} />
        </StageCounts>

        <StageCounts title="Audit / Export">
          <Metric label="COCO images" value={coco.coco_images} />
          <Metric label="COCO annotations" value={coco.coco_annotations} />
          <Metric label="Annotation audit" value={scriptResults?.annotation_audit ? statusText(scriptResults.annotation_audit) : auditExport.last_annotation_audit_status} />
          <Metric label="Duplicate audit" value={scriptResults?.duplicate_audit ? statusText(scriptResults.duplicate_audit) : auditExport.last_duplicate_audit_status} />
          <Metric label="YOLO export" value={scriptResults?.yolo_export ? statusText(scriptResults.yolo_export) : auditExport.last_yolo_export_status} />
          <Metric label="YOLO label files / boxes" value={`${auditExport.yolo_label_file_count || 0} / ${auditExport.yolo_bbox_count || 0}`} />
        </StageCounts>
      </div>

      {warnings.length ? (
        <section className="consistency-panel">
          <h2>Consistency Warnings</h2>
          {warnings.map((warning) => (
            <div className={warning.level === 'info' ? 'inline-info' : 'inline-warning'} key={warning.code}>
              {warning.message}
            </div>
          ))}
        </section>
      ) : null}

      <DatasetComposition composition={composition} />
      <DiagnosticsPanel diagnostics={diagnostics} />
    </section>
  );
}
