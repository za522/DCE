import { CheckCircle2, Circle, Search } from 'lucide-react';

export default function ImageList({ images, selectedFilename, onSelect }) {
  return (
    <aside className="image-list">
      <div className="list-search">
        <Search size={16} />
        <input placeholder="Filter images" onChange={(event) => {
          const query = event.target.value.toLowerCase();
          document.querySelectorAll('[data-image-row]').forEach((row) => {
            row.hidden = !row.dataset.filename.toLowerCase().includes(query);
          });
        }} />
      </div>
      <section>
        <h2><Circle size={16} /> Unannotated <span>{images.unannotated.length}</span></h2>
        <div className="rows">
          {images.unannotated.map((image) => (
            <button
              data-image-row
              data-filename={image.filename}
              className={image.filename === selectedFilename ? 'selected' : ''}
              key={image.filename}
              onClick={() => onSelect(image)}
            >
              <span>{image.filename}</span>
              <small>{image.width}x{image.height}</small>
            </button>
          ))}
        </div>
      </section>
      <section>
        <h2><CheckCircle2 size={16} /> Annotated <span>{images.annotated.length}</span></h2>
        <div className="rows">
          {images.annotated.map((image) => (
            <button
              data-image-row
              data-filename={image.filename}
              className={image.filename === selectedFilename ? 'selected' : ''}
              key={image.filename}
              onClick={() => onSelect(image)}
            >
              <span>{image.filename}</span>
              <small>{image.annotation_count} annotation(s)</small>
            </button>
          ))}
        </div>
      </section>
    </aside>
  );
}
