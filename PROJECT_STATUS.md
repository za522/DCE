# UAVape Project Status and Historical Implementation Log

This document separates the completed study status from the preserved earlier implementation log. Use the README and linked final evidence for current project scope. For the UI/product structure, see [docs/UI_PRODUCT_SPEC.md](docs/UI_PRODUCT_SPEC.md). For the concise aggregate implementation record, see [CHANGELOG.md](CHANGELOG.md).

## Completed study status — 3 December 2026

The dataset engine supported a completed two-class detector study: 1,204 real images, 2,040 boxes, a 16-configuration model benchmark, eight source-ablation recipes and a held-out test. The selected YOLO26s@1280 combined recipe achieved vape AP50 0.882 and AP50–95 0.685 on 184 test images. A separate cleaner workflow prototype was implemented and evaluated through walkthroughs; live UAV/municipal integration remains future work.

Read the [current README](README.md), [updated ML notes](experiments/ml/README.md), [final research evidence](https://github.com/za522/UAVape) and [cleanup prototype](https://github.com/za522/Cleaner-Workflow-UI) for the completed scope. The source utilities retained here include earlier single-class work and do not alone reproduce the final two-class study.

## Historical implementation snapshot

**The remainder is preserved development history.** Its “current” counts, blockers, tiny-dataset statements, planned detector experiments and unimplemented cleanup-layer descriptions refer to an earlier stage. They are not the final dataset inventory, present study status or a fresh verification of the app. Use the linked final evidence above for results.

### Project state at the earlier checkpoint

UAVape is upstream perception and decision-support infrastructure for hazardous disposable vape litter detection. It is not a physical cleaning robot.

The coded system is currently a semi-automated dataset construction engine for disposable vape litter detection. The core dataset pipeline remains Python-first:

`scrape / ingest images -> deduplicate / audit -> curate approve/reject -> add failure-mode metadata -> SAM-assisted annotation -> COCO master annotations -> dataset audit/report -> YOLO export -> later YOLO training/evaluation`

The full project scope has three layers:

1. Build a vape-specific dataset engine
   - scrape/collect images
   - curate positives, negatives, and hard negatives
   - add failure-mode metadata
   - create SAM-assisted COCO annotations
   - export YOLO-ready data

2. Train/evaluate object detectors
   - YOLO11n/s baselines
   - precision, recall, F1, mAP@50, and mAP@50:95
   - false-positive and false-negative analysis
   - failure-mode breakdowns by metadata
   - optional transfer learning from UAVVaste/SODA after dataset inspection

3. Convert detections into operational cleanup intelligence
   - object detections become map points
   - repeated detections can be consolidated
   - map points can create vape-litter heatmaps
   - cleanup teams can prioritise routes or interventions
   - future robots could consume the same map/task outputs

Current coded focus is the dataset engine and ML scaffold. YOLO training/evaluation is being prepared under `experiments/ml/`. Cleanup mapping/tasking is documented as a future layer and is not implemented yet.

Current approximate dataset state:

- Review queue: 4 images
- Curated images: 216 images
- Rejected images: 544 images
- Curated positives visible in the React/FastAPI annotation app: 86
- Annotated positives from COCO: 6 before the latest manual annotation session; this may increase as annotations are accepted
- Unannotated positives from COCO: 80 before the latest manual annotation session
- COCO master: `data/annotations/coco_master.json`
- Active metadata: `data/metadata/download_log.jsonl`

## Completed Stage 1: React/FastAPI Annotation MVP

Stage 1 replaces only the slow interactive Streamlit SAM 2 annotation workflow with a purpose-built React/FastAPI interface. The existing Python pipeline remains the data engine.

Completed backend:

- `backend/main.py`
- `backend/services/image_service.py`
- `backend/services/coco_service.py`
- `backend/services/metadata_service.py`
- `backend/services/sam_service.py`
- API endpoints for status, curated-positive image pools, image serving, annotations, SAM 2 proposals, accept, delete, replace, metadata read, and audit/export wrappers

Completed frontend:

- `frontend/` Vite React app
- Annotated/unannotated image split
- Fast image canvas with instant client-side point marker
- Persistent accepted annotation overlays
- Current SAM 2 proposal overlay
- Accept as new annotation
- Delete selected annotation
- Replace selected annotation
- Read-only selected-image metadata panel

Manual Stage 1 verification accepted:

- Selecting an unannotated image works
- Clicking a vape is smooth
- SAM 2 proposal generation works
- Accept appends a new COCO annotation
- Image moves from unannotated to annotated
- Adding a second annotation to the same image works
- Both accepted overlays remain visible
- Deleting one annotation leaves the other visible
- Replacing an annotation keeps counts correct

## Completed Stage 2A-2F: Dataset Management MVP

Stage 2A and 2B added single-image failure-mode metadata editing and a dataset metadata coverage dashboard.

Stage 2C added batch metadata editing:

- explicit selection modes: 0 selected = empty/help, 1 selected = single-image annotation, 2+ selected = batch preview/metadata mode
- apply one failure-mode field/value to selected images
- apply one failure-mode field/value to all currently filtered images
- thumbnail previews in the image list
- larger centre-panel batch preview grid with filenames and metadata badges
- selected/filtered thumbnail preview before applying
- confirmation modal before any batch metadata write
- preview affected image count before applying
- default behavior skips existing non-unknown values
- explicit overwrite toggle allows replacing existing non-unknown values
- backend validates values against `config/settings.yaml` where available, with explicit app enums for `lighting`, `occlusion`, and `viewpoint`

Stage 2D added React/FastAPI review curation:

- Review tab listing images from `data/images/review/`
- selected review image preview with thumbnails
- approve as `positive`, `negative`, or `hard_negative`
- reject image to `data/images/rejected/`
- file movement through the existing review, curated, and rejected folder model
- metadata updates for `curation_stage`, `image_category`, `object_class`, `has_vape`, `label_status`, `annotation_type`, `num_vapes`, and `local_path`
- curation log entries in `data/metadata/curation_log.jsonl`
- Streamlit remains available as fallback/reference

Stage 2E added an Audit / Export panel:

- annotation audit button wrapping `scripts/audit_annotations.py`
- COCO to YOLO export button wrapping `scripts/export_coco_to_yolo_pool.py`
- manifest generation button wrapping `scripts/generate_manifest.py`
- dataset report action shown as unavailable when `scripts/generate_dataset_report.py` is missing
- command status, return code, stdout, stderr, duration, and timestamps in the React UI
- persistent note that split-based YOLO export is deferred and the app creates an unsplit YOLO-ready annotation pool

Stage 2F added the image collection MVP:

- Collect tab in the React/FastAPI app
- query groups loaded from `config/queries.yaml`
- run-only query editing without overwriting config
- rule-based/LLM-backed query suggestions as optional suggestions only
- synchronous small scrape runs using the existing Bing scraper
- scraper writes candidates to timestamped staging folders and does not write final metadata
- ingest uses the existing `ingest_images(..., return_details=True)` pipeline
- accepted images enter `data/images/review/`
- run summaries include downloaded, failed, duplicate, corrupt/low-resolution, weak-signal, and accepted-into-review counts
- scrape run summaries are written to `data/metadata/scrape_runs.jsonl`

Stage 2F.1 added duplicate review and force-ingest override:

- skipped duplicates are shown with candidate and matched thumbnails
- duplicate details include matched stage, matched filename, duplicate rule, source URL, matched image ID, and pHash distance when available
- source URL, MD5, pHash, and filename collision remain automatic duplicate-skip rules
- weak-signal-only matches remain warning-only
- force ingest bypasses duplicate rejection only, still validates the candidate, sends it to Review, and records duplicate override metadata

UI/product polish added:

- visible app name changed to `UAVape Dataset Engine`
- top navigation follows pipeline order: Home / Pipeline, Collect, Review, Annotate, Audit / Export
- Home / Pipeline overview explains the abstract and detailed dataset construction workflow
- Audit / Export includes report-only duplicate image audit through `scripts/check_duplicates.py`

## Completed AI Draft Proposal Workflow: GroundingDINO + SAM2

GroundingDINO + SAM2 draft proposals are now integrated into the Annotate workflow as a human-reviewed annotation accelerator. The full operational note lives in [docs/AI_DRAFT_PROPOSALS.md](docs/AI_DRAFT_PROPOSALS.md).

Current behavior:

- GroundingDINO runs only on curated positive images.
- Positive prompt is currently `vape`.
- DINO proposes raw candidate boxes.
- SAM2 converts above-threshold DINO boxes into draft masks.
- Raw DINO boxes are shown separately from SAM2 draft masks in the UI.
- Pink/grey overlays are raw DINO boxes; blue overlays are SAM2 drafts.
- COCO is not changed when proposals are generated.
- COCO is changed only when the user manually accepts a positive-image draft.
- Clear all drafts rejects proposal records for the selected image without changing COCO.
- Hard negatives and clean negatives stay unannotated for YOLO false-positive learning and later evaluation.

Current `config/settings.yaml` values:

- `ai_proposals.positive_prompts`: `["vape"]`
- `ai_proposals.min_score`: `0.15`
- `ai_proposals.box_threshold`: `0.10`
- `ai_proposals.text_threshold`: `0.10`
- `ai_proposals.max_boxes_per_image`: `0`, meaning no limit

Known operational note: after changing `config/settings.yaml`, restart the FastAPI backend. If DINO behavior appears stale, check `/api/ai-proposals/config` and confirm it reports the expected threshold values.

## Current Run Commands

Python setup:

```bash
cd /Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

FastAPI backend:

```bash
cd /Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

React frontend:

```bash
cd /Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Streamlit fallback/reference UI:

```bash
cd /Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset
streamlit run scripts/_curate_web_ui.py
```

Validation commands:

```bash
python3 scripts/audit_annotations.py
.venv/bin/python scripts/convert_coco_to_yolo.py
```

## Current Verification

Latest checks:

- `python3 scripts/audit_annotations.py`: passed with 0 errors / 0 warnings
- `.venv/bin/python scripts/convert_coco_to_yolo.py`: completed successfully
- React production build: passed
- FastAPI backend startup: passed
- Curated positives API: returned expected curated-positive pool
- SAM 2 propose endpoint: returned proposals through the existing subprocess worker

## Current Blockers And Known TODOs

### Public Dataset Inspection Scaffold

A public litter dataset inspection scaffold now lives under:

- `external_datasets/`
- `experiments/dataset_inspection/`

The goal is to inspect the nine datasets discussed in the UAV litter review paper `s11042-026-21440-1.pdf`:

- TrashNet
- TACO
- MJU-Waste
- PlastOPol
- ZeroWaste
- UAV-BD
- UAVVaste
- HAIDA
- SODA

This is not a training step. Not all public datasets will be used for training. The purpose is to understand annotation fragmentation across object classes, viewpoint, annotation type, environment, and dataset format, then compare those gaps against UAVape's COCO-native and failure-mode-aware schema.

Full external datasets are kept out of Git under `external_datasets/datasets/`.

ML experiment scaffolding now lives under `experiments/ml/` and is separate from the React/FastAPI dataset engine. It handles later split generation, YOLO training, evaluation, augmentation, and cross-dataset comparisons.

### YOLO Smoke Test

A tiny YOLO smoke-test scaffold exists under `experiments/ml/scripts/` to verify end-to-end ML plumbing only:

- `make_smoke_split.py`
- `train_yolo_smoke.py`
- `predict_yolo_smoke.py`

The smoke test uses the current YOLO annotation pool, creates a deterministic tiny split, trains YOLO11n for 3 epochs, and runs predictions. This is not a real model experiment because the current dataset is too small for meaningful accuracy. The first smoke run completed with 12 images, 19 boxes, and prediction produced 0 detections on the tiny test set.

Do not commit smoke-test weights, `runs/`, `data/yolo_export/`, or prediction outputs.

### Future Detection-to-Tasking Layer

After detector training/evaluation, UAVape can add a detection-to-tasking or cleanup-mapping layer. This is future scope only and should not be mixed into the current dataset engine implementation.

Purpose:

- convert vape detections into operational map/task outputs
- support targeted cleanup and environmental monitoring
- provide evidence that connects each map point back to a detection crop/image
- allow human teams or future robots to act on prioritised cleanup tasks

Likely data outputs:

- point map of detected vape locations
- heatmap of vape litter density
- evidence image/crop per detection
- confidence score
- model/version provenance
- hazard status
- cleanup status: `uncollected`, `assigned`, `collected`, `verified`
- task list for cleaners
- optional route planning later

Stakeholders:

- councils and local authorities
- facilities teams
- cleaning contractors
- campus/venue operations teams
- environmental monitoring companies
- future robotic cleanup systems

Companies such as Ellipsis Earth already show the value of ML/image-based litter mapping for environmental audits and targeted interventions. UAVape is focused more narrowly on disposable vape litter as hazardous micro-e-waste, with a dataset and evaluation pipeline built specifically for that object class.

### YOLO Export Pool And Later Split State

Current React/FastAPI export uses `scripts/export_coco_to_yolo_pool.py` to create one unsplit YOLO-ready annotation pool from accepted COCO annotations:

- `data/yolo_export/all/images/`
- `data/yolo_export/all/labels/`
- `data/yolo_export/dataset.yaml`
- `data/yolo_export/export_manifest.csv`

Train/val/test splitting is deferred to the later model-training workflow, where different split strategies can be compared. The old split-based `scripts/convert_coco_to_yolo.py` remains available and unchanged for that later stage.

### SAM 3 Access

SAM 3 integration code exists but is disabled because Hugging Face/Meta gated model access is not approved yet. Do not remove SAM 3 code.

### SAM 2 Model Cold Start

SAM 2 currently runs through `scripts/_sam2_worker.py` in the isolated `../external/sam2_venv`. This keeps heavy PyTorch/SAM dependencies out of the main app environment. Model reload overhead remains a future optimization; a warm worker/server is deferred until needed.

## Stage 2 Planned Scope

Stage 2 should expand the React/FastAPI app while preserving the existing Python pipeline:

- 2A. Single-image failure-mode metadata editing
- 2B. Metadata coverage dashboard
- 2C. Batch metadata editing
- 2D. Review/curation workflow
- 2E. Audit/export panel
- 2F. Scraper/ingest panel

Important metadata fields for Stage 2:

- `surface`
- `lighting`
- `occlusion`
- `background_clutter`
- `condition`
- `scale_band`
- `viewpoint`
- `motion_blur`

Metadata dashboard should show:

- coverage percentage for each field
- count of `unknown` values
- distribution of each field
- coverage by `image_category` if easy
- coverage by curated positives if easy

Batch metadata editor should support:

- apply to selected images
- apply to all currently filtered images
- default: do not overwrite existing non-unknown values unless user explicitly ticks overwrite
- show preview count before applying

Deferred until later:

- Warm SAM 2 worker/server
- Background scraper jobs/progress streaming
- Saving edited query lists back to config
- YOLO training/evaluation
- Detection-to-tasking / cleanup-mapping layer
- Cloud deployment, user accounts, permissions, or general annotation SaaS features

## Safety Constraints

- Do not delete or move images unexpectedly.
- Do not reset metadata.
- Do not remove Streamlit yet; keep it as fallback/reference.
- Do not remove SAM 3 integration.
- Do not make SAM 2 or SAM 3 hard dependencies for app startup.
- SAM 2 outputs are proposals until accepted.
- Before every write to `data/annotations/coco_master.json`, create a timestamped backup.
- Accepted annotations live in `data/annotations/coco_master.json`.
- Multiple vapes in one image are represented by multiple COCO annotations with the same `image_id`.
- COCO `category_id = 1` for vape.
- YOLO `class_id = 0` is generated later after conversion.
- Accept as new annotation appends by default.
- Replace only happens when explicitly selected.
- Delete removes only the selected annotation.
- Do not commit secrets/tokens.
- Avoid broad rewrites of the existing Python pipeline.

## Data And Git Checkpoint Notes

This project folder has been initialized as its own Git repository:

```bash
/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset
```

The `.gitignore` intentionally excludes large/generated/local artifacts:

- `.venv/`
- `../external/`, `external/`, SAM envs
- `frontend/node_modules/`
- `frontend/dist/`
- `data/images/`
- `data/videos/`
- `data/labels/`
- SAM proposal/overlay folders
- COCO backup files
- model/checkpoint files
- generated reports such as `dataset.yaml`, `annotation_audit.json`, manifest/report files
- secrets/tokens/env files

Recommended checkpoint contents:

- Commit code/config/docs.
- Commit `data/annotations/coco_master.json` because it is the authoritative annotation state and currently small.
- Commit essential metadata JSONL files where useful for project state.
- Do not commit raw/review/curated/rejected image datasets unless Git LFS or another dataset storage plan is chosen.

Largest intentionally excluded local folders at the time of repo initialization:

- `.venv/`: about 549 MB
- `data/images/`: about 116 MB
- `frontend/node_modules/`: about 84 MB
- `data/annotations/sam_assist_proposals/`: about 1.2 MB

## Archived Handoff

`CODEX_HANDOFF_REPO_AUDIT.md` is now an archived historical handoff. Use this `PROJECT_STATUS.md` file for current implementation status and roadmap.
