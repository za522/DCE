import { AlertTriangle, Check, X } from 'lucide-react';
import ThumbnailPreview from './ThumbnailPreview.jsx';

export default function BatchConfirmPanel({ pending, images, busy, onCancel, onApply }) {
  if (!pending) return null;
  const fieldEntries = Object.entries(pending.updates || {});

  return (
    <div className="confirm-backdrop" role="dialog" aria-modal="true">
      <section className="confirm-panel">
        <h2><AlertTriangle size={18} /> Confirm Batch Metadata</h2>
        <div className="confirm-summary">
          <div><span>Images affected</span><strong>{images.length}</strong></div>
          <div><span>Scope</span><strong>{pending.scope === 'filtered' ? 'Filtered images' : 'Selected images'}</strong></div>
          <div><span>Overwrite</span><strong>{pending.overwrite ? 'On' : 'Off'}</strong></div>
        </div>
        <div className="confirm-fields">
          {fieldEntries.map(([field, value]) => (
            <span key={field}>{field} = {value}</span>
          ))}
        </div>
        <p className="muted">
          {pending.overwrite
            ? 'Existing non-unknown values may be replaced.'
            : 'Existing non-unknown values will be skipped.'}
        </p>
        <ThumbnailPreview images={images} label={pending.scope === 'filtered' ? 'filtered' : 'selected'} />
        <div className="confirm-actions">
          <button onClick={onCancel} disabled={busy}><X size={16} /> Cancel</button>
          <button className="primary" onClick={onApply} disabled={busy || images.length === 0}>
            <Check size={16} /> Confirm apply
          </button>
        </div>
      </section>
    </div>
  );
}
