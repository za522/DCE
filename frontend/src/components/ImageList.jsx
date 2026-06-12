import { ChevronDown, ChevronRight, Search } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { thumbnailUrl } from '../api/client.js';
import MetadataStatusBadge from './MetadataStatusBadge.jsx';

function groupLabel(image) {
  const metadata = image.metadata || {};
  if (metadata.upload_batch_id) return `Upload batch ${metadata.upload_batch_id.replace(/^upload_photo_/, '').replace(/^upload_video_/, '')}`;
  if (metadata.upload_source_type === 'uploaded_photo') return 'Uploaded photos';
  if (metadata.upload_source_type === 'uploaded_video_frame') return 'Uploaded video frames';
  if (metadata.source_type === 'web') return `Scraped: ${metadata.query || 'unknown query'}`;
  if (metadata.source_type === 'synthetic') return `Synthetic: ${metadata.synthetic_method || 'generated'}`;
  if (metadata.source_type) return `${metadata.source_type.replaceAll('_', ' ')}`;
  return 'Untracked source';
}

function makeGroups(items) {
  const groups = new Map();
  items.forEach((image) => {
    const label = groupLabel(image);
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label).push(image);
  });
  return Array.from(groups.entries()).map(([label, groupItems]) => ({ label, items: groupItems }));
}

function groupHasFillableMetadata(items) {
  return items.some((image) => ['not_requested', 'failed', 'unknown'].includes(image.metadata_status?.status || 'unknown'));
}

function groupHasAiDrafts(items, aiDraftFilenames = new Set()) {
  return items.some((image) => aiDraftFilenames.has(image.filename));
}

function annotationCount(image) {
  return Number(image.annotation_count ?? image.num_vapes ?? image.metadata?.num_vapes ?? 0) || 0;
}

function annotationTime(image) {
  const metadata = image.metadata || {};
  return Date.parse(
    metadata.last_annotated_at
    || metadata.annotation_updated_at
    || metadata.updated_at
    || metadata.timestamp
    || '',
  ) || 0;
}

function isHardNegativeAudited(image) {
  return annotationCount(image) > 0 || image.label_status === 'labelled' || image.metadata?.label_status === 'labelled';
}

function progressPercent(done, total) {
  if (!total) return 0;
  return Math.round((done / total) * 100);
}

export default function ImageList({
  images,
  selectedFilename,
  filterText,
  onFilter,
  onSelect,
  onFillMetadata,
  onBatchAiLabel,
  onReviewAiBatch,
  onNavigationListChange,
  keyboardNavigationEnabled = true,
  aiDraftFilenames = new Set(),
}) {
  const [activeTab, setActiveTab] = useState('unannotated');
  const [sortMode, setSortMode] = useState('recent_annotations');
  const [expandedGroups, setExpandedGroups] = useState(new Set());
  const positiveItems = useMemo(() => [...(images.unannotated || []), ...(images.annotated || [])], [images.unannotated, images.annotated]);
  const positiveDone = images.annotated?.length || 0;
  const positiveTotal = positiveItems.length;
  const hardNegativeItems = images.hard_negatives || [];
  const hardNegativeDone = hardNegativeItems.filter(isHardNegativeAudited).length;
  const checklistGroups = useMemo(() => (
    makeGroups(positiveItems).map((group) => {
      const done = group.items.filter((image) => annotationCount(image) > 0).length;
      return { ...group, done, total: group.items.length };
    })
  ), [positiveItems]);
  const rawTabItems = activeTab === 'annotated'
    ? images.annotated
    : activeTab === 'hard_negatives'
      ? images.hard_negatives || []
      : images.unannotated;
  const tabItems = useMemo(() => [...rawTabItems].sort((a, b) => {
    if (activeTab === 'hard_negatives') {
      const aAudited = isHardNegativeAudited(a);
      const bAudited = isHardNegativeAudited(b);
      if (aAudited !== bAudited) return aAudited ? 1 : -1;
    }
    if (sortMode === 'recent_annotations') {
      const aAnnTime = annotationTime(a);
      const bAnnTime = annotationTime(b);
      if (aAnnTime !== bAnnTime) return bAnnTime - aAnnTime;
      const aCount = annotationCount(a);
      const bCount = annotationCount(b);
      if (aCount !== bCount) return bCount - aCount;
    }
    if (sortMode === 'name') return a.filename.localeCompare(b.filename);
    const aTime = Date.parse(a.metadata?.timestamp || '') || 0;
    const bTime = Date.parse(b.metadata?.timestamp || '') || 0;
    if (aTime !== bTime) return bTime - aTime;
    return b.filename.localeCompare(a.filename);
  }), [rawTabItems, activeTab, sortMode]);

  useEffect(() => {
    onNavigationListChange?.({ activeTab, items: tabItems });
  }, [activeTab, tabItems, onNavigationListChange]);

  function sourceDetail(image) {
    const metadata = image.metadata || {};
    if (metadata.upload_batch_id) return `upload batch ${metadata.upload_batch_id}`;
    if (metadata.source_type === 'web') return metadata.query || 'scraped image';
    return metadata.source_type || 'unknown source';
  }

  function toggleGroup(label) {
    setExpandedGroups((current) => {
      const next = new Set(current);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  }

  useEffect(() => {
    if (!keyboardNavigationEnabled || !selectedFilename || !tabItems.length) return undefined;

    function isTextEntryTarget(target) {
      const tag = target?.tagName?.toLowerCase();
      return target?.isContentEditable || ['input', 'textarea', 'select', 'button'].includes(tag);
    }

    function selectOffset(offset) {
      const currentIndex = tabItems.findIndex((image) => image.filename === selectedFilename);
      if (currentIndex < 0) return;
      const nextIndex = Math.max(0, Math.min(tabItems.length - 1, currentIndex + offset));
      if (nextIndex !== currentIndex) onSelect(tabItems[nextIndex]);
    }

    function handleKeyDown(event) {
      if (event.repeat || event.metaKey || event.ctrlKey || event.altKey || isTextEntryTarget(event.target)) return;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
        event.preventDefault();
        selectOffset(1);
      } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
        event.preventDefault();
        selectOffset(-1);
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [keyboardNavigationEnabled, selectedFilename, tabItems, onSelect]);

  function Row({ image, detail }) {
    return (
      <div
        className={[
        'image-row',
        image.filename === selectedFilename ? 'selected' : '',
        image.reannotationQueued ? 'reannotation-queued' : '',
        ].filter(Boolean).join(' ')}
        role="button"
        tabIndex={0}
        onClick={() => onSelect(image)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            onSelect(image);
          }
        }}
      >
        <div className="thumb-with-badge">
          <img src={thumbnailUrl(image.filename)} alt="" loading="lazy" />
          <MetadataStatusBadge status={image.metadata_status} compact />
        </div>
        <div className="image-row-copy">
          <span>{image.filename}</span>
          <small>{detail}</small>
        </div>
      </div>
    );
  }

  return (
    <aside className="image-list">
      <div className="list-search">
        <Search size={16} />
        <input placeholder="Filter images" value={filterText} onChange={(event) => onFilter(event.target.value)} />
      </div>
      <div className="image-list-tabs" role="tablist" aria-label="Annotation image pools">
        <button
          className={activeTab === 'unannotated' ? 'selected' : ''}
          onClick={() => setActiveTab('unannotated')}
          role="tab"
          aria-selected={activeTab === 'unannotated'}
        >
          Unannotated <span>{images.unannotated.length}</span>
        </button>
        <button
          className={activeTab === 'annotated' ? 'selected' : ''}
          onClick={() => setActiveTab('annotated')}
          role="tab"
          aria-selected={activeTab === 'annotated'}
        >
          Annotated <span>{images.annotated.length}</span>
        </button>
        <button
          className={activeTab === 'hard_negatives' ? 'selected' : ''}
          onClick={() => setActiveTab('hard_negatives')}
          role="tab"
          aria-selected={activeTab === 'hard_negatives'}
        >
          Hard neg <span>{(images.hard_negatives || []).length}</span>
        </button>
      </div>
      <div className="annotation-checklist" aria-label="Annotation progress checklist">
        <div className="annotation-checklist-head">
          <strong>Annotation checklist</strong>
          <span>{progressPercent(positiveDone, positiveTotal)}%</span>
        </div>
        <div className="checklist-progress" aria-hidden="true">
          <i style={{ width: `${progressPercent(positiveDone, positiveTotal)}%` }} />
        </div>
        <div className="checklist-metrics">
          <div>
            <span>Positive pool</span>
            <strong>{positiveDone}/{positiveTotal}</strong>
          </div>
          <div>
            <span>Hard neg audit</span>
            <strong>{hardNegativeDone}/{hardNegativeItems.length}</strong>
          </div>
        </div>
        {checklistGroups.length ? (
          <div className="checklist-batches">
            {checklistGroups.slice(0, 6).map((group) => (
              <div className="checklist-batch" key={group.label}>
                <span title={group.label}>{group.label}</span>
                <strong>{group.done}/{group.total}</strong>
              </div>
            ))}
            {checklistGroups.length > 6 ? (
              <div className="checklist-batch muted">
                <span>Other batches</span>
                <strong>{checklistGroups.length - 6}</strong>
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
      <div className="image-list-controls">
        <label>
          Sort
          <select value={sortMode} onChange={(event) => setSortMode(event.target.value)}>
            <option value="recent">Recent first</option>
            <option value="recent_annotations">Recently annotated</option>
            <option value="name">Name</option>
          </select>
        </label>
      </div>
      <section>
        <div className="rows grouped-rows">
          {makeGroups(tabItems).map((group) => {
            const expanded = expandedGroups.has(group.label);
            return (
              <div className="image-group" key={group.label}>
                <div className="image-group-heading">
                  <button type="button" className="image-group-toggle" onClick={() => toggleGroup(group.label)}>
                    {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    <span>{group.label}</span>
                    <strong>{group.items.length}</strong>
                  </button>
                  {onFillMetadata ? (
                    <button
                      type="button"
                      className="image-group-action"
                      disabled={!groupHasFillableMetadata(group.items)}
                      title={groupHasFillableMetadata(group.items) ? 'Queue missing or failed metadata for this batch.' : 'Metadata is already suggested, reviewed, queued, or running for this batch.'}
                      onClick={() => onFillMetadata(group.items)}
                    >
                      Fill M
                    </button>
                  ) : null}
                  {activeTab === 'unannotated' && onBatchAiLabel ? (
                    <button
                      type="button"
                      className="image-group-action ai-action"
                      title="Generate DINO/SAM2 draft labels for this batch. COCO is not changed until review."
                      onClick={() => onBatchAiLabel(group)}
                    >
                      AI Label
                    </button>
                  ) : null}
                  {onReviewAiBatch && groupHasAiDrafts(group.items, aiDraftFilenames) ? (
                    <button
                      type="button"
                      className="image-group-action review-ai-action"
                      title="Review draft AI labels in this batch."
                      onClick={() => onReviewAiBatch(group)}
                    >
                      Review AI
                    </button>
                  ) : null}
                </div>
                {expanded ? group.items.map((image) => (
                  <Row
                    image={image}
                    detail={activeTab === 'annotated'
                      ? `${image.annotation_count} annotation(s) | ${sourceDetail(image)}`
                      : activeTab === 'hard_negatives'
                        ? `${isHardNegativeAudited(image) ? `audited | ${annotationCount(image)} annotation(s)` : 'needs audit'} | ${sourceDetail(image)}`
                        : image.reannotationQueued
                          ? `re-annotation queued | ${image.annotation_count || 0} existing annotation(s)`
                        : `${image.width}x${image.height} | ${sourceDetail(image)}`}
                    key={image.filename}
                  />
                )) : null}
              </div>
            );
          })}
        </div>
      </section>
    </aside>
  );
}
