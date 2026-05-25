import { imageUrl } from '../api/client.js';

function polygonPoints(poly, scale) {
  const points = [];
  for (let i = 0; i < poly.length - 1; i += 2) {
    points.push(`${poly[i] * scale.x},${poly[i + 1] * scale.y}`);
  }
  return points.join(' ');
}

function Box({ bbox, scale, className, label }) {
  if (!bbox || bbox.length !== 4) return null;
  const [x, y, w, h] = bbox;
  return (
    <g className={className}>
      <rect x={x * scale.x} y={y * scale.y} width={w * scale.x} height={h * scale.y} />
      {label ? <text x={(x * scale.x) + 6} y={Math.max(16, (y * scale.y) - 6)}>{label}</text> : null}
    </g>
  );
}

export default function ImageCanvas({
  image,
  imageSize,
  onImageSize,
  annotations,
  proposal,
  point,
  selectedAnnotationId,
  onClickPoint,
}) {
  if (!image) {
    return <div className="empty-canvas">Select a curated positive image.</div>;
  }

  const scale = imageSize.naturalWidth
    ? { x: imageSize.displayWidth / imageSize.naturalWidth, y: imageSize.displayHeight / imageSize.naturalHeight }
    : { x: 1, y: 1 };

  return (
    <div className="canvas-shell">
      <div className="canvas-stage">
        <img
          src={imageUrl(image.filename)}
          alt={image.filename}
          draggable={false}
          onLoad={(event) => {
            const img = event.currentTarget;
            onImageSize({
              naturalWidth: img.naturalWidth,
              naturalHeight: img.naturalHeight,
              displayWidth: img.clientWidth,
              displayHeight: img.clientHeight,
            });
          }}
          onClick={(event) => {
            const rect = event.currentTarget.getBoundingClientRect();
            const x = Math.round((event.clientX - rect.left) * (event.currentTarget.naturalWidth / rect.width));
            const y = Math.round((event.clientY - rect.top) * (event.currentTarget.naturalHeight / rect.height));
            onClickPoint({ x, y });
          }}
        />
        <svg className="overlay" viewBox={`0 0 ${imageSize.displayWidth || 1} ${imageSize.displayHeight || 1}`}>
          {annotations.map((ann, index) => (
            <g key={ann.id} className={ann.id === selectedAnnotationId ? 'accepted selected-ann' : 'accepted'}>
              {(ann.segmentation || []).map((poly, polyIndex) => (
                <polygon key={`${ann.id}-${polyIndex}`} points={polygonPoints(poly, scale)} />
              ))}
              <Box bbox={ann.bbox} scale={scale} className="" label={`A${index + 1} #${ann.id}`} />
            </g>
          ))}
          {proposal ? (
            <g className="proposal">
              {(proposal.segmentation || []).map((poly, polyIndex) => (
                <polygon key={`proposal-${polyIndex}`} points={polygonPoints(poly, scale)} />
              ))}
              <Box bbox={proposal.bbox} scale={scale} className="" label="Proposal" />
            </g>
          ) : null}
          {point ? (
            <g className="point">
              <circle cx={point.x * scale.x} cy={point.y * scale.y} r="7" />
              <line x1={(point.x * scale.x) - 14} y1={point.y * scale.y} x2={(point.x * scale.x) + 14} y2={point.y * scale.y} />
              <line x1={point.x * scale.x} y1={(point.y * scale.y) - 14} x2={point.x * scale.x} y2={(point.y * scale.y) + 14} />
            </g>
          ) : null}
        </svg>
      </div>
    </div>
  );
}
