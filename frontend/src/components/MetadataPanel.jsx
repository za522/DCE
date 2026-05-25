import { Save } from 'lucide-react';
import { useEffect, useState } from 'react';
import SystemMetadataPanel from './SystemMetadataPanel.jsx';

export const METADATA_FIELDS = [
  'surface',
  'lighting',
  'occlusion',
  'background_clutter',
  'condition',
  'scale_band',
  'viewpoint',
  'motion_blur',
];

export default function MetadataPanel({ metadata, options, busy, onSave }) {
  const [draft, setDraft] = useState({});
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setDraft(metadata || {});
    setDirty(false);
  }, [metadata]);

  function updateField(field, value) {
    setDraft((current) => ({ ...current, [field]: value }));
    setDirty(true);
  }

  return (
    <>
      <SystemMetadataPanel metadata={metadata} />
      <section className="metadata-panel">
        <h2>
          Failure-Mode Metadata
          <button
            className="compact-button"
            disabled={!metadata || !dirty || busy}
            onClick={() => onSave(METADATA_FIELDS.reduce((updates, field) => {
              updates[field] = draft[field] ?? 'unknown';
              return updates;
            }, {}))}
          >
            <Save size={15} /> Save
          </button>
        </h2>
        <p className="helper-note">Metadata is not required for YOLO training, but it enables failure-mode analysis for the dissertation.</p>
        {!metadata ? <p className="muted">Select an image to view metadata.</p> : null}
        {metadata ? (
          <div className="metadata-grid">
            {METADATA_FIELDS.map((field) => (
              <div key={field}>
                <label>{field}</label>
                <select
                  value={draft[field] ?? 'unknown'}
                  onChange={(event) => updateField(field, event.target.value)}
                >
                  {(options?.[field] || ['unknown']).map((value) => (
                    <option key={value} value={value}>{value}</option>
                  ))}
                </select>
              </div>
            ))}
          </div>
        ) : null}
      </section>
    </>
  );
}
