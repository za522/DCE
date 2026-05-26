# Public Dataset Inspection

This experiment area inspects external litter/waste datasets before any conversion, training, or augmentation work.

It is intentionally separate from:

- the React/FastAPI UAVape dataset engine
- SAM-assisted annotation
- YOLO model training

## Inspect One Dataset

```bash
python3 experiments/dataset_inspection/inspect_dataset_structure.py \
  --dataset-name TACO \
  --path external_datasets/datasets/TACO
```

## Inspect All Downloaded Datasets

```bash
python3 experiments/dataset_inspection/inspect_all_datasets.py
```

This reads `external_datasets/manifests/dataset_registry.json` and writes:

- `external_datasets/manifests/inspection_summary.json`
- `external_datasets/manifests/inspection_summary.csv`

Datasets with no local path or no downloaded local folder are skipped.

## Safety

Do not commit downloaded datasets. Keep external data under `external_datasets/datasets/`, which is ignored by Git.

