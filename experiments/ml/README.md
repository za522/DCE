# UAVape ML Experiment Scaffold

This folder is intentionally separate from the React/FastAPI dataset engine.

The app is responsible for collecting, curating, annotating, auditing, and exporting datasets. This `experiments/ml/` area is for later split generation, YOLO training, evaluation, and experiment comparison.

No model training has been run as part of this scaffold. Do not commit trained weights, model checkpoints, experiment runs, or downloaded public datasets.

## Inputs

The primary UAVape input is the unsplit YOLO annotation pool exported by:

```bash
python3 scripts/export_coco_to_yolo_pool.py
```

Expected pool layout:

```text
data/yolo_export/all/images/
data/yolo_export/all/labels/
data/yolo_export/dataset.yaml
data/yolo_export/export_manifest.csv
```

The ML scripts should generate train/val/test splits from this pool later. Split decisions belong here, not in the React/FastAPI app.

## Planned Experiments

1. COCO-pretrained YOLO -> UAVape
   - Start with YOLO11n and YOLO11s.
   - Optionally run YOLOv8n/YOLOv8s as historical/reference baselines.

2. UAVVaste -> UAVape transfer learning
   - Train or fine-tune on UAVVaste, then fine-tune/evaluate on UAVape.
   - UAVVaste may help with aerial litter scale, clutter, and viewpoint.
   - It may not help vape specificity because UAVVaste uses a generic `rubbish` class.

3. Hard-negative ablation
   - Compare models trained with and without curated hard negatives.
   - Goal: measure whether hard negatives reduce false positives on visually similar non-vape litter.

4. Metadata/failure-mode evaluation
   - Report performance by UAVape metadata fields:
     `surface`, `lighting`, `occlusion`, `background_clutter`, `condition`, `scale_band`, `viewpoint`, and `motion_blur`.

## Public Dataset Caution

Public litter datasets should not be blindly merged into UAVape. Their class taxonomies, viewpoints, annotation types, and licenses differ.

Use provenance and mapping fields when converting public datasets:

- `original_dataset_name`
- `original_class_name`
- `mapped_class_name`
- `conversion_confidence`
- `source_type`
- `annotation_type`

## Directory Layout

```text
experiments/ml/
  configs/      # experiment configs
  scripts/      # split/train/evaluate/compare utilities
  notebooks/    # analysis notebooks
  results/      # ignored experiment outputs; .gitkeep only
```

## Status

Scaffold only. Training, split generation, and evaluation are deferred.

## Tiny YOLO Smoke Test

The smoke test is only for pipeline verification:

```text
COCO annotations -> YOLO pool export -> tiny split -> YOLO training -> predictions/results
```

It is not a real model experiment. The current annotated dataset is very small, so accuracy numbers are not meaningful. Real experiments should wait until UAVape has hundreds of annotated images and a deliberate train/val/test strategy.

Run sequence:

```bash
python3 scripts/export_coco_to_yolo_pool.py
python3 experiments/ml/scripts/make_smoke_split.py
python3 experiments/ml/scripts/train_yolo_smoke.py
python3 experiments/ml/scripts/predict_yolo_smoke.py
```

Smoke-test defaults:

- input pool: `data/yolo_export/all/`
- split output: `data/yolo_export/smoke/`
- training output: `experiments/ml/results/smoke_uavape_yolo*`
- model: YOLO11n if available, otherwise YOLOv8n fallback
- epochs: 3

Later real experiments will compare YOLO11n/YOLO11s, optional YOLOv8 references, hard-negative ablations, UAVVaste transfer learning, and metadata/failure-mode evaluation.
