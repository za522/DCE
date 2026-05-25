import { BarChart3 } from 'lucide-react';
import { METADATA_FIELDS } from './MetadataPanel.jsx';

function percent(value) {
  return `${Math.round((value || 0) * 100)}%`;
}

function TopValues({ distribution }) {
  const entries = Object.entries(distribution || {})
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4);
  return (
    <div className="top-values">
      {entries.map(([value, count]) => (
        <span key={value}>{value}: {count}</span>
      ))}
    </div>
  );
}

export default function CoverageDashboard({ coverage }) {
  if (!coverage) {
    return (
      <section className="coverage-panel">
        <h2><BarChart3 size={16} /> Metadata Coverage</h2>
        <p className="muted">Coverage will appear after the API loads.</p>
      </section>
    );
  }

  const curated = coverage.curated_positives || {};

  return (
    <section className="coverage-panel">
      <h2><BarChart3 size={16} /> Metadata Coverage</h2>
      <p className="muted">
        All records: {coverage.counts?.all || 0} | curated positives: {coverage.counts?.curated_positives || 0}
      </p>
      <div className="coverage-table">
        <div className="coverage-head">
          <span>Field</span>
          <span>All</span>
          <span>Curated +</span>
          <span>Unknown</span>
          <span>Distribution</span>
        </div>
        {METADATA_FIELDS.map((field) => {
          const allField = coverage.all?.[field] || {};
          const curatedField = curated[field] || {};
          return (
            <div className="coverage-row" key={field}>
              <strong>{field}</strong>
              <span>{percent(allField.coverage)}</span>
              <span>{percent(curatedField.coverage)}</span>
              <span>{allField.unknown ?? 0}</span>
              <TopValues distribution={allField.distribution} />
            </div>
          );
        })}
      </div>
    </section>
  );
}
