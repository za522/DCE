const SYSTEM_FIELDS = [
  'filename',
  'curation_stage',
  'image_category',
  'category',
  'object_class',
  'has_vape',
  'label_status',
  'num_vapes',
  'annotation_type',
  'source_type',
  'local_path',
];

function displayValue(value) {
  if (Array.isArray(value)) return value.join(', ');
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (value === null || value === undefined || value === '') return 'unknown';
  return String(value);
}

export default function SystemMetadataPanel({ metadata, title = 'System Metadata', compact = false }) {
  if (!metadata) return null;

  return (
    <section className={compact ? 'system-metadata-panel compact-system-metadata-panel' : 'system-metadata-panel'}>
      <h2>{title}</h2>
      <div className="system-metadata-grid">
        {SYSTEM_FIELDS.map((field) => (
          <div key={field}>
            <label>{field}</label>
            <strong>{displayValue(metadata[field])}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}
