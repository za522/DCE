# External Vape/Smoke Dataset YOLO Pipeline Notes

This note records the first end-to-end supervised detection pipeline test using the external Roboflow COCO dataset in the local Downloads folder:

`/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco`

The purpose of this run was pipeline validation, not final model performance. It proves that the project can inspect an external COCO dataset, convert it to YOLO format, create a deterministic train/validation/test split, train a YOLO11 model, and evaluate the result.

## Source Dataset

- Source format: COCO JSON with images in one `train/` folder.
- Roboflow export date in README: May 30, 2026.
- License in README: CC BY 4.0.
- Images: 497.
- COCO annotations: 1247.
- No preprocessing or augmentation was listed in the dataset README.

Class counts after inspection:

| Class | Annotations |
| --- | ---: |
| Cigarette | 379 |
| Person | 649 |
| Vape | 219 |

One image has no annotation and was kept as an empty/background training example.

Inspection report:

- `experiments/ml/results/external_vape_smoke_manual_val_fix/inspection/inspection_summary.md`
- `experiments/ml/results/external_vape_smoke_manual_val_fix/inspection/inspection_summary.json`

## Conversion And Split

The COCO dataset was converted into a YOLO detection pool:

- Images: `experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool/images/`
- Labels: `experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool/labels/`
- Dataset YAML: `experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool/dataset.yaml`
- Manifest: `experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool/conversion_manifest.csv`

Class mapping:

| YOLO class id | Class |
| ---: | --- |
| 0 | Cigarette |
| 1 | Person |
| 2 | Vape |

The YOLO pool was split deterministically with seed `42`:

| Split | Images | Boxes | Empty images |
| --- | ---: | ---: | ---: |
| Train | 347 | 903 | 1 |
| Validation | 99 | 227 | 0 |
| Test | 51 | 117 | 0 |

Split output:

- `experiments/ml/results/external_vape_smoke_manual_val_fix/splits/default_70_20_10/`

## Smoke Training Run

Training config:

- `experiments/ml/configs/external_vape_smoke_yolo11n_smoke.yaml`

Model/training settings:

- Model: YOLO11n, COCO-pretrained weights.
- Epochs: 3.
- Image size: 640.
- Batch size: 4.
- Device: Apple M1 Max via MPS.
- Purpose: smoke test only.

Run output:

- `experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_runs/yolo11n_smoke_e3_img640/`
- Best weights: `weights/best.pt`
- Last weights: `weights/last.pt`
- Summary: `run_summary.md` and `run_summary.json`

Final validation metrics after 3 epochs:

| Metric | Value |
| --- | ---: |
| Precision | 0.4913 |
| Recall | 0.3330 |
| mAP@50 | 0.3617 |
| mAP@50:95 | 0.2092 |

Validation by class:

| Class | Precision | Recall | mAP@50 | mAP@50:95 |
| --- | ---: | ---: | ---: | ---: |
| Cigarette | 0.281 | 0.0597 | 0.0838 | 0.0298 |
| Person | 0.779 | 0.798 | 0.787 | 0.502 |
| Vape | 0.598 | 0.109 | 0.216 | 0.0989 |

## Held-Out Test Evaluation

The trained `best.pt` model was evaluated on the held-out test split:

- Evaluation output: `experiments/ml/results/external_vape_smoke_manual_val_fix/evaluations/yolo11n_smoke_e3_test/`
- Summary: `eval_summary.md` and `eval_summary.json`

Test metrics:

| Metric | Value |
| --- | ---: |
| Precision | 0.3369 |
| Recall | 0.4373 |
| mAP@50 | 0.3459 |
| mAP@50:95 | 0.1994 |

Test by class:

| Class | Instances | Precision | Recall | mAP@50 | mAP@50:95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cigarette | 37 | 0.204 | 0.189 | 0.139 | 0.0619 |
| Person | 58 | 0.451 | 0.897 | 0.711 | 0.451 |
| Vape | 22 | 0.356 | 0.226 | 0.187 | 0.0854 |

## Interpretation

This result should be described as a pipeline smoke test. Three epochs is too short for final accuracy claims, especially for the vape class.

The current result shows:

- The data conversion and split flow works.
- YOLO11n trains successfully on the Apple M1 Max using MPS.
- Person detection is much stronger than vape/cigarette detection, probably because person-like features are strongly represented in the original COCO pretraining and the dataset has more person annotations.
- Vape and cigarette recall are low after three epochs, meaning the model misses many target objects. That is expected at this stage and should be improved with longer training, image-size experiments, class balancing, better labels, and targeted error analysis.
- Validation and test metrics are broadly similar, which is useful for checking that the split/evaluation pipeline is not obviously broken.

## Next Methodology Steps

1. Run a proper baseline experiment for longer training, for example YOLO11n at 50 to 100 epochs.
2. Compare YOLO11n and YOLO11s.
3. Test image size `640` versus a larger size such as `960`, because vapes can be small and thin.
4. Review confusion matrices and prediction batches to identify whether failures are missed small objects, cigarette-vape confusion, poor lighting, occlusion, or annotation noise.
5. Use validation metrics for model selection and the held-out test split for the final reported result.
6. Keep this external dataset separate from UAVape unless explicitly using it as a controlled transfer-learning or supplementary-data experiment.

## Pipeline Mapping For Dissertation

The abstract supervised detection flow is:

```mermaid
flowchart TD
    A["Raw image dataset"] --> B["Data cleaning and labelling"]
    B --> C["YOLO format conversion"]
    C --> D["Train/validation/test split"]
    D --> E["Algorithm and parameter selection"]
    E --> F["Train YOLO model"]
    F --> G["Evaluate on validation split"]
    G --> H{"Performance acceptable?"}
    H -- "No" --> I["Analyse errors and tune"]
    I --> E
    H -- "Yes" --> J["Evaluate on held-out test split"]
```

For this external dataset, those stages map to:

| Abstract stage | This implementation |
| --- | --- |
| Raw image dataset | Roboflow COCO export in Downloads |
| Data cleaning and labelling | Read COCO annotations, inspect class counts, bbox validity, and missing images |
| YOLO format conversion | Convert COCO bbox annotations into YOLO `.txt` labels |
| Train/validation/test split | Deterministic 70/20/10 split with seed `42` |
| Algorithm and parameter selection | YOLO11n, image size 640, batch 4, 3 epochs for smoke validation |
| Train model | Ultralytics YOLO training on MPS |
| Evaluate model | Validation metrics, curves, confusion matrices, prediction previews |
| Analyse and tune | Planned longer training, image-size experiments, class imbalance/error analysis |
| Held-out test | `best.pt` evaluated on the test split |
