const FIELDS = [
  'surface',
  'lighting',
  'occlusion',
  'background_clutter',
  'condition',
  'scale_band',
  'viewpoint',
  'motion_blur',
];

export default function MetadataPanel({ metadata }) {
  return (
    <section className="metadata-panel">
      <h2>Metadata</h2>
      {!metadata ? <p className="muted">Select an image to view metadata.</p> : null}
      {metadata ? (
        <div className="metadata-grid">
          {FIELDS.map((field) => (
            <div key={field}>
              <span>{field}</span>
              <strong>{metadata[field] ?? 'unknown'}</strong>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
