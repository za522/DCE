import { AlertTriangle, CheckCircle2, Clock, FileText, Loader2, Play, XCircle } from 'lucide-react';

const TASKS = [
  {
    key: 'annotation_audit',
    title: 'Annotation Audit',
    description: 'Validate COCO annotation structure and bounding boxes.',
    runLabel: 'Run annotation audit',
    statusKey: 'annotation_audit',
  },
  {
    key: 'yolo_export',
    title: 'COCO to YOLO Export',
    description: 'Generate YOLO labels and dataset.yaml from the COCO master.',
    runLabel: 'Run YOLO export',
    statusKey: 'yolo_export',
    warning: 'YOLO export currently may produce 0 labels / 0 boxes until the split/export workflow is finalised.',
  },
  {
    key: 'manifest',
    title: 'Manifest Generation',
    description: 'Generate the dataset manifest CSV from metadata.',
    runLabel: 'Generate manifest',
    statusKey: 'manifest',
  },
  {
    key: 'dataset_report',
    title: 'Dataset Report',
    description: 'Generate dataset report output if the script exists.',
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

export default function AuditExportPanel({ availability, results, runningKey, onRun }) {
  const scripts = availability?.scripts || {};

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
        <span>YOLO export currently may produce 0 labels / 0 boxes until the split/export workflow is finalised.</span>
      </div>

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
