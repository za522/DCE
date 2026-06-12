# Colab Experiment Log: YOLOv10 UAVape Ablations

This log records the final Colab ablation workflow, dataset setup, figures, observations and model results. It is written as a running experiment note so the dissertation can cite both the numeric outcomes and the design reasoning behind each ablation.

## Experiment Plan

| Experiment | Training data | Validation data | Test data | Purpose |
|---|---|---|---|---|
| E1 real positive only | Real UAVape training positives | Stratified split from real training positives | Held-out real UAVape positives | Baseline vape localisation without hard negatives. |
| E2 real positive + hard negatives | Real UAVape training positives + hard negatives | Stratified real validation with hard negatives | Held-out real positives + hard negatives | Test false-positive reduction. |
| E3 real + external | Real UAVape positives plus external vape-only pool | Real validation | Held-out real test | Test whether external appearance diversity improves generalisation. |
| E4 real + synthetic | Real UAVape positives plus promoted synthetic positives | Real validation | Held-out real test | Test controlled synthetic augmentation. |
| E5 real + external + synthetic | Real UAVape positives plus external and promoted synthetic positives | Real validation | Held-out real test | Test combined data expansion. |

The held-out real test set remains fixed across experiments. Synthetic and external data are training-only sources in the main ablation protocol.

## Uploaded Colab Inputs

For the first run, the following files were uploaded into Colab:

| File | Role |
|---|---|
| `positive_train.zip` | Real UAVape training positives. |
| `positive_test.zip` | Held-out real UAVape test positives. |
| `download_log.jsonl` | UAVape image metadata records. |
| `metadata_ai_review_log.jsonl` | AI metadata suggestion versus human review log. |

The files initially appeared nested under `/content/uavape_positive_only/uavape_positive_only/`; a helper cell copied them to `/content/` so the notebook paths were stable.

## E1: Real Positive-Only Baseline

### Dataset Construction

The positive training pool was split into train and validation sets using a stratified split by maximum bounding-box area band. This replaced the earlier random validation split because the random split produced a validation set biased toward larger objects.

Scale bands used for stratification:

| Band | Rule |
|---|---|
| Tiny | max box area < 0.25% of image area |
| Small | 0.25% to < 1.0% |
| Medium | 1.0% to < 5.0% |
| Large | >= 5.0% |

### Current Split Summary

| Split | Source | Images | Boxes | Median bbox area (%) |
|---|---|---:|---:|---:|
| Train | train positives | 320 | 434 | 0.718580 |
| Val | train positives | 57 | 75 | 0.812500 |
| Test | held-out test positives | 80 | 135 | 0.850428 |

### Scale-Band Distribution

| Split | Large | Medium | Small | Tiny |
|---|---:|---:|---:|---:|
| Train | 50 | 97 | 101 | 72 |
| Val | 9 | 17 | 18 | 13 |
| Test | 2 | 33 | 33 | 12 |

This split is suitable for final ablation use because train and validation now have similar object-scale distributions. The held-out test set remains fixed and is more small-object dominated, which matches the target evaluation objective.

### Bounding-Box Area Analysis

Bounding-box area is reported as a percentage of the full image frame.

| Split | Count | Mean | Std | Min | 10% | 25% | 50% | 75% | 90% | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Test | 135 | 1.346 | 1.617 | 0.079 | 0.187 | 0.276 | 0.723 | 1.861 | 3.300 | 8.153 |
| Train | 434 | 2.276 | 3.361 | 0.044 | 0.146 | 0.256 | 0.754 | 3.245 | 6.371 | 32.854 |
| Val | 75 | 2.798 | 4.571 | 0.055 | 0.122 | 0.249 | 0.811 | 3.080 | 7.383 | 24.474 |

Interpretation:

- The median vape box occupies less than 1% of the image in train, validation and test.
- This supports the small-object detection framing of the project.
- The high maximum values in train and validation are close-range examples, producing a long-tailed scale distribution.
- The held-out test set has fewer large-object cases and is therefore a stricter small-object evaluation set.

Suggested dissertation phrasing:

> Bounding-box scale analysis showed that vapes were typically small within the image frame. The median object area was below 1% of the image for the training, validation and held-out test sets, indicating that the task is dominated by small-object localisation rather than large-object recognition. A small number of close-range examples produced a long-tailed scale distribution, motivating stratified validation splitting and later evaluation by scale band.

### Pre-Training Figures Generated

| Figure | Output file | Purpose |
|---|---|---|
| Dataset summary | `/content/uavape_positive_only/figures/final_stratified_pretraining_dataset_summary.png` | Images, boxes, bbox size, aspect ratio and image-size distribution. |
| Object centre heatmap | `/content/uavape_positive_only/figures/final_stratified_object_centre_heatmap.png` | Shows where vape boxes occur within the frame. |
| BBox area percent by split | `/content/uavape_positive_only/figures/final_stratified_bbox_area_percent_by_split.png` | Shows object-size distribution relative to image area. |

### Metadata / Failure-Mode Figures

The metadata review log loaded successfully in Colab. The review table contains field-level rows with the following columns:

| Column group | Fields |
|---|---|
| Image identity | `image_id`, `filename` |
| Metadata field | `field` |
| AI suggestion | `ai_suggested_value`, `ai_confidence`, `ai_source` |
| Human review | `human_final_value`, `accepted_unchanged` |
| Provenance | `suggestion_created_at`, `provider`, `model`, `logged_at` |

This confirms that metadata analysis can be computed from explicit human review events rather than inferred from the UI. Each row records one field decision, so correction rates can be calculated by grouping on `field` and measuring how often `accepted_unchanged` is false.

Example observed review rows showed the AI initially marking several fields as `unknown` or overestimating clutter/occlusion, while the human review corrected them to more specific values such as `surface=pavement`, `lighting=daylight`, `occlusion=none`, `background_clutter=none` and `viewpoint=top_down`. This is useful for the discussion section because it shows why metadata prompts needed refinement and why human-in-the-loop metadata review remains part of the dataset construction method.

Planned output figures:

| Figure | Output file | Notes |
|---|---|---|
| Metadata failure-mode distributions | `/content/uavape_positive_only/figures/positive_only_metadata_failure_mode_distributions.png` | Surface, lighting, clutter, condition, viewpoint, occlusion, motion blur and scale band. |
| Metadata correction rate by field | `/content/uavape_positive_only/figures/positive_only_metadata_correction_rate_by_field.png` | Requires review log rows. |
| Metadata confidence by field | `/content/uavape_positive_only/figures/positive_only_metadata_confidence_by_field.png` | Requires AI confidence entries. |

Discussion value:

- Metadata distributions describe the visual and environmental failure modes in the dataset, not just the number of images.
- Correction-rate graphs identify where the VLM is least reliable, such as ambiguous surface, viewpoint or clutter categories.
- Confidence graphs show whether the VLM is appropriately uncertain, which matters when using metadata to guide dataset auditing rather than as ground truth.
- The prompt refinement around `background_clutter` is a useful implementation nuance: clutter should refer to nearby litter or distractor objects, not natural background texture such as leaves or soil.

### Model Configuration

Planned first model:

| Setting | Value |
|---|---|
| Model | YOLOv10n |
| Image size | 960 |
| Epochs | 50 |
| Device | Colab T4 GPU |
| Optimizer | auto |
| Patience | 12 |
| LR schedule | cosine |
| Close mosaic | 10 |

Rationale:

- YOLOv10n is used as the first lightweight baseline.
- `imgsz=960` is chosen because the object-scale analysis shows many vapes occupy less than 1% of the frame.
- The first run excludes hard negatives to establish a positive-only localisation baseline.

### Results

Current first evaluation result on the held-out positive-only test set:

| Experiment | Precision | Recall | mAP50 | mAP50-95 | Notes |
|---|---:|---:|---:|---:|---|
| E1 real positive only | 0.8111 | 0.6996 | 0.7844 | 0.6231 | YOLOv10n, `imgsz=960`, positive-only training and positive-only held-out test. |

Interpretation:

- The model achieves a reasonable first localisation baseline on held-out real positives, with mAP50 of 0.7844.
- Recall is lower than precision, indicating missed vapes remain a more important issue than excessive detections in this positive-only evaluation.
- The gap between mAP50 and mAP50-95 is expected for small-object detection: stricter IoU thresholds penalise small localisation errors more heavily because vape boxes often occupy less than 1% of the image.
- This result should be treated as the positive-only baseline. The next ablations should test whether hard negatives reduce false positives and whether external/synthetic positives improve generalisation or recall.

### Metadata Failure-Mode Validation

A separate metadata-sliced validation analysis was run using fixed-threshold prediction matching rather than mAP integration. Predictions were matched to ground-truth boxes at IoU 0.5 with confidence threshold 0.25, then joined to imputed metadata fields and YOLO-derived scale bands.

Current fixed-threshold summary:

| TP | FP | FN | Precision | Recall |
|---:|---:|---:|---:|---:|
| 106 | 47 | 29 | 0.6928 | 0.7852 |

This does not replace the Ultralytics mAP result. It is used for failure-mode interpretation because it produces per-image and per-category counts that can be grouped by metadata fields such as surface, viewpoint, occlusion, motion blur, clutter and scale band.

The analysis saves:

| File | Purpose |
|---|---|
| `/content/uavape_positive_only/E1_metadata_failure_mode_metrics_per_image.csv` | Per-image TP/FP/FN joined with metadata. |
| `/content/uavape_positive_only/E1_metadata_failure_mode_metrics_by_category.csv` | Aggregated precision, recall and F1 by metadata category. |
| `/content/uavape_positive_only/figures/E1_recall_by_metadata_failure_mode.png` | Recall stratified by metadata failure mode. |
| `/content/uavape_positive_only/figures/E1_f1_by_metadata_failure_mode.png` | F1 stratified by metadata failure mode. |

Discussion value:

- This analysis turns the metadata system into an evaluation instrument, not just an annotation feature.
- It can identify whether missed detections concentrate in specific conditions, such as tiny scale, oblique viewpoints, partial occlusion or higher clutter.
- Because much of the original metadata was imputed after an `unknown` logging bug, the metadata-sliced graphs should be reported as exploratory failure-mode analysis rather than definitive dataset statistics.

Expected post-training figures:

| Figure | Notes |
|---|---|
| PR curve | Precision-recall behaviour on held-out positives. |
| F1-confidence curve | Confidence threshold trade-off. |
| Precision-confidence curve | Precision threshold behaviour. |
| Recall-confidence curve | Recall threshold behaviour. |
| Confusion matrix | Basic test-set prediction summary. |
| Training metrics over epochs | Precision, recall, mAP50 and mAP50-95 curves. |

## Running Notes

- Colab file paths are session-local under `/content`; output figures and runs should be zipped or copied to Drive before ending the session.
- The first GPU check may show `nvidia-smi: command not found` if the runtime was not set to GPU. Restarting with a T4 GPU fixes this.
- For final reporting, keep generated figures from the stratified split, not the earlier random split.
