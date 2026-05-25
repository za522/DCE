import { Images } from 'lucide-react';
import ThumbnailPreview from './ThumbnailPreview.jsx';

export default function BatchWorkspace({ images }) {
  return (
    <section className="batch-workspace">
      <div className="selected-title">
        <div>
          <h2><Images size={18} /> Batch Preview</h2>
          <p>{images.length} selected image(s). SAM 2 annotation is disabled in multi-image mode.</p>
        </div>
      </div>
      <ThumbnailPreview
        images={images}
        limit={48}
        variant="large"
        showBadges
      />
    </section>
  );
}
