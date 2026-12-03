# UAVape Implementation Change Log

This log summarises major implementation stages for coding handoff, dissertation project-management evidence, and reflection. It records design decisions and pivots rather than every small code edit.

## 3 December 2026 — Public documentation aligned with completed research

- Replaced the early-stage README framing with the dataset-engine contributions, final dataset counts, detector benchmark, source ablations and correctly separated validation/test scores.
- Linked the separate research/model-evidence and cleaner-prototype repositories.
- Corrected the ML README's obsolete single-class/tiny-dataset status while preserving the smoke test as development tooling.
- Marked the earlier project-status log as historical rather than presenting its old counts and future-work statements as current.
- Documented reproduction, capture-domain and prototype limitations. Documentation-only change; training and application runtime were not rerun.

## Stage 0: Dataset Pipeline Foundations

The first stage established the Python-first dataset construction pipeline:

- scraping and ingest workflows for web and manually collected images
- review, curated, and rejected image flow
- deduplication using source URL, MD5, and perceptual hash checks
- failure-mode metadata schema for image context and annotation state
- COCO master annotation format in `data/annotations/coco_master.json`
- YOLO export path from COCO, with COCO `category_id = 1` mapped later to YOLO `class_id = 0`
- audit, manifest, dataset report, split, and conversion scripts

This gave UAVape a reproducible data engine before the interactive tools were rebuilt.

## Stage 1: React/FastAPI Annotation MVP

The Streamlit annotation prototype proved the SAM-assisted workflow, but click interaction and canvas-style annotation were too slow and glitchy for practical use. Stage 1 replaced only the interactive SAM 2 annotation UI with a React/FastAPI app while preserving the existing Python pipeline.

Completed work:

- FastAPI backend wrapping existing image, COCO, metadata, and SAM 2 pipeline logic
- React frontend with annotated and unannotated curated-positive image pools
- fast canvas-based click marker for one-object-at-a-time SAM 2 prompting
- SAM 2 proposal endpoint using the existing subprocess worker
- persistent accepted annotation overlays plus a separate current proposal overlay
- accept as new annotation, delete annotation, and explicit replace annotation flows
- support for multiple accepted COCO annotations on the same image
- timestamped COCO backups before annotation writes
- audit and YOLO conversion commands verified to run after the MVP

The key correction was separating temporary prompts/proposals from accepted COCO annotations. Accepted annotations now persist visually and structurally, while the current red point and SAM 2 proposal remain temporary until accepted.

## Stage 2A/B: Metadata Editing And Coverage

Stage 2A/B expanded the React/FastAPI app beyond annotation into failure-mode metadata management.

Completed work:

- selected-image metadata editor in the React app
- backend metadata save endpoint using the existing metadata file as source of truth
- enum validation using `config/settings.yaml` where available, with explicit app enums where needed
- metadata coverage dashboard
- per-field coverage percentages
- unknown-value counts
- value distributions
- curated-positive coverage view to support annotation and dissertation analysis

This makes failure-mode metadata visible as a managed dataset quality layer, not just passive JSONL state.

## Stage 2C: Batch Metadata Editing

Batch metadata editing has been added in the current working tree and should be validated before the next checkpoint.

Completed work:

- explicit selection modes: empty state, single-image annotation mode, and multi-image batch mode
- thumbnail previews in the image list
- larger batch preview grid for selected images
- metadata badges on batch previews
- apply metadata to selected images or the current filtered image set
- confirmation step before applying changes
- overwrite disabled by default

This addresses the scale problem of tagging surface, lighting, occlusion, clutter, condition, viewpoint, and motion blur one image at a time.

## Stage 2D: Review And Curation

Stage 2D brings the existing review/curation workflow into the React/FastAPI app while preserving the Python pipeline and folder model.

Completed work:

- Review tab for images in `data/images/review/`
- thumbnail grid and larger selected-image preview
- approve as `positive`, `negative`, or `hard_negative`
- reject to `data/images/rejected/`
- metadata updates for curation stage, image category, object class, label status, vape flags, and local path
- curation log entries matching the existing pipeline pattern

This keeps image triage in the faster React interface without changing annotation storage or COCO behavior.

## Stage 2E: Audit And Export Panel

Stage 2E adds a React/FastAPI panel for running existing dataset validation and export scripts.

Completed work:

- annotation audit action wrapping `scripts/audit_annotations.py`
- COCO to YOLO export action wrapping `scripts/convert_coco_to_yolo.py`
- manifest generation action wrapping `scripts/generate_manifest.py`
- dataset report action shown as unavailable when the report script is missing
- UI display for command status, return code, stdout, stderr, duration, and last-run timestamp
- visible reminder that YOLO export may output `0` labels/boxes until the split/export workflow is finalised

The panel intentionally wraps existing scripts rather than changing annotation, split, scraper, SAM, or training logic.

## Stage 2F: Image Collection MVP

Stage 2F brings the scraper/ingest loop into the React/FastAPI interface while preserving the existing Python data pipeline.

Completed work:

- Collect tab for small manual scrape runs
- current Bing backend display
- category selector for positive, negative, and hard negative images
- run-only editable query list loaded from `config/queries.yaml`
- query suggestions using the existing query assistant with rule-based fallback
- scrape to timestamped staging folders without writing final metadata
- ingest from staging through `ingest_images(..., return_details=True)`
- accepted images enter the Review queue
- summary counts for downloaded, failed, duplicates, corrupt/low-resolution, weak-signal warnings, and accepted images

Deferred from this stage:

- duplicate visual override and force-ingest review
- background jobs or live progress streaming
- saving query edits back to config

## SAM 3 Status

SAM 3 integration is preserved for future text-prompt-assisted proposals. It is intended for prompts such as "vape" or "discarded vape" that may generate candidate masks automatically.

Current status:

- SAM 3 branch/integration work exists in the project history
- code should be preserved, not removed
- activation is blocked by Hugging Face/Meta gated model access
- SAM 2 remains the current working annotation assistant

## GroundingDINO + SAM2 Draft Proposals

GroundingDINO + SAM2 draft proposals have been added as the current text-prompt proposal path while SAM 3 remains gated. See [docs/AI_DRAFT_PROPOSALS.md](docs/AI_DRAFT_PROPOSALS.md) for the operational details.

Completed work:

- isolated GroundingDINO runner using the Hugging Face Transformers backend
- DINO configuration in `config/settings.yaml`
- current positive prompt `vape`
- current thresholds: `box_threshold = 0.10`, `text_threshold = 0.10`, `min_score = 0.15`
- `max_boxes_per_image = 0`, meaning every above-threshold DINO box is sent to SAM2
- DINO generation restricted to curated positive images
- SAM2 box-prompt refinement of DINO boxes into draft masks
- proposal log at `data/annotations/grounded_sam2_proposals.jsonl`
- UI panel showing DINO status, prompt plan, active drafts, raw DINO details, and clear-all-drafts action
- raw DINO boxes displayed separately from SAM2 draft masks on the annotation canvas

Key design decision:

- The workflow creates reviewable drafts only. COCO is written only after manual Accept. Rejecting or clearing drafts does not change COCO.

Known operational note:

- FastAPI must be restarted after changing DINO config. If behavior looks stale, check `/api/ai-proposals/config` before debugging DINO itself.

## Current Known TODOs

- Inspect public litter datasets from the UAV litter review before any transfer-learning, augmentation, or benchmark use.
- Use the new unsplit YOLO annotation pool export for current accepted COCO annotations; defer train/val/test splits to the later ML workflow.
- Add a tiny YOLO smoke-test scaffold under `experiments/ml/` to verify COCO -> YOLO pool -> split -> train -> predict plumbing. The smoke test is not a real accuracy experiment; the first run completed on 12 images / 19 boxes and produced 0 detections on the tiny test split.
- Document the future detection-to-tasking layer: convert vape detections into map points, heatmaps, evidence crops, cleanup statuses, and task lists for human cleanup teams or future robots.
- Validate and checkpoint Stage 2C batch metadata editing.
- Stage 2F: add scraper/ingest panel after metadata, curation, and audit workflows are stable.
- Later: YOLO training and evaluation.
- Later: video/temporal consolidation for related frames or future drone/field footage.

## Public Dataset Inspection Scaffold

Added a separate scaffold for inspecting the nine major public litter/waste datasets discussed in the UAV litter review:

- TrashNet
- TACO
- MJU-Waste
- PlastOPol
- ZeroWaste
- UAV-BD
- UAVVaste
- HAIDA
- SODA

This scaffold is for dataset structure inspection, not training. It records source links, reported counts/classes, likely annotation formats, usefulness buckets, and future adapter placeholders. Full external datasets are ignored by Git under `external_datasets/datasets/`.

The dissertation value is to document fragmentation across viewpoint, taxonomy, annotation type, and dataset format, then position UAVape as a standardised COCO-native, failure-mode-aware dataset construction pipeline for vape-specific hazardous micro-litter.

## Dissertation Relevance

This change log supports project management and reflective dissertation evidence. It records the iterative pivot from a Streamlit proof of concept to a React/FastAPI annotation tool, while keeping the Python data pipeline stable. That pivot is part of the design-engineering contribution: UAVape is not only a dataset, but an annotation and dataset-construction infrastructure for hazardous vape micro-litter detection.
