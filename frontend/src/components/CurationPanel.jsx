import { CheckCircle2, FolderCheck, Tag, XCircle } from 'lucide-react';
import { imageUrl, thumbnailUrl } from '../api/client.js';
import SystemMetadataPanel from './SystemMetadataPanel.jsx';

function metadataLine(image) {
  const metadata = image?.metadata || {};
  const bits = [
    metadata.query,
    metadata.source_type,
    metadata.width && metadata.height ? `${metadata.width}x${metadata.height}` : null,
  ].filter(Boolean);
  return bits.join(' | ');
}

export default function CurationPanel({
  images,
  selectedImage,
  busy,
  onSelect,
  onApprove,
  onReject,
}) {
  return (
    <section className="curation-workspace">
      <div className="selected-title">
        <div>
          <h2>Review Queue</h2>
          <p>{images.length} image(s) awaiting curation</p>
        </div>
      </div>

      {images.length === 0 ? (
        <div className="empty-workspace">
          <h2>Review Queue Empty</h2>
          <p>New scraper or ingest outputs will appear here before curation.</p>
        </div>
      ) : null}

      {images.length > 0 ? (
        <div className="curation-layout">
          <div className="review-grid" aria-label="Review images">
            {images.map((image) => (
              <button
                key={image.filename}
                className={selectedImage?.filename === image.filename ? 'review-tile selected' : 'review-tile'}
                onClick={() => onSelect(image)}
              >
                <img src={thumbnailUrl(image.filename, 'review')} alt="" loading="lazy" />
                <span>{image.filename}</span>
                <small>{image.width || '?'}x{image.height || '?'}</small>
              </button>
            ))}
          </div>

          <div className="review-detail">
            {!selectedImage ? (
              <div className="empty-canvas">Select a review image to preview it.</div>
            ) : (
              <>
                <div className="review-preview">
                  <img src={imageUrl(selectedImage.filename, 'review')} alt={selectedImage.filename} />
                </div>
                <div className="review-info">
                  <h2>{selectedImage.filename}</h2>
                  <p className="muted">{metadataLine(selectedImage) || 'No extra metadata recorded.'}</p>
                  <div className="review-actions">
                    <button className="primary" disabled={busy} onClick={() => onApprove(selectedImage, 'positive')}>
                      <CheckCircle2 size={16} /> Approve positive
                    </button>
                    <button disabled={busy} onClick={() => onApprove(selectedImage, 'negative')}>
                      <FolderCheck size={16} /> Approve negative
                    </button>
                    <button disabled={busy} onClick={() => onApprove(selectedImage, 'hard_negative')}>
                      <Tag size={16} /> Approve hard negative
                    </button>
                    <button className="danger" disabled={busy} onClick={() => onReject(selectedImage)}>
                      <XCircle size={16} /> Reject
                    </button>
                  </div>
                  <div className="metadata-grid compact-metadata">
                    <div><label>current category</label><strong>{selectedImage.metadata?.image_category || selectedImage.metadata?.category || 'unknown'}</strong></div>
                    <div><label>stage</label><strong>{selectedImage.metadata?.curation_stage || 'review'}</strong></div>
                    <div><label>md5</label><strong>{selectedImage.metadata?.md5_hash || 'unknown'}</strong></div>
                    <div><label>pHash</label><strong>{selectedImage.metadata?.phash || 'unknown'}</strong></div>
                  </div>
                  <SystemMetadataPanel metadata={selectedImage.metadata} title="Current System Metadata" />
                </div>
              </>
            )}
          </div>
        </div>
      ) : null}
    </section>
  );
}
