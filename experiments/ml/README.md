# UAVape ML Experiments

This folder is intentionally separate from the React/FastAPI dataset engine.

The app is responsible for collecting, curating, annotating, auditing, and exporting datasets. This `experiments/ml/` area is for dataset assembly, split generation, YOLO training, evaluation, notebooks, and experiment comparison.

Do not commit trained weights, model checkpoints, experiment runs, or downloaded public datasets. Result folders are ignored and should be regenerated locally.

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

The ML scripts generate train/val/test splits from this pool. Split decisions belong here, not in the React/FastAPI app.

Synthetic data can also be promoted by the app into:

```text
data/synthetic/promoted/images/
data/synthetic/promoted/labels/
data/synthetic/promoted/synthetic_promotion_manifest.csv
```

The mixed-export path can combine real exported labels with promoted synthetic labels while keeping provenance in a manifest.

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
  scripts/      # conversion, assembly, split, train, evaluate utilities
  notebooks/    # notebook-style analysis and report figures
  results/      # ignored experiment outputs; .gitkeep only
```

## Current Scripts

- `inspect_external_coco.py` - inspect COCO datasets and save summary artifacts.
- `convert_external_coco_to_yolo.py` - convert external COCO annotations into YOLO labels.
- `make_splits.py` - create train/validation/test splits.
- `assemble_single_class_yolo_dataset.py` - build single-class `vape` dataset variants with provenance tracking.
- `train_yolo.py` - train Ultralytics YOLO from a YAML config.
- `evaluate_yolo.py` - evaluate a trained model on validation or held-out test splits.
- `summarize_yolo_run.py` - summarize run metrics.
- `convert_percent_py_to_ipynb.py` - convert notebook-style `# %%` Python files into `.ipynb` files without executing them.

## Current Methodology Direction

The current detector plan is a single-class vape detector:

```text
0 = vape
```

External datasets with extra classes, such as cigarette/person/vape, should be filtered so only vape labels are retained. Non-vape images can be used as hard negatives when appropriate.

Recommended dataset variants:

1. `real_only`
2. `real_plus_external`
3. `real_plus_synthetic`
4. `real_plus_external_plus_synthetic`

Where possible, keep non-real sources train-only so validation/test metrics remain anchored to real UAVape-style data. See `../../docs/DETECTION_METHODOLOGY_FLOW.md` for the dissertation-facing version of this plan.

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

Later real experiments will compare YOLO11n/YOLO11s, optional YOLOv8 references, hard-negative ablations, synthetic-data ablations, external-data ablations, and metadata/failure-mode evaluation.
