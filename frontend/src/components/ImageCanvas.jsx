import { useEffect, useRef, useState } from 'react';
import { RotateCcw, ZoomIn, ZoomOut } from 'lucide-react';
import { imageUrl } from '../api/client.js';

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function nextWheelZoom(current, event) {
  const magnitude = Math.max(0.08, Math.min(0.55, Math.abs(event.deltaY) / 260));
  const direction = event.deltaY > 0 ? -1 : 1;
  return Math.max(0.1, Math.min(4, Number((current + (direction * magnitude)).toFixed(2))));
}

function zoomViewportAtPointer(viewport, previousZoom, nextZoom, event) {
  if (!viewport || !previousZoom || !nextZoom || previousZoom === nextZoom) return;
  const rect = viewport.getBoundingClientRect();
  const pointerX = clamp(event.clientX - rect.left, 0, viewport.clientWidth);
  const pointerY = clamp(event.clientY - rect.top, 0, viewport.clientHeight);
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY);
}

function zoomViewportAtPoint(viewport, previousZoom, nextZoom, pointerX, pointerY) {
  if (!viewport || !previousZoom || !nextZoom || previousZoom === nextZoom) return;
  const stage = viewport.querySelector('.canvas-stage') || viewport.firstElementChild;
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

function zoomViewportAtCenter(viewport, previousZoom, nextZoom) {
  if (!viewport) return;
  zoomViewportAtPoint(viewport, previousZoom, nextZoom, viewport.clientWidth / 2, viewport.clientHeight / 2);
}

function polygonPoints(poly, scale) {
  const points = [];
  for (let i = 0; i < poly.length - 1; i += 2) {
    points.push(`${poly[i] * scale.x},${poly[i + 1] * scale.y}`);
  }
  return points.join(' ');
}

function segmentationBbox(segmentation = [], width = 1, height = 1) {
  const xs = [];
  const ys = [];
  segmentation.forEach((poly) => {
    for (let i = 0; i < poly.length - 1; i += 2) {
      xs.push(clamp(Number(poly[i]) || 0, 0, width));
      ys.push(clamp(Number(poly[i + 1]) || 0, 0, height));
    }
  });
  if (!xs.length || !ys.length) return null;
  const x1 = Math.min(...xs);
  const y1 = Math.min(...ys);
  const x2 = Math.max(...xs);
  const y2 = Math.max(...ys);
  return [x1, y1, Math.max(1, x2 - x1), Math.max(1, y2 - y1)].map((value) => Math.round(value));
}

function updateSegmentationPoint(segmentation, polyIndex, pointIndex, point, imageSize) {
  const width = imageSize.naturalWidth || imageSize.displayWidth || 1;
  const height = imageSize.naturalHeight || imageSize.displayHeight || 1;
  const nextSegmentation = segmentation.map((poly, index) => {
    if (index !== polyIndex) return poly;
    const nextPoly = [...poly];
    const offset = pointIndex * 2;
    nextPoly[offset] = Math.round(clamp(point.x, 0, width));
    nextPoly[offset + 1] = Math.round(clamp(point.y, 0, height));
    return nextPoly;
  });
  return nextSegmentation;
}

function EditableProposalPolygon({ proposal, scale, imageSize, disabled, onChange }) {
  const [dragNode, setDragNode] = useState(null);
  const segmentation = proposal?.segmentation || [];
  if (disabled || !proposal || !segmentation.length || !onChange) return null;

  function proposalWithSegmentation(nextSegmentation) {
    const nextBbox = segmentationBbox(
      nextSegmentation,
      imageSize.naturalWidth || imageSize.displayWidth || 1,
      imageSize.naturalHeight || imageSize.displayHeight || 1,
    ) || proposal.bbox;
    return {
      ...proposal,
      proposal_id: null,
      bbox: nextBbox,
      segmentation: nextSegmentation,
      edited_segmentation: true,
      edit_source: 'manual_polygon_nodes',
    };
  }

  return (
    <g className="proposal-edit-layer">
      <text x="12" y="22">Drag polygon points to refine before accepting</text>
      {segmentation.map((poly, polyIndex) => {
        const pointCount = Math.floor(poly.length / 2);
        const stride = Math.max(1, Math.ceil(pointCount / 12));
        const nodes = [];
        for (let pointIndex = 0; pointIndex < pointCount; pointIndex += stride) {
          const x = poly[pointIndex * 2];
          const y = poly[(pointIndex * 2) + 1];
          nodes.push(
            <circle
              key={`${polyIndex}-${pointIndex}`}
              cx={x * scale.x}
              cy={y * scale.y}
              r="3.5"
              onPointerMove={(event) => {
                if (!dragNode) return;
                event.preventDefault();
                const rect = event.currentTarget.ownerSVGElement.getBoundingClientRect();
                const point = {
                  x: (event.clientX - rect.left) / scale.x,
                  y: (event.clientY - rect.top) / scale.y,
                };
                const nextSegmentation = updateSegmentationPoint(
                  segmentation,
                  dragNode.polyIndex,
                  dragNode.pointIndex,
                  point,
                  imageSize,
                );
                onChange(proposalWithSegmentation(nextSegmentation));
              }}
              onPointerDown={(event) => {
                event.preventDefault();
                event.stopPropagation();
                event.currentTarget.setPointerCapture(event.pointerId);
                setDragNode({ polyIndex, pointIndex });
              }}
              onPointerUp={() => setDragNode(null)}
              onPointerCancel={() => setDragNode(null)}
            />,
          );
        }
        return nodes;
      })}
    </g>
  );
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

function resizeBoxFromHandle(startBbox, handle, dx, dy, width, height) {
  let [x1, y1, w, h] = startBbox;
  let x2 = x1 + w;
  let y2 = y1 + h;
  if (handle.includes('w')) x1 += dx;
  if (handle.includes('e')) x2 += dx;
  if (handle.includes('n')) y1 += dy;
  if (handle.includes('s')) y2 += dy;
  x1 = clamp(x1, 0, width - 1);
  y1 = clamp(y1, 0, height - 1);
  x2 = clamp(x2, x1 + 1, width);
  y2 = clamp(y2, y1 + 1, height);
  return [x1, y1, x2 - x1, y2 - y1].map((value) => Math.round(value));
}

function proposalWithEditedBbox(proposal, bbox, editSource = 'manual_bbox_handles') {
  return {
    ...proposal,
    proposal_id: null,
    bbox,
    edited_bbox: true,
    edit_source: editSource,
  };
}

function transformSegmentationToBbox(segmentation, oldBbox, newBbox, imageSize) {
  if (!segmentation?.length || !oldBbox || oldBbox.length !== 4) return segmentation;
  const [oldX, oldY, oldW, oldH] = oldBbox.map(Number);
  const [newX, newY, newW, newH] = newBbox.map(Number);
  if (!oldW || !oldH) return segmentation;
  const width = imageSize.naturalWidth || imageSize.displayWidth || 1;
  const height = imageSize.naturalHeight || imageSize.displayHeight || 1;
  return segmentation.map((poly) => {
    const nextPoly = [];
    for (let index = 0; index < poly.length - 1; index += 2) {
      const relX = (Number(poly[index]) - oldX) / oldW;
      const relY = (Number(poly[index + 1]) - oldY) / oldH;
      nextPoly.push(Math.round(clamp(newX + (relX * newW), 0, width)));
      nextPoly.push(Math.round(clamp(newY + (relY * newH), 0, height)));
    }
    return nextPoly;
  });
}

function annotationWithEditedBbox(annotation, bbox, imageSize) {
  return {
    ...annotation,
    bbox,
    segmentation: transformSegmentationToBbox(annotation.segmentation || [], annotation.bbox, bbox, imageSize),
    geometry_edit_pending: true,
  };
}

function EditableAcceptedAnnotationBox({ annotation, scale, imageSize, disabled, onChange }) {
  const [drag, setDrag] = useState(null);
  if (disabled || !annotation?.bbox || annotation.bbox.length !== 4 || !onChange) return null;
  const [x, y, w, h] = annotation.bbox;
  const width = imageSize.naturalWidth || imageSize.displayWidth || 1;
  const height = imageSize.naturalHeight || imageSize.displayHeight || 1;
  const handles = [
    ['nw', x, y],
    ['n', x + (w / 2), y],
    ['ne', x + w, y],
    ['e', x + w, y + (h / 2)],
    ['se', x + w, y + h],
    ['s', x + (w / 2), y + h],
    ['sw', x, y + h],
    ['w', x, y + (h / 2)],
  ];

  function moveBox(event, nextDrag = drag) {
    if (!nextDrag) return;
    const dx = (event.clientX - nextDrag.start.clientX) / scale.x;
    const dy = (event.clientY - nextDrag.start.clientY) / scale.y;
    const nextBbox = nextDrag.handle === 'move'
      ? clampBox(
          [nextDrag.start.bbox[0] + dx, nextDrag.start.bbox[1] + dy, nextDrag.start.bbox[2], nextDrag.start.bbox[3]],
          width,
          height,
        ).map((value) => Math.round(value))
      : resizeBoxFromHandle(nextDrag.start.bbox, nextDrag.handle, dx, dy, width, height);
    onChange(annotationWithEditedBbox(annotation, nextBbox, imageSize));
  }

  function startDrag(event, handle) {
    event.preventDefault();
    event.stopPropagation();
    const nextDrag = {
      handle,
      start: {
        clientX: event.clientX,
        clientY: event.clientY,
        bbox: annotation.bbox,
      },
    };
    event.currentTarget.setPointerCapture(event.pointerId);
    setDrag(nextDrag);
  }

  return (
    <g className="accepted-box-edit-layer">
      <rect
        className="proposal-box-move"
        x={x * scale.x}
        y={y * scale.y}
        width={w * scale.x}
        height={h * scale.y}
        onPointerDown={(event) => startDrag(event, 'move')}
        onPointerMove={moveBox}
        onPointerUp={() => setDrag(null)}
        onPointerCancel={() => setDrag(null)}
      />
      {handles.map(([handle, hx, hy]) => (
        <rect
          key={handle}
          className={`proposal-box-handle handle-${handle}`}
          x={(hx * scale.x) - 5}
          y={(hy * scale.y) - 5}
          width="10"
          height="10"
          rx="2"
          onPointerDown={(event) => startDrag(event, handle)}
          onPointerMove={moveBox}
          onPointerUp={() => setDrag(null)}
          onPointerCancel={() => setDrag(null)}
        />
      ))}
      <text x={(x * scale.x) + 8} y={Math.max(18, (y * scale.y) - 10)}>
        Drag accepted bbox. Enter saves edit.
      </text>
    </g>
  );
}

function EditableProposalBox({ proposal, scale, imageSize, disabled, onChange }) {
  const [drag, setDrag] = useState(null);
  if (disabled || !proposal?.bbox || proposal.bbox.length !== 4 || !onChange) return null;
  const [x, y, w, h] = proposal.bbox;
  const width = imageSize.naturalWidth || imageSize.displayWidth || 1;
  const height = imageSize.naturalHeight || imageSize.displayHeight || 1;
  const handles = [
    ['nw', x, y],
    ['n', x + (w / 2), y],
    ['ne', x + w, y],
    ['e', x + w, y + (h / 2)],
    ['se', x + w, y + h],
    ['s', x + (w / 2), y + h],
    ['sw', x, y + h],
    ['w', x, y + (h / 2)],
  ];

  function moveBox(event, nextDrag = drag) {
    if (!nextDrag) return;
    const dx = (event.clientX - nextDrag.start.clientX) / scale.x;
    const dy = (event.clientY - nextDrag.start.clientY) / scale.y;
    const nextBbox = nextDrag.handle === 'move'
      ? clampBox(
          [nextDrag.start.bbox[0] + dx, nextDrag.start.bbox[1] + dy, nextDrag.start.bbox[2], nextDrag.start.bbox[3]],
          width,
          height,
        ).map((value) => Math.round(value))
      : resizeBoxFromHandle(nextDrag.start.bbox, nextDrag.handle, dx, dy, width, height);
    onChange(proposalWithEditedBbox(proposal, nextBbox));
  }

  function startDrag(event, handle) {
    event.preventDefault();
    event.stopPropagation();
    const nextDrag = {
      handle,
      start: {
        clientX: event.clientX,
        clientY: event.clientY,
        bbox: proposal.bbox,
      },
    };
    event.currentTarget.setPointerCapture(event.pointerId);
    setDrag(nextDrag);
  }

  return (
    <g className="proposal-box-edit-layer">
      <rect
        className="proposal-box-move"
        x={x * scale.x}
        y={y * scale.y}
        width={w * scale.x}
        height={h * scale.y}
        onPointerDown={(event) => startDrag(event, 'move')}
        onPointerMove={moveBox}
        onPointerUp={() => setDrag(null)}
        onPointerCancel={() => setDrag(null)}
      />
      {handles.map(([handle, hx, hy]) => (
        <rect
          key={handle}
          className={`proposal-box-handle handle-${handle}`}
          x={(hx * scale.x) - 5}
          y={(hy * scale.y) - 5}
          width="10"
          height="10"
          rx="2"
          onPointerDown={(event) => startDrag(event, handle)}
          onPointerMove={moveBox}
          onPointerUp={() => setDrag(null)}
          onPointerCancel={() => setDrag(null)}
        />
      ))}
      <text x={(x * scale.x) + 8} y={Math.max(18, (y * scale.y) - 10)}>
        Drag box handles. Enter refines mask from edited box.
      </text>
    </g>
  );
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
      <circle cx={cx} cy={cy} r="8" />
      <text x={cx} y={cy + 3} textAnchor="middle">X</text>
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

function annotationClassName(annotation) {
  if (annotation?.category_name) return annotation.category_name;
  return Number(annotation?.category_id) === 2 ? 'lighter' : 'vape';
}

function annotationClassLabel(className) {
  return String(className || 'vape').replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function classColor(className, annotationClasses, annotation = null) {
  return annotation?.category_color
    || annotationClasses?.find((item) => item.name === className)?.color
    || '#19e17a';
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
  annotationClasses = [],
  activeClass = 'vape',
  point,
  promptPoints = [],
  selectedAnnotationId,
  pendingAnnotationEdit,
  navigationPosition,
  metadataReadiness,
  onClickPoint,
  onSelectAnnotation,
  onChangeAcceptedAnnotation,
  onClearProposal,
  onDeleteAnnotation,
  onRejectAiDraft,
  onMoveAiDraft,
  aiDraftEditingEnabled = false,
  proposalEditingEnabled = false,
  onChangeProposal,
}) {
  const [dragState, setDragState] = useState(null);
  const [dragBoxes, setDragBoxes] = useState({});
  const [canvasZoom, setCanvasZoom] = useState(1);
  const shellRef = useRef(null);
  const viewportRef = useRef(null);

  useEffect(() => {
    setCanvasZoom(1);
  }, [image?.filename]);

  function fitZoomForImage(naturalWidth, naturalHeight) {
    const viewport = viewportRef.current;
    if (!viewport || !naturalWidth || !naturalHeight) return 1;
    const fitX = Math.max(0.1, (viewport.clientWidth - 24) / naturalWidth);
    const fitY = Math.max(0.1, (viewport.clientHeight - 24) / naturalHeight);
    return Math.max(0.1, Math.min(1, Number(Math.min(fitX, fitY).toFixed(2))));
  }

  useEffect(() => {
    const shell = shellRef.current;
    const viewport = viewportRef.current;
    if (!shell || !viewport) return undefined;

    function handleWheel(event) {
      if (!event.ctrlKey && !event.metaKey) return;
      const target = event.target;
      if (target?.closest?.('.canvas-zoom-controls input, .canvas-zoom-controls button')) return;
      event.preventDefault();
      event.stopPropagation();
      setCanvasZoom((value) => {
        const nextZoom = nextWheelZoom(value, event);
        zoomViewportAtPointer(viewport, value, nextZoom, event);
        return nextZoom;
      });
    }

    shell.addEventListener('wheel', handleWheel, { passive: false });
    return () => shell.removeEventListener('wheel', handleWheel);
  }, []);

  if (!image) {
    return <div className="empty-canvas">Select a curated positive image.</div>;
  }

  const displayWidth = imageSize.naturalWidth
    ? Math.round(imageSize.naturalWidth * canvasZoom)
    : imageSize.displayWidth;
  const displayHeight = imageSize.naturalHeight
    ? Math.round(imageSize.naturalHeight * canvasZoom)
    : imageSize.displayHeight;
  const scale = imageSize.naturalWidth
    ? { x: displayWidth / imageSize.naturalWidth, y: displayHeight / imageSize.naturalHeight }
    : { x: 1, y: 1 };
  const stageStyle = imageSize.naturalWidth ? { width: `${displayWidth}px` } : undefined;
  const setZoomFromControl = (getNextZoom) => {
    setCanvasZoom((value) => {
      const nextZoom = getNextZoom(value);
      zoomViewportAtCenter(viewportRef.current, value, nextZoom);
      return nextZoom;
    });
  };
  const annotationLegend = Object.values((annotations || []).reduce((acc, ann) => {
    const className = annotationClassName(ann);
    if (!acc[className]) {
      acc[className] = {
        className,
        label: annotationClassLabel(className),
        color: classColor(className, annotationClasses, ann),
        count: 0,
      };
    }
    acc[className].count += 1;
    return acc;
  }, {}));

  return (
    <div className="canvas-shell" ref={shellRef}>
      <button
        type="button"
        className={`canvas-metadata-badge ${metadataReadiness?.ready ? 'ready' : 'missing'}`}
        title={metadataReadiness?.ready
          ? `Metadata complete (${metadataReadiness.filled}/${metadataReadiness.total})`
          : `Metadata incomplete (${metadataReadiness?.filled || 0}/${metadataReadiness?.total || 0})${metadataReadiness?.missing?.length ? `: missing ${metadataReadiness.missing.join(', ')}` : ''}`}
        aria-label={metadataReadiness?.ready ? 'Metadata complete' : 'Metadata incomplete'}
      >
        M
      </button>
      {annotationLegend.length ? (
        <div className="canvas-annotation-legend" aria-label="Accepted annotations on this image">
          <strong>{annotations.length} accepted</strong>
          <div>
            {annotationLegend.map((item) => (
              <span key={item.className} className="canvas-annotation-legend-item">
                <i style={{ '--legend-color': item.color }} />
                {item.label} <b>{item.count}</b>
              </span>
            ))}
          </div>
        </div>
      ) : null}
      <div className="canvas-zoom-controls" aria-label="Annotation image zoom controls">
        <button type="button" onClick={() => setZoomFromControl((value) => Math.max(0.1, value - 0.25))} title="Zoom out">
          <ZoomOut size={15} />
        </button>
        <input
          type="range"
          min="0.1"
          max="4"
          step="0.25"
          value={canvasZoom}
          onChange={(event) => setZoomFromControl(() => Number(event.target.value))}
          aria-label="Annotation image zoom"
        />
        <button type="button" onClick={() => setZoomFromControl((value) => Math.min(4, value + 0.25))} title="Zoom in">
          <ZoomIn size={15} />
        </button>
        <button type="button" onClick={() => setZoomFromControl(() => 1)} title="Reset zoom">
          <RotateCcw size={15} />
        </button>
        {navigationPosition?.total ? (
          <span className="canvas-image-position">
            Image {navigationPosition.current} of {navigationPosition.total}
          </span>
        ) : null}
        <span className="canvas-zoom-readout">{Math.round(canvasZoom * 100)}%</span>
      </div>
      <div
        ref={viewportRef}
        className="canvas-scroll-viewport"
      >
      <div className="canvas-stage" style={stageStyle}>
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
            setCanvasZoom(fitZoomForImage(img.naturalWidth, img.naturalHeight));
          }}
          onClick={(event) => {
            const rect = event.currentTarget.getBoundingClientRect();
            const x = Math.round((event.clientX - rect.left) * (event.currentTarget.naturalWidth / rect.width));
            const y = Math.round((event.clientY - rect.top) * (event.currentTarget.naturalHeight / rect.height));
            onClickPoint({ x, y }, { shiftKey: event.shiftKey });
          }}
        />
        <svg
          className="overlay"
          viewBox={`0 0 ${displayWidth || 1} ${displayHeight || 1}`}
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
          {annotations.map((ann, index) => {
            const className = annotationClassName(ann);
            const displayAnn = pendingAnnotationEdit?.id === ann.id ? pendingAnnotationEdit : ann;
            const isSelected = ann.id === selectedAnnotationId;
            const isEditing = pendingAnnotationEdit?.id === ann.id;
            return (
            <g
              key={ann.id}
              className={[
                'accepted',
                isSelected ? 'selected-ann' : '',
                isEditing ? 'pending-ann-edit' : '',
              ].filter(Boolean).join(' ')}
              style={{ '--annotation-color': classColor(className, annotationClasses, ann) }}
            >
              {(displayAnn.segmentation || []).map((poly, polyIndex) => (
                <polygon key={`${ann.id}-${polyIndex}`} points={polygonPoints(poly, scale)} />
              ))}
              <Box bbox={displayAnn.bbox} scale={scale} className="" label={`${annotationClassLabel(className)} A${index + 1} #${ann.id}`} />
              {displayAnn.bbox?.length === 4 ? (
                <rect
                  className="accepted-hitbox"
                  x={displayAnn.bbox[0] * scale.x}
                  y={displayAnn.bbox[1] * scale.y}
                  width={displayAnn.bbox[2] * scale.x}
                  height={displayAnn.bbox[3] * scale.y}
                  onClick={(event) => {
                    event.stopPropagation();
                    onSelectAnnotation?.(ann.id);
                  }}
                />
              ) : null}
              <EditableAcceptedAnnotationBox
                annotation={displayAnn}
                scale={scale}
                imageSize={imageSize}
                disabled={false}
                onChange={(nextAnnotation) => {
                  onSelectAnnotation?.(ann.id);
                  onChangeAcceptedAnnotation?.(nextAnnotation);
                }}
              />
              <DraftRejectButton
                bbox={displayAnn.bbox}
                scale={scale}
                label={`Delete accepted annotation ${index + 1}`}
                onClick={onDeleteAnnotation ? () => onDeleteAnnotation(ann.id) : null}
              />
            </g>
          );})}
          {proposal ? (
            <g className="proposal" style={{ '--annotation-color': classColor(proposal.category_name || proposal.class_name || activeClass, annotationClasses) }}>
              {(proposal.segmentation || []).map((poly, polyIndex) => (
                <polygon key={`proposal-${polyIndex}`} points={polygonPoints(poly, scale)} />
              ))}
              <Box bbox={proposal.bbox} scale={scale} className="" label={`Proposal: ${annotationClassLabel(proposal.category_name || proposal.class_name || activeClass)}`} />
              <EditableProposalBox
                proposal={proposal}
                scale={scale}
                imageSize={imageSize}
                disabled={!proposalEditingEnabled}
                onChange={onChangeProposal}
              />
              <DraftRejectButton
                bbox={proposal.bbox}
                scale={scale}
                label="Clear current SAM2 proposal"
                onClick={onClearProposal}
              />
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
          {(promptPoints.length ? promptPoints : [point].filter(Boolean)).map((promptPoint, index) => (
            <g className="point" key={`prompt-point-${index}-${promptPoint.x}-${promptPoint.y}`}>
              <circle cx={promptPoint.x * scale.x} cy={promptPoint.y * scale.y} r="7" />
              <line x1={(promptPoint.x * scale.x) - 14} y1={promptPoint.y * scale.y} x2={(promptPoint.x * scale.x) + 14} y2={promptPoint.y * scale.y} />
              <line x1={promptPoint.x * scale.x} y1={(promptPoint.y * scale.y) - 14} x2={promptPoint.x * scale.x} y2={(promptPoint.y * scale.y) + 14} />
            </g>
          ))}
        </svg>
      </div>
      </div>
    </div>
  );
}
