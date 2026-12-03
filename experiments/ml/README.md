# UAVape ML Experiments

The detector study is complete. The earlier single-class plan and tiny smoke test in this directory were development stages, not the final research result.

The dataset engine handles collection, curation, annotation, metadata and export. This directory retains early dataset assembly, split, training, evaluation and comparison utilities. The final study used a **two-class** dataset (`0 = vape`, `1 = lighter`) and is documented in the separate [UAVape research repository](https://github.com/za522/UAVape).

## Completed study

- Real-data freeze: 1,204 images, 1,328 vape boxes and 712 lighter boxes.
- Real train/validation/test images: 837 / 183 / 184, with no shared recorded group keys in the split audit.
- Detector selection: 16 configurations across YOLOv8, YOLO11 and YOLO26, varying scale and resolution.
- Source ablation: eight recipes using real-only training and additions of 88/177/355 scraped or synthetic images, plus a combined 355 + 355 recipe.
- Selected detector: YOLO26s at 1280 pixels, full-frame. Scraped/synthetic additions were training-only; validation and test remained real.
- Selected recipe validation vape AP50 / AP50–95: 0.922 / 0.737.
- Held-out test vape AP50 / AP50–95: **0.882 / 0.685**, on 184 images containing 420 total two-class instances.

See the [dataset and split audit](https://github.com/za522/UAVape/blob/main/research_notes/UAVAPE_CURRENT_DATASET_AUDIT.md), [ablation protocol/results](https://github.com/za522/UAVape/blob/main/research_notes/UAVAPE_V4_DATA_ABLATION_RESULTS.md) and [report results](https://github.com/za522/UAVape/blob/main/report/overleaf_draft_review/Sections/6_evaluation_results.tex). The ablation note also explains the completed real-only baseline and a recovered short run that must not be substituted for it. Validation evaluation used 302 effective instances after Ultralytics removed one duplicate label from the 303 exported validation boxes.

## Retained utilities and reproduction boundary

| Utility | Purpose |
|---|---|
| `scripts/inspect_external_coco.py` | Inspect external COCO data |
| `scripts/convert_external_coco_to_yolo.py` | Convert external annotations |
| `scripts/make_splits.py` | Generate dataset splits |
| `scripts/assemble_single_class_yolo_dataset.py` | Earlier single-class dataset assembly; not the final two-class freeze |
| `scripts/train_yolo.py` | Config-driven Ultralytics training |
| `scripts/evaluate_yolo.py` | Validation/test evaluation |
| `scripts/summarize_yolo_run.py`, `scripts/compare_runs.py` | Summarise and compare experiment outputs |
| `scripts/convert_percent_py_to_ipynb.py` | Convert notebook-style Python without execution |

The final run notebook, selected artifacts and research notes are in [UAVape](https://github.com/za522/UAVape). Neither repository alone is a fully packaged, clean-clone reproduction of every final run: data freezes, dependencies, checkpoints and original run configuration must be matched explicitly. Do not run the earlier single-class assembler and label its output as the final two-class experiment.

## Dataset-engine inputs

```bash
python3 scripts/export_coco_to_yolo_pool.py
```

This exports `data/yolo_export/all/images/`, `all/labels/`, `dataset.yaml` and `export_manifest.csv`. Splitting belongs to the experiment workflow. Promoted synthetic images/labels and their provenance manifest are kept separately under `data/synthetic/promoted/`. External taxonomies and licences must be inspected before class mapping or merging.

## Historical pipeline smoke test

These commands verify early pipeline plumbing only; their three-epoch results are not research performance evidence:

```bash
python3 scripts/export_coco_to_yolo_pool.py
python3 experiments/ml/scripts/make_smoke_split.py
python3 experiments/ml/scripts/train_yolo_smoke.py
python3 experiments/ml/scripts/predict_yolo_smoke.py
```

Keep locally generated weights, checkpoints, full datasets and result directories out of this source repository. Share data through the documented dataset-access route and publish selected evidence deliberately in the research repository.
