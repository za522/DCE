# UAVape Detection Dataset Pipeline

A research-grade, COCO-native Python pipeline for building an image dataset for outdoor disposable vape detection — designed for an MEng robotics perception project with a focus on **failure-mode analysis**.

For current implementation status and roadmap, see [PROJECT_STATUS.md](PROJECT_STATUS.md). For the UI/product direction, see [docs/UI_PRODUCT_SPEC.md](docs/UI_PRODUCT_SPEC.md). For a concise stage-level implementation record, see [CHANGELOG.md](CHANGELOG.md).

## Features

- **Robust Ingestion**: Supports both automated web scraping (Bing) and manual ingestion (phone dumps, drones). Automatically validates, resizes, and deduplicates (exact MD5 & perceptual pHash) on the fly.
- **Three-Tier Categorization**: Explicit separation of `positive` (contains vapes), `negative` (clean scenes), and `hard_negative` (confusable objects like pens, leaves, straws).
- **COCO Master Annotations**: Bounding boxes are managed in a master COCO JSON file. 
- **External Annotation Integration**: Export unlabelled positive images directly to CVAT, Label Studio, or Roboflow, and import the results back into the pipeline.
- **Automated YOLO Conversion**: Generates `dataset.yaml` and `.txt` labels on demand, correctly mapping COCO `category_id=1` to YOLO `class_id=0`, while automatically generating empty `.txt` labels for negative/hard_negative images.
- **Rich Failure-Mode Metadata**: Supports >35 fields per image to track `surface` (grass/pavement), `condition` (intact/crushed), `scale_band`, `background_clutter`, and `capture_type`.
- **Streamlit Web UI**: Ergonomic interface for visually curating images and attaching rich metadata tags.
- **SAM 3 Annotation Assistant (Optional)**: Uses Meta's Segment Anything Model 3 as a foundation-model-assisted annotation tool. Generates candidate masks/boxes via text prompts ("vape", "discarded vape") which can be reviewed and merged into the COCO master dataset. This reduces manual annotation effort while keeping YOLO as the primary deployable detector.

## Quick Start

```bash
# 1. Clone and set up
cd vape-detection-dataset
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Ingest Data (Scraping or Manual)
python scripts/download_images.py          # Scrape from Bing straight into review/
# OR
python scripts/ingest_images.py ~/Desktop/vape_photos --category positive # Ingest your own data

# 3. Curate & Tag Metadata
streamlit run scripts/_curate_web_ui.py    # Move to curated/ and assign metadata tags

# 4. Annotate Positives
python scripts/export_for_annotation.py    # Exports curated positives to data/annotations/export
# ... upload to CVAT/Label Studio, draw boxes, export as COCO JSON ...
python scripts/import_annotations.py path/to/your/completed_coco.json # Merges into master
python scripts/audit_annotations.py        # Validates your bounding boxes

# 5. Export to YOLO
python scripts/split_dataset.py            # Splits curated images into train/val/test
python scripts/convert_coco_to_yolo.py     # Generates YOLO labels and dataset.yaml
```

## Pipeline Workflow

```
                  ┌────────────────────┐
                  │ download / ingest  │ Auto-dedupe (MD5/pHash) & Resize
                  └─────────┬──────────┘ → lands in data/images/review/
                            │
                  ┌─────────▼──────────┐
                  │      curate        │ Web UI (Streamlit)
                  └─────────┬──────────┘ → moves to curated/ or rejected/
                            │
                  ┌─────────▼──────────┐
                  │export_for_annotation│ Creates coco_skeleton.json
                  └─────────┬──────────┘
                            │
                  ┌─────────▼──────────┐
                  │ CVAT / Label Studio│ External Tool
                  └─────────┬──────────┘
                            │
                  ┌─────────▼──────────┐
                  │ import_annotations │ Merges to data/annotations/coco_master.json
                  └─────────┬──────────┘
                            │
                  ┌─────────▼──────────┐
                  │       split        │ Seeded train/val/test split
                  └─────────┬──────────┘
                            │
                  ┌─────────▼──────────┐
                  │ convert_to_yolo    │ Generates dataset.yaml & .txt files
                  └────────────────────┘ COCO cat 1 -> YOLO class 0
```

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
