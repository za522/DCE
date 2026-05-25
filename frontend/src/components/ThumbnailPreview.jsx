import { thumbnailUrl } from '../api/client.js';

export default function ThumbnailPreview({ title, images, limit = 24, variant = 'compact', showBadges = false, label = 'selected' }) {
  const shown = images.slice(0, limit);
  if (images.length === 0) return null;

  return (
    <section className={`thumb-preview-panel ${variant === 'large' ? 'large-preview' : ''}`}>
      {title ? <h2>{title}</h2> : null}
      <p className="muted">Showing {shown.length} of {images.length} {label}.</p>
      <div className="thumb-grid">
        {shown.map((image) => (
          <figure key={image.filename}>
            <img src={thumbnailUrl(image.filename)} alt={image.filename} loading="lazy" />
            <figcaption>{image.filename}</figcaption>
            {showBadges ? (
              <div className="thumb-badges">
                <span>{image.metadata?.surface || 'surface: unknown'}</span>
                <span>{image.metadata?.lighting || 'lighting: unknown'}</span>
                <span>{image.metadata?.condition || 'condition: unknown'}</span>
              </div>
            ) : null}
          </figure>
        ))}
      </div>
    </section>
  );
}
