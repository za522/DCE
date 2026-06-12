# UAVape Engine Validation Metrics

This note defines the metrics used to validate whether UAVape works as a dataset construction engine, not only as a YOLO training pipeline. The aim is to show that the system improves annotation speed, preserves human review, makes AI assistance measurable, and produces auditable YOLO-ready data.

## 1. Dataset Construction Coverage

These metrics show whether the engine creates a usable dataset from fragmented sources.

| Metric | Calculation | Purpose |
|---|---|---|
| Curated positive count | number of images approved as vape-positive | Measures real positive dataset growth. |
| Hard-negative count | number of non-vape lookalike images approved as hard negatives | Measures false-positive training coverage. |
| Annotated positive count | curated positives with at least one accepted COCO annotation | Measures annotation completion. |
| Unannotated positive count | curated positives without accepted COCO annotation | Shows remaining annotation workload. |
| Synthetic generated count | generated synthetic YOLO images | Measures synthetic data production. |
| Synthetic promoted count | generated synthetic images accepted into promoted pool | Measures usable synthetic yield. |
| Synthetic rejection count | generated synthetic images rejected by review | Measures quality-control filtering. |
| External vape-only count | external images retained after filtering/remapping/deduplication | Measures additional training-source coverage. |

These counts validate that UAVape separates candidate data from training-ready data, rather than treating every collected image as valid by default.

## 2. SAM2 Annotation Assistance

SAM2 is evaluated as a human-in-the-loop annotation assistant. The key distinction is between model capability and workflow friction.

### First-Click Accuracy

First-Click Accuracy measures whether the first SAM2 click produced a usable annotation without correction.

```latex
\text{FCA} = \left( 1 - \frac{N_{rc}}{N} \right) \times 100
```

Where:

| Symbol | Meaning |
|---|---|
| `N` | number of finalized SAM2-assisted annotations |
| `N_rc` | number of finalized annotations requiring at least one corrective click or edit |

This measures strict first-attempt SAM2 usefulness. It should not be called absolute annotation accuracy, because final correctness is still established by human acceptance.

### Interaction Efficiency

Interaction efficiency measures the total correction burden, not just whether correction happened.

```latex
E = \left( \frac{N}{N + R} \right) \times 100
```

Where:

| Symbol | Meaning |
|---|---|
| `N` | number of finalized SAM2-assisted annotations |
| `R` | cumulative correction events before or after acceptance |

Correction events should include:

- re-clicking after a poor proposal;
- shift-click refinement;
- clearing or deleting a proposal;
- deleting an accepted SAM2 annotation;
- polygon/node edits after SAM2 output.

Correction events should not include the first click, pressing Enter to accept, moving to the next image, or metadata editing.

### Current Engine Logging

UAVape currently logs SAM2 proposal events in `data/metadata/sam2_review_log.jsonl`. This supports:

| Metric | Meaning |
|---|---|
| proposals created | number of SAM2 proposal attempts |
| proposals accepted | number accepted into COCO |
| proposal accept rate | accepted proposals / created proposals |
| proposal rework rate | rejected, cleared, or deleted proposals / created proposals |

For the final FCA equation, the next refinement is to attach a session-level correction history to each accepted annotation, so every final annotation can be classified as `first_click_success = true/false`.

## 3. Annotation Time Reduction

Timing validates DR6: reducing annotation time compared with manual polygon annotation.

### Mean Annotation Time

```latex
t_{avg} = \frac{T_{total}}{N}
```

Where:

| Symbol | Meaning |
|---|---|
| `T_total` | total annotation-session time |
| `N` | number of finalized annotations |

### Time Reduction

```latex
TR = \left( 1 - \frac{t_{SAM}}{t_{manual}} \right) \times 100
```

Where:

| Symbol | Meaning |
|---|---|
| `t_SAM` | average time per annotation using SAM2-assisted workflow |
| `t_manual` | average time per annotation using manual polygon tracing |

The engine now displays a batch/session timer in the annotation sidebar. For a formal dissertation result, the same batch size and image difficulty should be annotated once manually and once with SAM2 assistance, then compared using the equations above.

## 4. Metadata Suggestion Reliability

Metadata suggestions are evaluated as AI-human agreement, not autonomous ground truth. The human-reviewed metadata value is treated as the reference label.

| Metric | Calculation | Purpose |
|---|---|---|
| Field agreement rate | unchanged AI-suggested fields / reviewed fields | Measures how often AI suggestions were accepted. |
| Field correction rate | changed AI-suggested fields / reviewed fields | Measures how often human correction was needed. |
| Image-level change rate | images with at least one changed field / images reviewed | Measures whether AI suggestions were fully accepted per image. |
| Per-field reliability | agreement rate grouped by metadata field | Shows which metadata categories are trustworthy. |
| Changed-field ranking | count of corrections by field | Identifies weak AI metadata categories. |

Tracked fields:

- `surface`
- `lighting`
- `background_clutter`
- `condition`
- `viewpoint`
- `occlusion`
- `motion_blur`
- `scale_band`

UAVape stores AI suggestion versus human final value in `data/metadata/metadata_ai_review_log.jsonl`. This makes the metadata workflow defensible because AI suggestions are draft-only and every correction is measurable.

## 5. Hard-Negative Metadata

Hard negatives should receive failure-mode metadata because they are central to false-positive analysis. A hard negative is not a vape annotation target, but it can still describe surface, lighting, clutter, viewpoint and blur.

Clean negatives do not need full metadata by default, because they are less informative for vape-specific failure analysis. The priority is:

1. positives;
2. hard negatives;
3. clean negatives only if needed for a specific later experiment.

## 6. AI Draft Proposal Review

DINO + SAM2 draft proposals are evaluated separately from SAM2 point-click annotation.

| Metric | Purpose |
|---|---|
| DINO raw proposal count | Measures how often DINO finds candidate vape boxes. |
| DINO proposal score distribution | Shows how threshold settings affect candidate quality. |
| SAM2 draft mask count | Measures how many DINO boxes become mask proposals. |
| AI draft accept rate | accepted draft masks / generated draft masks. |
| AI draft rejection rate | rejected draft masks / generated draft masks. |

This validates the AI mode as a proposal helper, not as an automatic labeller. COCO changes only after manual acceptance.

## 7. Export And Audit Validity

Export metrics validate that the dataset can actually be used by YOLO.

| Metric | Purpose |
|---|---|
| COCO image count | Number of images in the real COCO source of truth. |
| COCO annotation count | Number of accepted real annotations. |
| YOLO label file count | Confirms exported labels exist. |
| YOLO box count | Confirms annotations converted into YOLO rows. |
| empty hard-negative labels | Confirms hard negatives are included without vape boxes. |
| duplicate audit count | Flags repeated images before training. |
| malformed label count | Flags invalid YOLO rows. |
| missing image/label count | Confirms export integrity. |

These metrics prove that the engine is not only collecting images but producing a valid training pool.

## 8. Model Evaluation Metrics

These are downstream YOLO metrics, not dataset-engine metrics, but they are needed to validate whether the constructed dataset supports detection.

| Metric | Purpose |
|---|---|
| precision | Measures false-positive control. |
| recall | Measures missed-vape control. |
| F1 | Balances precision and recall. |
| mAP@50 | Standard detection benchmark at IoU 0.5. |
| mAP@50:95 | Stricter COCO-style localisation quality. |
| confusion matrix | Shows false positives and missed detections. |
| precision-recall curve | Supports threshold selection. |
| inference speed / FPS | Measures deployment readiness. |
| model size | Measures lightweight suitability. |

For UAVape, recall is important because missing hazardous vape litter is costly, but precision is also critical because vapes visually resemble pens, lighters, batteries and other elongated objects.

## 9. Stratified Failure Analysis

The metadata layer allows model results to be broken down by condition rather than reported as one headline number.

Useful stratifications:

- surface;
- lighting;
- clutter;
- condition;
- viewpoint;
- occlusion;
- motion blur;
- scale band;
- source type: real, external, synthetic, hard negative;
- background source: uploaded, scraped, UAVVaste drone frame.

This is important because a single mAP value cannot show whether the model fails mostly on small vapes, cluttered backgrounds, shadows, occlusions or specific surfaces.

## 10. Recommended Dissertation Validation Set

The core validation story should use a small number of high-signal metrics:

| Requirement / claim | Best metric evidence |
|---|---|
| Dataset engine creates usable data | curated count, annotated count, YOLO export integrity |
| SAM2 reduces annotation friction | FCA, interaction efficiency, mean annotation time, time reduction |
| AI metadata helps but remains human-reviewed | AI-human agreement, correction rate, per-field reliability |
| Synthetic data is controlled | generated/promoted/rejected counts, source manifest |
| Hard negatives reduce false positives | precision, FP examples, hard-negative evaluation subset |
| Dataset supports UAV-style detection | scale-band distribution, UAV-like synthetic subset, mAP/recall by small object scale |
| Final model is deployable | mAP, recall, precision, FPS, model size |

The strongest framing is that UAVape validates three layers independently: data construction quality, annotation/metadata workflow efficiency, and downstream detector performance.
