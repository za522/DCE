import { Search } from 'lucide-react';
import { useState } from 'react';
import { thumbnailUrl } from '../api/client.js';

export default function ImageList({
  images,
  selectedFilename,
  filterText,
  onFilter,
  onSelect,
}) {
  const [activeTab, setActiveTab] = useState('unannotated');
  const tabItems = activeTab === 'annotated' ? images.annotated : images.unannotated;

  function Row({ image, detail }) {
    return (
      <div className={image.filename === selectedFilename ? 'image-row selected' : 'image-row'}>
        <img src={thumbnailUrl(image.filename)} alt="" loading="lazy" />
        <button onClick={() => onSelect(image)}>
          <span>{image.filename}</span>
          <small>{detail}</small>
        </button>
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
      </div>
      <section>
        <div className="rows">
          {tabItems.map((image) => (
            <Row
              image={image}
              detail={activeTab === 'annotated' ? `${image.annotation_count} annotation(s)` : `${image.width}x${image.height}`}
              key={image.filename}
            />
          ))}
        </div>
      </section>
    </aside>
  );
}
