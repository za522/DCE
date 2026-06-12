function badgeInfo(status) {
  const value = status?.status || 'unknown';
  const changedFields = status?.changed_fields || [];
  if (value === 'human_edited') {
    return {
      tone: 'edited',
      title: changedFields.length
        ? `Human changed metadata fields: ${changedFields.join(', ')}`
        : 'Human-edited metadata.',
    };
  }
  if (['suggested', 'reviewed', 'complete'].includes(value)) {
    return {
      tone: 'ready',
      title: value === 'suggested'
        ? 'AI metadata suggested; no human edits tracked.'
        : 'AI metadata reviewed; no human edits tracked.',
    };
  }
  if (['queued', 'running'].includes(value)) {
    return {
      tone: 'pending',
      title: `Metadata enrichment ${value}.`,
    };
  }
  return {
    tone: 'missing',
    title: status?.message || 'Metadata not suggested yet.',
  };
}

export default function MetadataStatusBadge({ status, compact = false }) {
  const info = badgeInfo(status);
  return (
    <span
      className={`metadata-status-badge ${info.tone}${compact ? ' compact' : ''}`}
      title={info.title}
      aria-label={info.title}
    >
      M
    </span>
  );
}
