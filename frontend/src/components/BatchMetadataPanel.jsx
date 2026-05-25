import { Layers, Save } from 'lucide-react';
import { useMemo, useState } from 'react';
import { METADATA_FIELDS } from './MetadataPanel.jsx';
import ThumbnailPreview from './ThumbnailPreview.jsx';

export default function BatchMetadataPanel({
  options,
  selectedCount,
  filteredCount,
  selectedPreviewImages,
  filteredPreviewImages,
  busy,
  onConfirm,
}) {
  const [scope, setScope] = useState('selected');
  const [field, setField] = useState('surface');
  const [value, setValue] = useState('unknown');
  const [overwrite, setOverwrite] = useState(false);

  const previewCount = scope === 'filtered' ? filteredCount : selectedCount;
  const previewImages = scope === 'filtered' ? filteredPreviewImages : selectedPreviewImages;
  const valueOptions = useMemo(() => options?.[field] || ['unknown'], [field, options]);

  function changeField(nextField) {
    setField(nextField);
    const nextOptions = options?.[nextField] || ['unknown'];
    setValue(nextOptions[0] || 'unknown');
  }

  return (
    <section className="batch-panel">
      <h2><Layers size={16} /> Batch Metadata</h2>
      <div className="batch-grid">
        <label>
          Scope
          <select value={scope} onChange={(event) => setScope(event.target.value)}>
            <option value="selected">Selected images</option>
            <option value="filtered">All currently filtered images</option>
          </select>
        </label>
        <label>
          Field
          <select value={field} onChange={(event) => changeField(event.target.value)}>
            {METADATA_FIELDS.map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>
        </label>
        <label>
          Value
          <select value={value} onChange={(event) => setValue(event.target.value)}>
            {valueOptions.map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>
        </label>
      </div>
      <label className="overwrite-toggle">
        <input type="checkbox" checked={overwrite} onChange={(event) => setOverwrite(event.target.checked)} />
        Overwrite existing non-unknown values
      </label>
      <div className="batch-preview">
        Preview: {previewCount} image(s). {overwrite ? 'Existing values may be replaced.' : 'Existing non-unknown values will be skipped.'}
      </div>
      <button
        className="primary"
        disabled={busy || previewCount === 0}
        onClick={() => onConfirm({
          scope,
          updates: { [field]: value },
          overwrite,
        })}
      >
        <Save size={16} /> Review batch update
      </button>
      <ThumbnailPreview title="Batch Preview" images={previewImages} label={scope === 'filtered' ? 'filtered' : 'selected'} />
    </section>
  );
}
