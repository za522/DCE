import { CheckCircle2, Circle, Search } from 'lucide-react';
import { thumbnailUrl } from '../api/client.js';

export default function ImageList({
  images,
  selectedFilename,
  selectedBatch,
  filterText,
  onFilter,
  onSelect,
  onToggleBatch,
  onSelectVisible,
  onClearBatch,
}) {
  function Row({ image, detail }) {
    const checked = selectedBatch.has(image.filename);
    return (
      <div className={image.filename === selectedFilename ? 'image-row selected' : 'image-row'}>
        <input
          aria-label={`Select ${image.filename} for batch edit`}
          type="checkbox"
          checked={checked}
          onChange={() => onToggleBatch(image.filename)}
        />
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
      <div className="batch-select-tools">
        <button onClick={onSelectVisible}>Select visible</button>
        <button onClick={onClearBatch}>Clear</button>
        <span>{selectedBatch.size} selected</span>
      </div>
      <section>
        <h2><Circle size={16} /> Unannotated <span>{images.unannotated.length}</span></h2>
        <div className="rows">
          {images.unannotated.map((image) => (
            <Row image={image} detail={`${image.width}x${image.height}`} key={image.filename} />
          ))}
        </div>
      </section>
      <section>
        <h2><CheckCircle2 size={16} /> Annotated <span>{images.annotated.length}</span></h2>
        <div className="rows">
          {images.annotated.map((image) => (
            <Row image={image} detail={`${image.annotation_count} annotation(s)`} key={image.filename} />
          ))}
        </div>
      </section>
    </aside>
  );
}
