# Full-Resolution Annotation And Export Refactor Plan

## Purpose

UAVape currently makes annotation fast by resizing uploaded/scraped working images before they enter Review and Annotate. That is useful for UI speed, but it risks losing small-object detail before the dataset reaches YOLO. The refactor goal is to preserve the original image as the source of truth, use smaller previews only for interaction speed, and keep every annotation mapped back to original image coordinates.

## Current Behaviour

- `config/settings.yaml` sets `target_size: 640`, so uploaded and scraped working images are resized to 640px on the longest edge.
- `ingest.preserve_original: true` now stores full-resolution copies in `data/images/originals/`.
- The frontend annotation canvas is capped at about `900px` wide through `.canvas-stage { max-width: min(100%, 900px); }`, with image height capped at `72vh`.
- COCO annotations are currently created against the resized working image, not always against the original image.
- YOLO export therefore inherits the working-image coordinate space unless explicitly changed.

## Target Architecture

The dataset engine should separate three image roles:

| Role | Purpose | Annotation source of truth |
|---|---|---|
| Original image | Preserved dataset evidence and final coordinate space | Yes |
| Preview image | Fast browser display and annotation interaction | No |
| Thumbnail | Lists, cards, review grids | No |

Final rule: previews can be small, but COCO boxes, masks and polygons should be stored in original-image coordinates.

## Coordinate Mapping Model

For every displayed image, the frontend should know:

- `original_width`, `original_height`
- rendered preview rectangle from `getBoundingClientRect()`
- natural preview dimensions
- any display offset caused by `object-fit: contain`

Mapping preview clicks to original coordinates:

```text
preview_x = click_x - rendered_image_left
preview_y = click_y - rendered_image_top

original_x = preview_x * (original_width / rendered_image_width)
original_y = preview_y * (original_height / rendered_image_height)
```

The same mapping applies to:

- SAM2 click points
- bounding boxes
- polygon nodes
- mask contours
- DINO/SAM2 draft boxes

Reverse mapping is used only for display:

```text
display_x = original_x * (rendered_image_width / original_width)
display_y = original_y * (rendered_image_height / original_height)
```

## Main Accuracy Risks

This mapping is mathematically simple, but it is only reliable if these edge cases are controlled:

- **EXIF rotation:** phone images may store rotation metadata. The backend must normalise rotation once before width/height are recorded.
- **Letterboxing:** if the preview uses `object-fit: contain`, click coordinates must subtract the visible image offset, not the whole canvas offset.
- **Cropping:** preview display must never use `object-fit: cover` for annotation.
- **Rounding:** store floats internally where possible, round only when COCO/export requires it.
- **Masks:** raster masks need careful scaling or contour extraction so polygons do not shift.
- **Model resize:** SAM2/DINO may resize internally; their outputs must be mapped from model input space back to original space.
- **Legacy annotations:** old annotations made on 640px resized images need either migration or a legacy coordinate-space flag.

## Implementation Stages

### 1. Data Model And Storage

- Keep full-resolution originals for every upload, scrape and video frame.
- Store `original_path`, `original_width`, `original_height`, `working_path`, `preview_path`, and `thumbnail_path`.
- Stop treating the resized working image as the annotation source of truth.
- Add a migration script to backfill original metadata where originals already exist.

### 2. Image Serving

- Add backend endpoints for:
  - original image
  - preview image, e.g. 900px or 1280px max edge
  - thumbnail image
- Generate previews lazily or at ingest time.
- Keep frontend lists on thumbnails, not originals.

### 3. Frontend Coordinate Utility

- Add a shared utility for:
  - `previewToOriginalPoint`
  - `originalToPreviewPoint`
  - `previewToOriginalBox`
  - `originalToPreviewBox`
  - polygon point arrays
- Use this utility everywhere instead of ad hoc coordinate math inside components.

### 4. Manual Annotation

- Store all accepted boxes/polygons/masks in original coordinates.
- Render existing annotations by mapping original coordinates to preview coordinates.
- Keep the user-facing interaction identical: click, Enter, Delete, polygon edit.

### 5. SAM2 Mode

- For speed, SAM2 can still run on a resized model input.
- Backend must return:
  - model input width/height
  - original width/height
  - mapped original-space mask/polygon/box
- Frontend displays the returned original-space annotation by mapping it back to preview space.

### 6. DINO + SAM2 AI Mode

- DINO boxes and SAM2 draft masks should be normalised into original coordinates before storage.
- Raw DINO boxes and blue SAM2 masks can still be displayed separately.
- Draft accept/reject logging remains unchanged.

### 7. COCO Source Of Truth

- COCO `images.width` and `images.height` should match the original image dimensions.
- COCO `bbox` and `segmentation` should be original-coordinate annotations.
- Audit should check every box/polygon point is inside original image bounds.

### 8. YOLO Export

YOLO export should become a controlled export choice:

| Export mode | Use case |
|---|---|
| Original size | Archival / maximum detail |
| 640 | fast smoke tests and lightweight baseline |
| 960 or 1280 | small-object UAV experiments |
| Tiled export | high-resolution UAV frames where vapes are tiny |

When export resizes images, labels must be scaled with the same transform. The export manifest should record source original path, exported width/height, and export mode.

### 9. Testing

Required checks before trusting the refactor:

- Click known points on a test image and verify original-coordinate mapping.
- Draw a box on preview and verify it overlays correctly on the original.
- Edit polygon nodes and verify no offset after save/reload.
- Run SAM2 on a preview and verify returned mask aligns with original.
- Export YOLO at 640 and 1280 and verify labels remain in bounds.
- Test phone images with EXIF rotation.
- Test tall, wide and square images.

### 10. Migration Strategy

Existing annotations may have been created on resized 640px images. Do not silently reinterpret them as original-size annotations.

Use one of two safe paths:

- If original and resized dimensions are known and no crop occurred, scale existing annotations back to original coordinates.
- If not enough metadata exists, mark old annotations as `legacy_resized_space` and leave them unchanged until manually reviewed.

## UI Copy

Suggested short UI note:

> Original image preserved. Preview shown for speed. Annotations are stored against original image coordinates.

## Recommendation

Implement this as a dedicated branch/checkpoint. It touches ingestion, image serving, annotation coordinates, SAM2/DINO outputs, COCO storage and YOLO export, so it should be tested as one deliberate refactor rather than patched casually during annotation work.

