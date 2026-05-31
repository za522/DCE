# UAVape Dataset Engine UI/Product Spec

## Product Name

UAVape Dataset Engine

## Purpose

UAVape Dataset Engine is a purpose-built interface for constructing a disposable vape litter detection dataset. It supports the coded dataset workflow from web image collection through review, failure-mode metadata labelling, SAM-assisted COCO annotation, audit, and YOLO-ready export.

UAVape is not a physical cleaning robot. It is upstream perception and decision-support infrastructure for hazardous vape litter detection. The future product direction is to connect trained detections to cleanup mapping and tasking outputs.

## Top-Level Pipeline

Abstract flow:

Collect -> Review -> Annotate -> Audit / Export -> YOLO-ready dataset -> train/evaluate detector -> future cleanup mapping/tasking

Detailed flow:

Search/query prompts -> scrape to staging -> ingest + validate -> deduplicate -> accepted images enter Review -> approve positive/negative/hard_negative or reject -> add failure-mode metadata -> SAM 2 point/box proposal or GroundingDINO + SAM2 draft proposal -> human accept COCO annotation -> audit COCO -> export YOLO labels/dataset.yaml -> train/evaluate YOLO later -> convert detections into map points, heatmaps, evidence crops, and cleanup tasks.

## Tab Order

1. Home / Pipeline
   - Explains the pipeline and current dataset status.
   - Makes the app legible as an end-to-end dataset construction engine, not just an annotation tool.
   - Shows stage-level counts, dataset composition ratios, and collect-to-review continuity.

2. 1 Collect
   - Runs scraper + ingest for small controlled image collection runs.
   - Scrapes to staging first, then uses existing ingest validation/deduplication to move accepted candidates into Review.
   - Shows duplicate rules, duplicate review, and force-ingest override for false-positive duplicate skips.

3. 2 Review
   - Displays images in `data/images/review/`.
   - Supports approve as positive, negative, hard_negative, or reject.
   - Preserves existing folder and metadata logic.

4. 3 Annotate
   - Displays curated positive images split into annotated/unannotated groups.
   - Supports one current point, one SAM 2 proposal, and many accepted COCO annotations per image.
   - Supports GroundingDINO + SAM2 AI draft proposals for curated positive images.
   - Shows raw DINO boxes separately from SAM2 draft masks for debugging and review.
   - Accept appends a new COCO annotation by default; replace only happens explicitly.
   - Supports failure-mode metadata editing and batch metadata workflows.

5. 4 Audit / Export
   - Wraps existing scripts for annotation audit, duplicate audit, YOLO export, manifest generation, and dataset report generation when available.
   - Duplicate audit is report-only and never deletes or merges images automatically.

## Key UI Components

- Pipeline overview: compact flow showing collection, curation, annotation, and export stages.
- Live pipeline counts: stage-level status across Collect, Review, Annotate, and Audit / Export.
- Dataset composition panel: positive, hard_negative, and clean negative balance against the recommended ratio.
- Image collection panel: query editing, scraper run, ingest summary, duplicate review/force ingest.
- Curation panel: review queue, large preview, curation action buttons, read-only system metadata.
- Annotation canvas: accepted overlays, current proposal overlay, current point marker.
- AI draft proposal panel: DINO prompt/status controls, raw DINO detail view, draft queue, accept/reject/clear actions.
- Annotation panel: SAM 2 controls, accept/delete/replace, next-action controls after accept.
- Metadata panels: read-only system metadata and editable failure-mode metadata.
- Coverage dashboard: field-level metadata coverage and unknown counts.
- Audit/export panel: report-only script wrappers with stdout/stderr and result status.
- Annotated dataset grid: thumbnail inventory of images with accepted COCO annotations.

## Visual Style Principles

- Quiet, utilitarian, research-tool style.
- Pipeline stages should be visually clear and ordered.
- Use compact cards for repeated items and framed tools, not decorative page sections.
- Preserve dense but readable information layouts for repeated dataset work.
- Prefer thumbnails/display images for preview and batch decisions.
- Keep risky actions explicit and reversible where possible.

## Known UX TODOs

- Add better progress feedback for long-running scrape runs if synchronous requests become too limiting.
- Add duplicate visual override history/filtering for large scrape runs.
- Add dataset split management before relying on YOLO export counts.
- Improve annotation queue navigation once annotation volume grows.
- Add richer report summaries once dataset report generation is implemented.

## AI Draft Proposal UX

The Annotate tab includes a GroundingDINO + SAM2 draft proposal lane. It is intentionally human-in-the-loop:

- DINO proposes boxes from the configured text prompt.
- SAM2 turns above-threshold DINO boxes into draft masks.
- Pink/grey boxes show raw DINO proposals.
- Blue masks show SAM2 drafts.
- COCO is unchanged until the user accepts a draft.
- Clearing drafts rejects proposal records for the selected image without touching COCO.
- Hard negatives and clean negatives stay unannotated so later YOLO experiments can use them for false-positive learning and testing.

Current operational details are maintained in [AI_DRAFT_PROPOSALS.md](AI_DRAFT_PROPOSALS.md).

## Future Stages

- Dataset split workflow for train/val/test.
- YOLO export validation after split workflow is finalised.
- YOLO training/evaluation panel or script wrapper.
- Detection-to-tasking / cleanup-mapping layer.
- SAM 3 text-prompt proposal workflow once gated access is approved.
- Video/temporal consolidation for future UAV footage workflows.

## Future Detection-To-Tasking Layer

This layer is not implemented yet. It is the conceptual bridge between object detection and real-world cleanup action.

Planned capabilities:

- point map of detected vape locations
- heatmap of vape litter density
- evidence image/crop per detection
- confidence score
- hazard status
- cleanup status: `uncollected`, `assigned`, `collected`, `verified`
- task list for cleaners
- optional route planning later
- exportable map/task outputs for councils, facilities teams, cleaners, environmental monitoring companies, or future robotic cleanup systems

Companies such as Ellipsis Earth demonstrate the value of ML/image-based litter mapping for environmental audits and targeted interventions. UAVape should remain focused on disposable vape litter as hazardous micro-e-waste and on the dataset, detection, and tasking pipeline needed for that specific object class.

## Dissertation Relevance

This UI documents the design-engineering contribution of UAVape: an iterative dataset construction engine for hazardous vape micro-litter. The product direction records the pivot from a Streamlit proof-of-concept to a React/FastAPI workflow, emphasising practical annotation throughput, metadata-rich failure-mode analysis, auditable dataset generation, and a future path from detections to cleanup decision support.
