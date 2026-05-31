# Detection Methodology Flow

This note records the proposed object-detection methodology for UAVape. It is intended for the dissertation methods chapter and explains how the high-level supervised machine-learning pipeline maps onto the actual UAVape dataset engine and later YOLO training workflow.

## What This File Contains

This file contains:

1. **Figure A: Abstract UAVape detection methodology flowchart**
   - A clean dissertation-level pipeline.
   - This is the main figure to use in the detection methodology section.

2. **Table A: Mapping from abstract stages to UAVape implementation**
   - Explains what each abstract stage means inside the actual app and repository.

3. **Figure B: Expanded UAVape implementation flowchart**
   - A more detailed software/data-flow version.
   - Useful when describing the implemented system rather than the abstract methodology.

4. **Wording guidance**
   - Clarifies why UAVape should use "pre-processing and YOLO formatting" rather than "feature scaling".

## Recommended Main Methodology Figure

Use this as the main detection-methodology flowchart in the dissertation.

```mermaid
flowchart TD
  A["Raw image sources"] --> B["Curation and cleaning"]
  B --> C["Annotation and metadata"]
  C --> D["Pre-processing and YOLO formatting"]
  D --> E["Train / validation / test split"]
  E --> F["YOLO model selection and training"]
  F --> G["Evaluation"]
  G --> H["Error analysis"]
  H --> I["Dataset / model refinement"]
  I --> B
  I --> E
```

### Why This Is The Best Flowchart

This version is abstract enough for a dissertation figure, but still accurate to UAVape. It avoids app-specific implementation details such as `COCO master`, `review queue`, and `export_manifest.csv`, while still representing the real scientific process:

- prepare and clean data;
- label and describe the data;
- format it for object detection;
- split it for training and evaluation;
- train a detector;
- evaluate performance;
- analyse failure cases;
- refine the dataset and/or model.

This is the recommended version to place before the detailed detection methodology explanation.

## Table A: Mapping Abstract Stages To UAVape

| Abstract stage | UAVape implementation details |
| --- | --- |
| Raw image sources | Web-scraped vape images, manually collected images, negative images, hard negatives, and synthetic candidates. |
| Curation and cleaning | Deduplication, review queue, approve/reject decisions, positive/negative/hard-negative category assignment, synthetic cutout cleaning, and removal of unsuitable images. |
| Annotation and metadata | Human-reviewed vape annotations, SAM2-assisted boxes/masks, DINO+SAM2 AI draft proposals, and metadata fields such as surface, lighting, clutter, viewpoint, occlusion, blur, and condition. |
| Pre-processing and YOLO formatting | Conversion from accepted COCO annotations into YOLO label text files, image/label consistency checks, YOLO dataset structure, optional generated synthetic YOLO labels, and image resizing/augmentation handled during YOLO training. |
| Train / validation / test split | Split generated from the YOLO pool inside `experiments/ml/`; avoid duplicate leakage; ideally stratify by metadata/failure modes where dataset size allows. |
| YOLO model selection and training | Start with YOLO11n as a small baseline, then YOLO11s as a stronger baseline; optional YOLOv8n/YOLOv8s reference; train from pretrained weights. |
| Evaluation | Precision, recall, F1, mAP@50, mAP@50:95, inference speed, model size, and performance by metadata group. |
| Error analysis | Inspect false positives, false negatives, missed small vapes, hard-negative confusions, poor lighting, occlusion, scale failures, and background-specific failures. |
| Dataset / model refinement | Add more real images, improve labels, add hard negatives, tune synthetic ratio, adjust image size/epochs/confidence threshold, refine split strategy, and retrain. |

## Expanded UAVape Implementation Flowchart

This is the more detailed version. Use it when explaining the implemented app/data system rather than the abstract detection methodology.

```mermaid
flowchart TD
  A["Raw image sources"] --> B["Collect / ingest / deduplicate"]
  B --> C["Review: positives, negatives, hard negatives"]
  C --> D["Metadata enrichment"]
  D --> E["Annotation: human-reviewed boxes/masks"]
  E --> F["COCO master annotations"]
  F --> G["Audit and YOLO export pool"]
  G --> H["Train / validation / test split"]
  H --> I["YOLO training"]
  I --> J["Evaluation"]
  J --> K["Analyse and tune"]
  K --> C
  K --> H
```

## Relationship Between The Two Flowcharts

The two flowcharts describe the same process at different levels of abstraction.

| Dissertation-level stage | Expanded UAVape stage(s) |
| --- | --- |
| Raw image sources | Raw image sources |
| Curation and cleaning | Collect / ingest / deduplicate; review positives, negatives, and hard negatives |
| Annotation and metadata | Metadata enrichment; human-reviewed annotation; COCO master annotations |
| Pre-processing and YOLO formatting | Audit; COCO-to-YOLO export pool; synthetic YOLO label inclusion where promoted |
| Train / validation / test split | Train / validation / test split |
| YOLO model selection and training | YOLO training, including model and hyperparameter choices |
| Evaluation | Evaluation using detection metrics |
| Error analysis | Analyse false positives, false negatives, and failure modes |
| Dataset / model refinement | Loop back to curation, annotation, splitting, or training depending on the error source |

The abstract flowchart is better for the dissertation because it communicates the supervised detection methodology clearly. The expanded flowchart is better for explaining the built UAVape application and repository workflow.

## Wording Guidance: Pre-processing, Feature Scaling, Or YOLO Formatting

The reference diagram shown by the user includes a stage called `feature scaling`. That term is common in classical/tabular machine learning, where numerical columns are standardised or normalised before training.

For YOLO object detection, `feature scaling` is not the best wording. YOLO does internally handle image tensor normalisation, but the important project-level steps are:

- converting COCO annotations into YOLO label format;
- placing images and labels into the expected YOLO dataset structure;
- checking that labels and images match;
- resizing images during training;
- applying training-time augmentation;
- splitting data into train, validation, and test sets.

Recommended wording for UAVape:

> Pre-processing and YOLO formatting

This phrase is broad enough to include the required detection-data preparation steps without implying irrelevant tabular-ML feature scaling.

If a shorter version is needed, use:

> YOLO formatting and splitting

If a more detailed version is needed, use:

> Image resizing, augmentation, and YOLO label conversion

## Proposed Detection Experiment Ladder

The detection methodology should not begin with a large model leaderboard. UAVape should first establish a reliable, reproducible baseline.

Recommended ladder:

1. **Smoke test**
   - Use the current YOLO pool.
   - Train YOLO11n for a very small number of epochs.
   - Purpose: verify that export, split, training, and prediction work.
   - Do not report this as meaningful accuracy.

2. **Real-only baseline**
   - Train YOLO11n on a deliberate train/val/test split.
   - Report precision, recall, F1, mAP@50, and mAP@50:95.
   - Use this as the main baseline.

3. **Stronger YOLO baseline**
   - Train YOLO11s on the same split.
   - Compare speed/size/accuracy against YOLO11n.

4. **Hard-negative ablation**
   - Compare training with and without curated hard negatives.
   - Purpose: measure whether hard negatives reduce false positives.

5. **Synthetic-data ablation**
   - Compare real-only training against real plus promoted synthetic samples.
   - Keep test data real-only.
   - Purpose: measure whether synthetic data improves real-world detection rather than only synthetic performance.

6. **Failure-mode evaluation**
   - Group results by metadata fields such as surface, lighting, occlusion, clutter, viewpoint, scale band, and motion blur.
   - Purpose: make the dissertation contribution more specific than a single mAP number.

## Current Planned Dataset Strategy

The current detection plan is to train a **single-class vape detector** rather than a multi-class cigarette/person/vape detector. External datasets may contain classes such as `Cigarette`, `Person`, and `Vape`, but UAVape's target class is `vape`. Therefore, external datasets should be filtered or remapped so that:

- vape annotations are kept and remapped to YOLO class `0`;
- non-vape annotations such as cigarette/person are discarded as object labels;
- images with no vape annotations can optionally be kept as negative or hard-negative examples if they are useful and do not contain unlabelled vapes;
- each image keeps source/provenance metadata so later analysis can separate real, synthetic, external, and negative sources.

In this context, **provenance** means recording where each image came from and how it entered the training pool. Useful provenance fields include:

| Field | Example values | Purpose |
| --- | --- | --- |
| `source_type` | `uavape_real`, `synthetic`, `external`, `hard_negative` | Allows performance comparison by data source. |
| `source_dataset` | `UAVape`, `Roboflow Vape Smoke`, `synthetic_copy_paste` | Records the dataset or generation process. |
| `annotation_origin` | `human_coco`, `synthetic_generated`, `external_converted` | Explains how labels were produced. |
| `metadata_available` | `true`, `false` | Indicates whether metadata-based error analysis is possible. |
| `split` | `train`, `val`, `test` | Records experimental assignment. |

This is important because the final dataset will likely combine several sources:

- scraped and curated UAVape real images;
- human-reviewed UAVape vape annotations;
- promoted synthetic copy-paste images with automatic YOLO labels;
- external vape datasets converted into a single-class `vape` format;
- false-positive and hard-negative images containing vape-like objects but no vape label.

The recommended approach is **not** to blindly merge all data once. Instead, construct controlled dataset variants so the dissertation can measure which sources actually help.

## Planned Dataset Variants / Ablation Design

The proposed experiment should compare dataset variants such as:

| Variant | Training data | Validation data | Test data | Purpose |
| --- | --- | --- | --- | --- |
| A: Real-only baseline | UAVape real annotated images + real negatives | Real UAVape validation | Held-out real UAVape test | Establish baseline. |
| B: Real + external | Real UAVape + filtered external vape data | Real UAVape validation | Held-out real UAVape test | Test whether public external data improves real vape detection. |
| C: Real + synthetic | Real UAVape + promoted synthetic data | Real UAVape validation | Held-out real UAVape test | Test whether copy-paste synthetic data helps real detection. |
| D: Real + external + synthetic | Real UAVape + filtered external + promoted synthetic | Real UAVape validation | Held-out real UAVape test | Test combined data expansion. |

The held-out test set should ideally remain real UAVape imagery. This avoids accidentally reporting performance on synthetic or externally biased imagery as if it were real deployment performance.

Synthetic and external data can be included in training, but their value should be tested through these variants. If synthetic data improves validation and held-out real test performance, it supports the dissertation argument. If it does not help, the result is still useful because it shows the limits of synthetic augmentation.

## Planned Model And Tuning Strategy

The main model comparison should remain deliberately small and interpretable:

| Factor | Planned values | Reason |
| --- | --- | --- |
| Model size | YOLO11n, YOLO11s | Compare lightweight and slightly stronger detector. |
| Image size | 640, 960 | Test whether larger input resolution helps small/thin vape objects. |
| Epochs | Smoke tests: 3-10; final runs: 50-100 | Smoke tests validate the pipeline; final runs assess performance. |
| Batch size | Hardware-dependent | Used to fit memory, not treated as a main scientific variable. |
| Confidence threshold | Tuned on validation PR curve | Controls precision/recall trade-off for deployment. |

Advanced hyperparameter search methods such as grid search, random search, or Bayesian optimisation are relevant but should not dominate the project. A small controlled grid over model size, image size, and dataset variant is more transparent and dissertation-friendly. If time allows, a limited random search can be added later, but the core contribution should remain reproducible dataset construction and controlled ablation.

Ensembling is different from hyperparameter search. An ensemble combines predictions from multiple trained models. It may improve accuracy, but it is less aligned with the lightweight UAV deployment motivation and should be treated as optional future work rather than a core method.

K-fold cross-validation is also optional. It can improve reliability on small datasets, but it requires training the detector multiple times. For UAVape, a fixed train/validation/test split with a held-out real test set is more practical and easier to compare across real, external, and synthetic data variants.

Tiling should be considered only if final UAV images are high-resolution and the vape objects are too small for normal YOLO resizing. It can be discussed as a future improvement unless the final data clearly requires it.

## Planned Evaluation And Error Analysis

Final reporting should include:

- precision;
- recall;
- F1;
- mAP@50;
- mAP@50:95;
- confusion matrix;
- precision-recall curve;
- false-positive and false-negative examples;
- model size and inference time/FPS.

For UAVape, recall is important because missed vape litter reduces environmental monitoring coverage. Precision is also important because vape-like objects such as cigarette butts, pens, wrappers, and colourful litter can create false positives. The model should therefore be selected using the validation precision-recall trade-off rather than accuracy alone.

For metadata-enriched subsets, evaluation should be grouped by:

- `surface`;
- `lighting`;
- `background_clutter`;
- `condition`;
- `viewpoint`;
- `occlusion`;
- `motion_blur`;
- `scale_band`;
- `source_type`.

This turns model evaluation into a failure-mode analysis, allowing the dissertation to explain where detection works and where it fails rather than only reporting one aggregate mAP value.

## Immediate Implementation Plan

The next implementation step is to build the unified single-class YOLO dataset tooling:

1. Generate a larger synthetic set using the existing copy-paste generator, then review/promote only samples that look plausible.
2. Continue annotating real UAVape images so the real validation/test sets are meaningful.
3. Add external datasets, inspect their classes/licences, and convert only vape annotations into a single-class YOLO pool.
4. Add false-positive/hard-negative images as no-label YOLO images.
5. Build a dataset assembler script that creates dataset variants A-D with provenance manifests.
6. Update the detection notebook so it visualises source mix, class/source distribution, split composition, validation curves, final test tables, and metadata-based failure analysis.

For now, the dataset assembler should live in `experiments/ml/scripts/` because it is part of experiment construction rather than the core annotation app. Later, if the workflow proves useful, the same logic can be reflected in the application dataset/export pipeline so the UI can build named training variants such as `real_only`, `real_external`, `real_synthetic`, and `real_external_synthetic` directly from reviewed sources.

## Metrics To Report

Recommended main metrics:

- precision;
- recall;
- F1;
- mAP@50;
- mAP@50:95;
- false positives;
- false negatives.

Recommended supporting metrics:

- model size;
- inference time or FPS;
- performance by metadata/failure mode;
- qualitative error examples.

For UAVape, mAP@50 is useful because small objects can make exact box overlap difficult. mAP@50:95 should still be reported because it is the stricter COCO-style metric and penalises poor localisation.

## Dissertation Wording Seed

The following paragraph can be adapted directly:

The detection methodology followed a supervised object-detection workflow. Raw image sources were first curated and cleaned through deduplication, review, and class-stage assignment. Vape instances were then annotated and enriched with metadata describing visual and environmental failure modes. Accepted COCO annotations were converted into YOLO format, after which train, validation, and test splits were generated for model training. YOLO models were selected and trained from pretrained weights, then evaluated using precision, recall, F1, mAP@50, and mAP@50:95. False positives and false negatives were inspected to identify dataset or model weaknesses, allowing the pipeline to loop back into additional curation, annotation improvement, synthetic-data adjustment, or training-parameter refinement.

## Resume Checkpoint

When returning to detection methodology work, resume from this file and the planned ML scaffold in `experiments/ml/`.

One-sentence resume prompt:

> Resume the UAVape detection methodology from `docs/DETECTION_METHODOLOGY_FLOW.md`, using the abstract flowchart and implementation mapping table as the basis for the dissertation methods section.
