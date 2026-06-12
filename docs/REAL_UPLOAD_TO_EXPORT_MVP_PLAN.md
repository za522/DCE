# Real Upload To YOLO Export MVP Plan

## Goal

Build the next practical UAVape flow for real collected data: upload photos or videos, curate images, trigger metadata suggestions without blocking annotation, preserve source/batch identity, and export source-aware YOLO pools for later ablation experiments.

## Core Flow

```text
Upload photos/videos
-> Review: positive, hard negative, or reject
-> Positive images move to annotation
-> VLM metadata runs in background
-> Human annotates and reviews metadata
-> Export builds source-aware YOLO pools
-> LLM batch summary runs once after batch completion
```

## Design Rules

- Review decides what type of image it is.
- Annotation draws the object and reviews final metadata.
- VLM metadata is non-blocking and runs per positive image only.
- LLM batch summaries run only after a whole batch is completed.
- Export preserves dataset provenance for ablation studies.
- Full-resolution original-coordinate annotation is a later refactor, not part of this MVP.

## Phase 1: Upload UX Cleanup

### Photos

- Upload photos into Review.
- Preserve upload batch identity.
- Show upload progress under the photo upload box.
- Show result separately from video extraction.

### Videos

- Upload video into a separate video box.
- Preview the video before extraction.
- Extract frames into Review.
- Controls:
  - `Frame interval`: samples every N seconds.
  - `Max frames to keep`: caps workload.
  - `Skip near-identical frames`: optional, off by default.
  - `Similarity threshold`: only active when near-identical skipping is on.

Reason: vape scenes may contain useful small angle changes, so near-duplicate skipping should not silently remove them.

## Phase 2: Batch And Source Tracking

Every uploaded item should retain:

| Field | Purpose |
|---|---|
| `source_type` | broad source family, e.g. ground capture, web, synthetic, external |
| `upload_source_type` | uploaded photo or uploaded video frame |
| `batch_id` | source batch for export and reporting |
| `upload_batch_id` | upload-specific batch key |
| `parent_video_id` / `video_id` | links extracted frames to source video |
| extraction settings | frame interval, max frames, duplicate-skip status |

This allows later export pools such as uploaded-only, scraped-only, synthetic-only, external-only, or combined.

## Phase 3: Review Trigger Logic

Review actions:

| Review decision | Result |
|---|---|
| Positive | Move to annotation and queue VLM metadata in background |
| Hard negative | Keep for YOLO export with empty label file |
| Reject | Log and exclude from training export |

The user should not have to approve metadata in Review. Review only triggers the metadata job.

## Phase 4: VLM Metadata

VLM runs once per positive image. This does not create extra token waste compared with the old approach because the system still makes one vision call per image that needs metadata.

Per-image VLM output:

- surface
- lighting
- background clutter
- condition
- viewpoint
- occlusion
- motion blur
- short scene description
- optional controlled DINO prompt recommendation

Metadata suggestions should appear in Annotate when ready. The user can annotate immediately even if metadata is queued or running.

## Phase 5: LLM Batch Summary

The LLM batch summary is not a per-image call. It should aggregate completed VLM outputs for a batch and run once.

Run condition:

- only after all images in a batch are reviewed;
- preferably after positives are annotated and metadata is saved;
- triggered from Audit / Export by a button, not automatically every time.

Summary should report:

- number of images in the batch;
- source type and capture type;
- scene/surface distribution;
- lighting and blur distribution;
- repeated scenes;
- visible vape colour/shape diversity where available;
- likely dataset bias;
- readiness for export.

## Phase 6: Stable Review And Annotation Frames

Review and Annotate must not move action buttons when image dimensions change.

UI requirement:

- image preview area has a stable fixed/clamped height;
- portrait and landscape images fit inside the same frame using `object-fit: contain`;
- action buttons stay in the same screen position across images.

Reason: rapid curation and annotation should allow repeated clicks without cursor chasing.

## Phase 7: Source-Aware Export

Audit / Export should become source-aware.

Export options:

| Export pool | Purpose |
|---|---|
| Uploaded real only | field/staged data experiment |
| Scraped real only | web data experiment |
| Hard negatives only | false-positive stress training |
| Synthetic promoted only | synthetic-only smoke test |
| External vape only | external transfer/pretraining experiment |
| Custom combined pool | main ablation experiments |

Each export should include:

- YOLO images;
- YOLO labels;
- manifest with source type and batch ID;
- metadata coverage;
- optional batch summary.

## Phase 8: Later Refactors

Do later, after the MVP works:

- full-resolution original-coordinate annotations;
- tiled export for high-resolution UAV frames;
- SAM2 accepted-mask cutouts feeding synthetic generation;
- hardware/latency export path for UAV-ready deployment.

