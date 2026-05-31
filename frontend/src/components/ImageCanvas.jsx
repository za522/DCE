import { useState } from 'react';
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

function clampBox([x, y, w, h], width, height) {
  const nextW = Math.max(1, Math.min(w, width));
  const nextH = Math.max(1, Math.min(h, height));
  const nextX = Math.max(0, Math.min(x, width - nextW));
  const nextY = Math.max(0, Math.min(y, height - nextH));
  return [nextX, nextY, nextW, nextH];
}

function bboxToXyxy([x, y, w, h]) {
  return [x, y, x + w, y + h].map((value) => Math.round(value));
}

function DraggableDraftBox({ draft, index, scale, displayBox, imageSize, disabled, onMove, onReject }) {
  const bbox = displayBox || draft?.proposal?.bbox;
  if (!bbox || bbox.length !== 4) return null;
  const [x, y, w, h] = bbox;
  return (
    <g className={disabled ? 'draft-edit disabled' : 'draft-edit'}>
      <rect
        x={x * scale.x}
        y={y * scale.y}
        width={w * scale.x}
        height={h * scale.y}
        onPointerDown={(event) => {
          if (disabled || !onMove) return;
          event.preventDefault();
          event.stopPropagation();
          const start = {
            clientX: event.clientX,
            clientY: event.clientY,
            bbox,
          };
          event.currentTarget.setPointerCapture(event.pointerId);
          onMove(draft.proposal_id, bboxToXyxy(bbox), {
            type: 'start',
            start,
            imageSize,
          });
        }}
      />
      <text x={(x * scale.x) + 6} y={Math.max(16, (y * scale.y) - 22)}>Drag frame to adjust</text>
      <DraftRejectButton
        bbox={bbox}
        scale={scale}
        label={`Reject AI draft ${index + 1}`}
        onClick={disabled ? null : onReject}
      />
    </g>
  );
}

function DraftRejectButton({ bbox, scale, label, onClick }) {
  if (!bbox || bbox.length !== 4 || !onClick) return null;
  const [x, y, w] = bbox;
  const cx = (x + w) * scale.x;
  const cy = y * scale.y;
  return (
    <g
      className="draft-reject-button"
      onClick={(event) => {
        event.stopPropagation();
        onClick();
      }}
      role="button"
      aria-label={label}
    >
      <circle cx={cx} cy={cy} r="13" />
      <text x={cx} y={cy + 5} textAnchor="middle">X</text>
    </g>
  );
}

function BoxXyxy({ box, scale, className, label }) {
  if (!box || box.length !== 4) return null;
  const [x1, y1, x2, y2] = box;
  return (
    <g className={className}>
      <rect x={x1 * scale.x} y={y1 * scale.y} width={(x2 - x1) * scale.x} height={(y2 - y1) * scale.y} />
      {label ? <text x={(x1 * scale.x) + 6} y={Math.max(16, (y1 * scale.y) - 6)}>{label}</text> : null}
    </g>
  );
}

export default function ImageCanvas({
  image,
  imageSize,
  onImageSize,
  annotations,
  aiDrafts = [],
  dinoBoxes = [],
  showDinoBoxes = false,
  proposal,
  point,
  selectedAnnotationId,
  onClickPoint,
  onRejectAiDraft,
  onMoveAiDraft,
  aiDraftEditingEnabled = false,
}) {
  const [dragState, setDragState] = useState(null);
  const [dragBoxes, setDragBoxes] = useState({});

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
        <svg
          className="overlay"
          viewBox={`0 0 ${imageSize.displayWidth || 1} ${imageSize.displayHeight || 1}`}
          onPointerMove={(event) => {
            if (!dragState) return;
            const dx = (event.clientX - dragState.start.clientX) / scale.x;
            const dy = (event.clientY - dragState.start.clientY) / scale.y;
            const [x, y, w, h] = dragState.start.bbox;
            const nextBox = clampBox(
              [x + dx, y + dy, w, h],
              imageSize.naturalWidth || imageSize.displayWidth || 1,
              imageSize.naturalHeight || imageSize.displayHeight || 1,
            );
            setDragBoxes((current) => ({ ...current, [dragState.proposalId]: nextBox }));
          }}
          onPointerUp={() => {
            if (!dragState) return;
            const finalBox = dragBoxes[dragState.proposalId] || dragState.start.bbox;
            const finalXyxy = bboxToXyxy(finalBox);
            setDragState(null);
            onMoveAiDraft?.(dragState.proposalId, finalXyxy);
          }}
          onPointerCancel={() => {
            if (!dragState) return;
            setDragBoxes((current) => {
              const next = { ...current };
              delete next[dragState.proposalId];
              return next;
            });
            setDragState(null);
          }}
        >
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
          {aiDrafts.map((draft, index) => {
            const draftProposal = draft.proposal || {};
            const displayBox = dragBoxes[draft.proposal_id] || draftProposal.bbox;
            return (
              <g key={draft.proposal_id || index} className="ai-draft-overlay">
                {(draftProposal.segmentation || []).map((poly, polyIndex) => (
                  <polygon key={`ai-draft-${index}-${polyIndex}`} points={polygonPoints(poly, scale)} />
                ))}
                <Box bbox={draftProposal.bbox} scale={scale} className="" label={`AI draft ${index + 1}`} />
                <DraggableDraftBox
                  draft={draft}
                  index={index}
                  scale={scale}
                  displayBox={displayBox}
                  imageSize={imageSize}
                  disabled={!aiDraftEditingEnabled}
                  onMove={(proposalId, _box, meta) => {
                    setDragState({ proposalId, start: meta.start });
                    setDragBoxes((current) => ({ ...current, [proposalId]: meta.start.bbox }));
                  }}
                  onReject={onRejectAiDraft ? () => onRejectAiDraft(draft.proposal_id) : null}
                />
              </g>
            );
          })}
          {showDinoBoxes ? dinoBoxes.map((candidate, index) => (
            <BoxXyxy
              key={`${candidate.prompt || 'dino'}-${index}-${candidate.score || 0}`}
              box={candidate.box_xyxy}
              scale={scale}
              className={candidate.passes_min_score === false ? 'dino-box-overlay low-score' : 'dino-box-overlay'}
              label={`${candidate.passes_min_score === false ? 'raw-low' : 'raw DINO'} ${Number(candidate.score || 0).toFixed(2)}`}
            />
          )) : null}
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
