# UAVape Dataset Engine

UAVape is a research-grade dataset and perception infrastructure project for disposable vape litter detection. The coded system is currently a dataset engine: it collects images, curates positives/negatives/hard negatives, adds failure-mode metadata, supports SAM-assisted COCO annotation, and exports YOLO-ready data.

UAVape is **not** a physical cleaning robot. It is the upstream perception and decision-support infrastructure for hazardous vape litter detection. The future project layer converts model detections into cleanup intelligence: map points, heatmaps, evidence crops, and task lists that can help cleaners, councils, facilities teams, environmental monitoring companies, or future robots prioritise interventions.

For a guided entry point, start with [START_HERE.md](START_HERE.md). For dataset download/restore instructions, see [DATASET_ACCESS.md](DATASET_ACCESS.md). For current implementation status and roadmap, see [PROJECT_STATUS.md](PROJECT_STATUS.md). For the documentation map, see [docs/DOC_INDEX.md](docs/DOC_INDEX.md). For the UI/product direction, see [docs/UI_PRODUCT_SPEC.md](docs/UI_PRODUCT_SPEC.md). For GroundingDINO + SAM2 draft proposal details, see [docs/AI_DRAFT_PROPOSALS.md](docs/AI_DRAFT_PROPOSALS.md). For a concise stage-level implementation record, see [CHANGELOG.md](CHANGELOG.md).

## Full Project Scope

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
   - optional transfer learning from UAVVaste/SODA after inspection

3. Convert detections into operational cleanup intelligence
   - object detections become map points
   - repeated detections can be consolidated
   - map points can create litter-density heatmaps
   - cleanup teams can prioritise routes or interventions
   - future robots could consume the same map/task outputs

## Features

- **Robust Ingestion**: Supports both automated web scraping (Bing) and manual ingestion (phone dumps, drones). Automatically validates, resizes, and deduplicates (exact MD5 & perceptual pHash) on the fly.
- **Three-Tier Categorization**: Explicit separation of `positive` (contains vapes), `negative` (clean scenes), and `hard_negative` (confusable objects like pens, leaves, straws).
- **COCO Master Annotations**: Bounding boxes are managed in a master COCO JSON file. 
- **React/FastAPI Dataset Engine**: Purpose-built UI for Collect -> Review -> Annotate -> Audit / Export.
- **SAM 2 Annotation Assistant**: Generates proposal masks/boxes from point or box prompts. Proposals are reviewed before being merged into COCO.
- **GroundingDINO + SAM2 Draft Proposals**: Uses text-prompted DINO boxes and SAM2 masks as human-reviewed drafts for curated positive images. COCO is written only after manual accept.
- **Automated YOLO Pool Export**: Exports accepted COCO annotations into an unsplit YOLO-ready annotation pool, mapping COCO `category_id=1` to YOLO `class_id=0`.
- **Rich Failure-Mode Metadata**: Supports >35 fields per image to track `surface` (grass/pavement), `condition` (intact/crushed), `scale_band`, `background_clutter`, and `capture_type`.
- **Streamlit Fallback UI**: Older proof-of-concept interface retained as fallback/reference.
- **SAM 3 Annotation Assistant (Optional/Future)**: Preserved for future text-prompt-assisted proposals once gated access is available.

## Quick Start

The current primary app is the React/FastAPI dataset engine.

```bash
# 1. Clone and set up Python
cd vape-detection-dataset
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Start backend
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# 3. Start frontend in another terminal
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open:

```text
http://127.0.0.1:5173/
```

Optional:

- Set `OPENAI_API_KEY` to enable OpenAI vision metadata suggestions.
- GroundingDINO and SAM2 use separate local model environments; see [PROJECT_STATUS.md](PROJECT_STATUS.md) and [docs/AI_DRAFT_PROPOSALS.md](docs/AI_DRAFT_PROPOSALS.md).
- The older Streamlit interface is retained as a fallback/reference, but it is not the main workflow.

## Pipeline Workflow

```
Collect -> Review -> Annotate -> Audit / Export -> YOLO-ready dataset -> ML experiments

scrape/query prompts
  -> staging batch
  -> ingest + validate + deduplicate
  -> Review queue
  -> approve positive / negative / hard_negative or reject
  -> failure-mode metadata
  -> SAM-assisted or GroundingDINO + SAM2 draft COCO annotation
  -> audit COCO + duplicate checks
  -> YOLO annotation pool
  -> YOLO training/evaluation
  -> future cleanup mapping/tasking layer
```

Synthetic data follows a separate path:

```text
foreground vape cutouts + real empty backgrounds
  -> synthetic generation
  -> review generated images
  -> promote acceptable synthetic samples
  -> optional mixed real + synthetic YOLO pool
```

Synthetic samples are not written into the real COCO annotation source of truth.

## Future Cleanup Mapping Layer

The next conceptual layer after model training is detection-to-tasking. This layer is not implemented yet.

Planned outputs:

- point map of detected vape locations
- heatmap of vape litter density
- evidence image/crop per detection
- confidence score and model/version provenance
- hazard status
- cleanup status: `uncollected`, `assigned`, `collected`, `verified`
- task list for cleaners
- optional route planning later

Companies such as Ellipsis Earth already demonstrate the value of ML/image-based litter mapping for environmental audits and targeted interventions. UAVape is narrower and research-focused: disposable vape litter as hazardous micro-e-waste, with a dataset engine and evaluation workflow designed around that specific object class.

## Metadata Schema

The core source of truth is `data/metadata/download_log.jsonl`. It tracks:

**Core Tracking**:
`image_id`, `filename`, `source_url`, `local_path`, `timestamp`, `md5_hash`, `phash`

**Workflow State**:
`curation_stage` (raw/review/curated/rejected), `split` (train/val/test), `label_status` (unlabelled/needs_label/labelled)

**Categories & Classes**:
`image_category` (positive/negative/hard_negative), `object_class` (vape/none), `has_vape`, `num_vapes`

**Failure Mode Analysis**:
`surface` (grass/pavement/soil/etc), `condition` (intact/crushed/dirty), `scale_band` (small/medium/large), `background_clutter` (low/medium/high), `motion_blur` (none/low/high)

**Provenance**:
`source_type` (web/ground_capture/drone_capture/synthetic), `capture_type` (product_photo/overhead_photo/etc), `query`, `group_id`

## Configuration

Edit `config/settings.yaml` to change:
- Validation options (`valid_surfaces`, `valid_conditions`, etc.)
- Scraper behavior (`max_images_per_query`, `rate_limit_delay`)
- Image processing (`target_size`, `min_resolution`)
- Deduplication sensitivity (`hash_threshold`)
- Output paths (`coco_master`, directories)

## License

This project is for academic research (MEng dissertation). Image copyright belongs to original sources.
