import { Check, RefreshCw, Save, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';
import SystemMetadataPanel from './SystemMetadataPanel.jsx';

export const METADATA_FIELDS = [
  'surface',
  'lighting',
  'occlusion',
  'background_clutter',
  'motion_blur',
];

function formatConfidence(value) {
  if (typeof value !== 'number') return '0%';
  return `${Math.round(value * 100)}%`;
}

function suggestionFor(suggestion, field) {
  return suggestion?.fields?.[field] || null;
}

export default function MetadataPanel({
  metadata,
  options,
  suggestionStatus,
  busy,
  onSave,
  onRefreshSuggestion,
  onRegenerateSuggestion,
  compact = false,
}) {
  const [draft, setDraft] = useState({});
  const [dirty, setDirty] = useState(false);
  const [dirtyFields, setDirtyFields] = useState(new Set());

  useEffect(() => {
    setDraft(metadata || {});
    setDirty(false);
    setDirtyFields(new Set());
  }, [metadata]);

  async function updateField(field, value, saveNow = false) {
    setDraft((current) => ({ ...current, [field]: value }));
    setDirty(true);
    setDirtyFields((current) => new Set([...current, field]));
    if (saveNow && onSave) {
      await onSave({ [field]: value ?? 'unknown' });
      setDirtyFields((current) => {
        const next = new Set(current);
        next.delete(field);
        setDirty(next.size > 0);
        return next;
      });
    }
  }

  async function acceptField(field) {
    const suggestion = suggestionFor(suggestionStatus?.suggestion, field);
    if (!suggestion || suggestion.value === 'unknown') return;
    await updateField(field, suggestion.value, true);
  }

  async function acceptAllSuggestions() {
    const suggestion = suggestionStatus?.suggestion;
    if (!suggestion?.fields) return;
    const next = { ...draft };
    METADATA_FIELDS.forEach((field) => {
      const fieldSuggestion = suggestionFor(suggestion, field);
      if (fieldSuggestion?.value && fieldSuggestion.value !== 'unknown') {
        next[field] = fieldSuggestion.value;
      }
    });
    setDraft(next);
    setDirty(true);
    setDirtyFields(new Set(METADATA_FIELDS));
    await onSave(METADATA_FIELDS.reduce((updates, field) => {
      updates[field] = next[field] ?? 'unknown';
      return updates;
    }, {}));
    setDirty(false);
    setDirtyFields(new Set());
  }

  async function saveDirtyFields() {
    const fieldsToSave = METADATA_FIELDS.filter((field) => dirtyFields.has(field));
    if (!fieldsToSave.length) return;
    await onSave(fieldsToSave.reduce((updates, field) => {
      updates[field] = draft[field] ?? 'unknown';
      return updates;
    }, {}));
    setDirty(false);
    setDirtyFields(new Set());
  }

  const suggestion = suggestionStatus?.suggestion;
  const suggestionRunning = ['queued', 'running'].includes(suggestionStatus?.status);
  const hasUsableSuggestions = METADATA_FIELDS.some((field) => {
    const fieldSuggestion = suggestionFor(suggestion, field);
    return fieldSuggestion?.value && fieldSuggestion.value !== 'unknown';
  });

  return (
    <>
      <section className={compact ? 'metadata-panel compact-metadata-panel' : 'metadata-panel'}>
        <h2>
          Failure-Mode Metadata
          <span className="metadata-actions">
            <button
              className="compact-button secondary"
              disabled={!metadata || busy || suggestionRunning || !onRegenerateSuggestion}
              onClick={onRegenerateSuggestion}
            >
              <Sparkles size={15} /> Run AI
            </button>
            <button
              className="compact-button"
              disabled={!metadata || !hasUsableSuggestions || busy}
              onClick={acceptAllSuggestions}
              title="Accept suggested values and log AI-vs-human metadata review rows."
            >
              <Check size={15} /> Accept AI + Save
            </button>
            <button
              className="compact-button"
              disabled={!metadata || !dirty || busy}
              onClick={saveDirtyFields}
              title="Save only fields changed manually in this panel."
            >
              <Save size={15} /> Save
            </button>
          </span>
        </h2>
        <p className="helper-note">Metadata is not required for YOLO training, but it enables failure-mode analysis for the dissertation.</p>
        {!metadata ? <p className="muted">Select an image to view metadata.</p> : null}
        {metadata ? (
          <div className={`ai-metadata-status ${suggestionStatus?.status || 'not_requested'}`}>
            <div>
              <strong><Sparkles size={15} /> AI metadata</strong>
              <span>{suggestionStatus?.message || 'Suggestions run in the background after image selection.'}</span>
              {suggestion?.short_image_description ? <p>{suggestion.short_image_description}</p> : null}
              {suggestion?.dino_prompt_recommendation ? <em>DINO prompt suggestion: {suggestion.dino_prompt_recommendation}</em> : null}
              {suggestionStatus?.error ? <p className="metadata-error">{suggestionStatus.error}</p> : null}
            </div>
            <div className="metadata-actions">
              <button className="compact-button secondary" disabled={busy || !onRefreshSuggestion} onClick={onRefreshSuggestion}>
                <RefreshCw size={14} /> Refresh
              </button>
              <button className="compact-button secondary" disabled={busy || suggestionRunning || !onRegenerateSuggestion} onClick={onRegenerateSuggestion}>
                <Sparkles size={14} /> Regenerate
              </button>
            </div>
          </div>
        ) : null}
        {metadata ? (
          <div className="metadata-grid">
            {METADATA_FIELDS.map((field) => {
              const fieldSuggestion = suggestionFor(suggestion, field);
              const canAccept = fieldSuggestion?.value && fieldSuggestion.value !== 'unknown';
              return (
              <div key={field} className="metadata-field-card">
                <label>
                  {field}
                  {fieldSuggestion ? (
                    <span className={fieldSuggestion.value === 'unknown' ? 'confidence low' : 'confidence'}>
                      {formatConfidence(fieldSuggestion.confidence)}
                    </span>
                  ) : null}
                </label>
                <select
                  value={draft[field] ?? 'unknown'}
                  onChange={(event) => updateField(field, event.target.value, true)}
                  disabled={busy}
                >
                  {(options?.[field] || ['unknown']).map((value) => (
                    <option key={value} value={value}>{value}</option>
                  ))}
                </select>
                {fieldSuggestion ? (
                  <div className="field-suggestion">
                    <span>
                      {fieldSuggestion.source === 'bbox_rule' ? 'Rule' : 'AI'}: <strong>{fieldSuggestion.value}</strong>
                    </span>
                    <button className="icon-chip" disabled={!canAccept || busy} onClick={() => acceptField(field)} title={`Accept ${field} suggestion`}>
                      <Check size={13} />
                    </button>
                  </div>
                ) : null}
              </div>
              );
            })}
          </div>
        ) : null}
      </section>
      <SystemMetadataPanel metadata={metadata} compact={compact} />
    </>
  );
}
