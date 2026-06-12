import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, FolderCheck, RotateCcw, Tag, XCircle, ZoomIn, ZoomOut } from 'lucide-react';
import { imageUrl, thumbnailUrl } from '../api/client.js';
import MetadataPanel from './MetadataPanel.jsx';
import MetadataStatusBadge from './MetadataStatusBadge.jsx';
import SystemMetadataPanel from './SystemMetadataPanel.jsx';

function nextWheelZoom(current, event) {
  const magnitude = Math.max(0.08, Math.min(0.55, Math.abs(event.deltaY) / 260));
  const direction = event.deltaY > 0 ? -1 : 1;
  return Math.max(0.5, Math.min(4, Number((current + (direction * magnitude)).toFixed(2))));
}

function zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY) {
  if (!viewport || !previousZoom || !nextZoom || previousZoom === nextZoom) return;
  const stage = viewport.querySelector('.review-image-stage') || viewport.firstElementChild;
  const previousOffsetX = stage?.offsetLeft || 0;
  const previousOffsetY = stage?.offsetTop || 0;
  const imageX = (viewport.scrollLeft + pointerX - previousOffsetX) / previousZoom;
  const imageY = (viewport.scrollTop + pointerY - previousOffsetY) / previousZoom;
  requestAnimationFrame(() => {
    const nextOffsetX = stage?.offsetLeft || 0;
    const nextOffsetY = stage?.offsetTop || 0;
    viewport.scrollLeft = nextOffsetX + (imageX * nextZoom) - pointerX;
    viewport.scrollTop = nextOffsetY + (imageY * nextZoom) - pointerY;
  });
}

function zoomViewportAtPointer(viewport, previousZoom, nextZoom, event) {
  if (!viewport) return;
  const rect = viewport.getBoundingClientRect();
  const pointerX = Math.max(0, Math.min(viewport.clientWidth, event.clientX - rect.left));
  const pointerY = Math.max(0, Math.min(viewport.clientHeight, event.clientY - rect.top));
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY);
}

function zoomViewportAtCenter(viewport, previousZoom, nextZoom) {
  if (!viewport) return;
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, viewport.clientWidth / 2, viewport.clientHeight / 2);
}

function metadataLine(image) {
  const metadata = image?.metadata || {};
  const bits = [
    metadata.query,
    metadata.source_type,
    metadata.width && metadata.height ? `${metadata.width}x${metadata.height}` : null,
  ].filter(Boolean);
  return bits.join(' | ');
}

function ReviewImageViewer({ image }) {
  const [zoom, setZoom] = useState(1);
  const [imageSize, setImageSize] = useState({ naturalWidth: 0, naturalHeight: 0 });
  const viewportRef = useRef(null);

  useEffect(() => {
    setZoom(1);
  }, [image?.filename]);

  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return undefined;

    function handleWheel(event) {
      if (!event.ctrlKey && !event.metaKey) return;
      event.preventDefault();
      event.stopPropagation();
      setZoom((value) => {
        const nextZoom = nextWheelZoom(value, event);
        zoomViewportAtPointer(viewport, value, nextZoom, event);
        return nextZoom;
      });
    }

    viewport.addEventListener('wheel', handleWheel, { passive: false });
    return () => viewport.removeEventListener('wheel', handleWheel);
  }, []);

  if (!image) {
    return <div className="empty-canvas">Select a review image to preview it.</div>;
  }

  const displayWidth = imageSize.naturalWidth ? Math.round(imageSize.naturalWidth * zoom) : null;
  const stageStyle = displayWidth ? { width: `${displayWidth}px` } : undefined;

  function setZoomFromControl(getNextZoom) {
    setZoom((value) => {
      const nextZoom = getNextZoom(value);
      zoomViewportAtCenter(viewportRef.current, value, nextZoom);
      return nextZoom;
    });
  }

  return (
    <div className="review-image-shell">
      <div className="canvas-zoom-controls" aria-label="Review image zoom controls">
        <button type="button" onClick={() => setZoomFromControl((value) => Math.max(0.5, value - 0.25))} title="Zoom out">
          <ZoomOut size={15} />
        </button>
        <input
          type="range"
          min="0.5"
          max="4"
          step="0.25"
          value={zoom}
          onChange={(event) => setZoomFromControl(() => Number(event.target.value))}
          aria-label="Review image zoom"
        />
        <button type="button" onClick={() => setZoomFromControl((value) => Math.min(4, value + 0.25))} title="Zoom in">
          <ZoomIn size={15} />
        </button>
        <button type="button" onClick={() => setZoomFromControl(() => 1)} title="Reset zoom">
          <RotateCcw size={15} />
        </button>
        <span className="canvas-zoom-readout">{Math.round(zoom * 100)}%</span>
      </div>
      <div ref={viewportRef} className="review-image-viewport">
        <div className="review-image-stage" style={stageStyle}>
          <img
            src={imageUrl(image.filename, 'review')}
            alt={image.filename}
            draggable={false}
            onLoad={(event) => {
              const img = event.currentTarget;
              setImageSize({ naturalWidth: img.naturalWidth, naturalHeight: img.naturalHeight });
            }}
          />
        </div>
      </div>
    </div>
  );
}

export default function CurationPanel({
  images,
  selectedImage,
  busy,
  onSelect,
  onApprove,
  onReject,
  metadata,
  metadataOptions,
  metadataSuggestion,
  onSaveMetadata,
  onRefreshMetadataSuggestion,
  onRegenerateMetadataSuggestion,
}) {
  return (
    <section className="curation-workspace review-focus-workspace">
      {images.length === 0 ? (
        <div className="empty-workspace">
          <h2>Review Queue Empty</h2>
          <p>New scraper or ingest outputs will appear here before curation.</p>
        </div>
      ) : null}

      {images.length > 0 ? (
        <div className="review-focus-stage">
          <div className="selected-title review-selected-title">
            <div className="review-info-copy">
              <h2>{selectedImage?.filename || 'Review Queue'}</h2>
              <p className="muted">{selectedImage ? (metadataLine(selectedImage) || 'No extra metadata recorded.') : `${images.length} image(s) awaiting curation`}</p>
            </div>
            {selectedImage ? <MetadataStatusBadge status={selectedImage.metadata_status} /> : null}
          </div>

          <ReviewImageViewer image={selectedImage} />

          <aside className="focus-drawer focus-drawer-left review-queue-drawer" aria-label="Review queue drawer">
            <div className="focus-edge-hint focus-edge-hint-left">Queue</div>
            <div className="focus-drawer-content">
              <div className="review-grid" aria-label="Review images">
                {images.map((image) => (
                  <button
                    key={image.filename}
                    className={selectedImage?.filename === image.filename ? 'review-tile selected' : 'review-tile'}
                    onClick={() => onSelect(image)}
                  >
                    <div className="thumb-with-badge">
                      <img src={thumbnailUrl(image.filename, 'review')} alt="" loading="lazy" />
                      <MetadataStatusBadge status={image.metadata_status} compact />
                    </div>
                    <span>{image.filename}</span>
                    <small>{image.width || '?'}x{image.height || '?'}</small>
                  </button>
                ))}
              </div>
            </div>
          </aside>

          <aside className="focus-drawer focus-drawer-right review-actions-drawer" aria-label="Review actions drawer">
            <div className="focus-edge-hint focus-edge-hint-right">Curation</div>
            <div className="focus-drawer-content">
              <div className="review-info">
                <div className="review-info-copy">
                  <h2>Curation</h2>
                  <p className="muted">{selectedImage ? 'Classify this review image.' : 'Select an image first.'}</p>
                </div>
                <div className="review-actions">
                  <button className="primary" disabled={busy || !selectedImage} onClick={() => onApprove(selectedImage, 'positive')}>
                    <CheckCircle2 size={16} /> Positive <kbd>U</kbd>
                  </button>
                  <button disabled={busy || !selectedImage} onClick={() => onApprove(selectedImage, 'negative')}>
                    <FolderCheck size={16} /> Negative <kbd>I</kbd>
                  </button>
                  <button disabled={busy || !selectedImage} onClick={() => onApprove(selectedImage, 'hard_negative')}>
                    <Tag size={16} /> Hard negative <kbd>O</kbd>
                  </button>
                  <button className="danger" disabled={busy || !selectedImage} onClick={() => onReject(selectedImage)}>
                    <XCircle size={16} /> Reject <kbd>P</kbd>
                  </button>
                </div>
              </div>
              {selectedImage ? (
                <div className="review-info review-system-info">
                  <div className="metadata-grid compact-metadata">
                    <div><label>current category</label><strong>{selectedImage.metadata?.image_category || selectedImage.metadata?.category || 'unknown'}</strong></div>
                    <div><label>stage</label><strong>{selectedImage.metadata?.curation_stage || 'review'}</strong></div>
                    <div><label>md5</label><strong>{selectedImage.metadata?.md5_hash || 'unknown'}</strong></div>
                    <div><label>pHash</label><strong>{selectedImage.metadata?.phash || 'unknown'}</strong></div>
                  </div>
                </div>
              ) : null}
            </div>
          </aside>

          {selectedImage ? (
            <aside className="focus-bottom-drawer review-metadata-drawer" aria-label="Review metadata drawer">
              <div className="focus-bottom-hint">Failure-mode metadata</div>
              <div className="focus-bottom-content">
                <MetadataPanel
                  compact
                  metadata={metadata || selectedImage.metadata}
                  options={metadataOptions}
                  suggestionStatus={metadataSuggestion}
                  busy={busy}
                  onSave={onSaveMetadata}
                  onRefreshSuggestion={onRefreshMetadataSuggestion}
                  onRegenerateSuggestion={onRegenerateMetadataSuggestion}
                />
                <SystemMetadataPanel metadata={selectedImage.metadata} title="Current System Metadata" compact />
              </div>
            </aside>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
