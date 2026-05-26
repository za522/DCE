# External Public Litter Datasets

This folder is for inspecting public litter/waste datasets discussed in the UAV litter review literature. It is separate from the UAVape React/FastAPI app and separate from YOLO training.

Full downloaded datasets must stay out of Git. Put local downloads under `external_datasets/datasets/`; that directory is ignored except for `.gitkeep`.

Tracked files here are only registry, notes, manifests, and small inspection summaries.

## Purpose

- inspect dataset structure, annotations, classes, and formats
- compare public datasets against UAVape's COCO-native and failure-mode-aware schema
- identify possible transfer-learning, augmentation, benchmark, or literature-only roles
- avoid blindly merging datasets with incompatible taxonomies, viewpoints, or annotation formats

## Workflow

1. Read `experiments/dataset_inspection/download_links.md`.
2. Manually download a dataset into `external_datasets/datasets/<short_name>/`.
3. Run `experiments/dataset_inspection/inspect_dataset_structure.py`.
4. Review generated summaries before planning any conversion or training use.

