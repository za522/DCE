# UAVape Dataset Engine UI/Product Spec

## Product Name

UAVape Dataset Engine

## Purpose

UAVape Dataset Engine is a purpose-built interface for constructing a disposable vape litter detection dataset. It supports the full dataset workflow from web image collection through review, failure-mode metadata labelling, SAM-assisted COCO annotation, audit, and YOLO-ready export.

## Top-Level Pipeline

Abstract flow:

Collect -> Review -> Annotate -> Audit / Export -> YOLO-ready dataset

Detailed flow:

Search/query prompts -> scrape to staging -> ingest + validate -> deduplicate -> accepted images enter Review -> approve positive/negative/hard_negative or reject -> add failure-mode metadata -> SAM 2 proposal -> accept COCO annotation -> audit COCO -> export YOLO labels/dataset.yaml -> train/evaluate YOLO later.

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

## Future Stages

- Dataset split workflow for train/val/test.
- YOLO export validation after split workflow is finalised.
- YOLO training/evaluation panel or script wrapper.
- SAM 3 text-prompt proposal workflow once gated access is approved.
- Video/temporal consolidation for future UAV footage workflows.

## Dissertation Relevance

This UI documents the design-engineering contribution of UAVape: an iterative dataset construction engine for hazardous vape micro-litter. The product direction records the pivot from a Streamlit proof-of-concept to a React/FastAPI workflow, emphasising practical annotation throughput, metadata-rich failure-mode analysis, and auditable dataset generation.
