# UAVape ML And Dataset Evaluation Research Notes

These notes summarise how prior litter and UAV-litter studies build datasets, train models, and evaluate performance. They are methodology notes only. Do not treat this file as approval to train models, merge public datasets, or change UAVape's dataset engine.

Sources used:

- `s11042-026-21440-1.pdf`: UAV litter detection review paper
- `remotesensing-13-00965-v2.pdf`: UAVVaste paper
- `external_datasets/notes/dataset_notes.md`
- `experiments/dataset_inspection/dataset_unification_notes.md`
- current UAVape YOLO export and smoke-test scaffold

## 1. What Prior Papers/Datasets Evaluated

Prior litter datasets differ along several axes that matter for UAVape:

- viewpoint: controlled object photos, ground-level outdoor scenes, conveyor belt footage, UAV/aerial images
- taxonomy: material classes, generic litter, rubbish, bottles, marine trash, multiple litter categories, vape-specific objects
- annotation geometry: classification labels, standard bbox, polygon/mask, oriented bbox, RGB-D/depth masks
- model-readiness: class-folder datasets, COCO-like JSON, custom OBB formats, or conversion-required formats
- evaluation context: dataset-only benchmarking, UAV deployment, embedded inference, georeferencing, or cross-dataset transfer

### Prior Dataset / Model / Metric Comparison

| Dataset/study | UAV/non-UAV | Classes | Annotation format | Models tested / discussed | Split / training setup | Augmentation / pretraining | Metrics used | Best reported result / useful number | Limitations for UAVape |
|---|---|---|---|---|---|---|---|---|---|
| TrashNet | Non-UAV | glass, paper, cardboard, plastic, metal, trash | Image-level classification in class folders | Used by some later studies with YOLO-style detectors, but original dataset is classification-oriented | Original structure is not object-detection-ready | Could be weak pretraining/context only | Classification accuracy in original context; detection metrics only in derivative studies | Review table reports YOLOv5 mAP around 0.95 in one derivative detection setting, but this is not comparable to UAV micro-litter | Controlled white-background object photos; no boxes/masks; not UAV; not vape-specific |
| TACO | Non-UAV | 60 categories / 28 super-categories | COCO-like polygon masks / instance segmentation | Faster R-CNN, Mask R-CNN, YOLOv5 variants in reviewed comparisons | Official dataset has about 1,500 annotated images and 4,784 annotations; additional unannotated images exist | Transplanter/cut-paste style augmentation is discussed in TACO context | AP, AP50, recall, F1 in reviewed model tables | Review reports YOLOv5x on TACO around AP 48.4 / AP50 63.3 in one comparison; Mask R-CNN and Faster R-CNN lower in same table | Ground-level, broad taxonomy, not UAV; mapping to vape is weak except as augmentation/format reference |
| MJU-Waste | Non-UAV | single broad waste/litter class | Polygon masks, pixel-wise masks, RGB-D/depth | Used for segmentation/modality research; review discusses dataset more than a specific UAV model baseline | Review reports 60/10/30 train/val/test | RGB-D/depth modality; not directly transferable to UAV RGB | Segmentation metrics likely in source work; review frames as segmentation/depth dataset | Review reports 2,475 images and 2,525 instances | Controlled/lab-style imagery with people holding waste; weak direct UAV relevance |
| PlastOPol | Non-UAV outdoor | single litter class | Bounding boxes | Faster R-CNN, Mask R-CNN, YOLOv5x, YOLOv5s in reviewed comparisons | Public outdoor detection dataset; exact split should be inspected before training | Standard detector training; outdoor clutter gives useful visual comparison | AP, AP50, AR, F1 in review table | Review table reports YOLOv5x AP 71.1 / AP50 84.9; YOLOv5s AP 62.4 / AP50 79.9 | Outdoor but not UAV; generic litter rather than vape; no UAVape failure-mode metadata |
| ZeroWaste | Non-UAV industrial | cardboard, soft plastic, rigid plastic, metal | COCO-style polygon masks / detection + segmentation | Mask R-CNN and other segmentation/detection methods; source paper has industrial waste context | Review notes 65/15/20 train/val/test and 12 source video sequences | Industrial video-derived data; possible semi/self-supervised subsets | AP, AP50, AP75 in reviewed table | Review table reports Mask R-CNN AP 22.8 / AP50 34.9 / AP75 24.4 | Conveyor belt domain shift is large; useful for domain-shift discussion, not direct UAVape training |
| UAV-BD / BDW | UAV | plastic bottle / bottle-like litter | Oriented bounding boxes | Faster R-CNN, YOLOv2, SSD, RRPN for OBB | Review reports 64/16/20 train/val/test; also notes an 80/20 split in one model discussion | UAV tiling/cropping; OBB model comparison | accuracy, AP@0.5 | Review notes Faster R-CNN accuracy about 90%, YOLOv2 about 77%, RRPN AP@0.5 about 0.886 | Bottle class is related but not vape; OBB differs from UAVape bbox/polygon flow; taxonomy still not vape-specific |
| UAVVaste | UAV | single class `rubbish` | COCO bbox + segmentation polygons | YOLOv3, YOLOv4, YOLOv4-CSP, YOLOv4-tiny variants, EfficientDet-d1/d3, MobileNetV2 SSD | Paper/review: 772 images, 3,716 annotations; inspected current local JSON has 3,718; original split file present | COCO-pretrained transfer learning; anchor-box adaptation via k-means IoU because COCO object sizes differ | COCO-style mAP variants, mAP@50, mAP@50:95, size-specific AP/recall, FPS/ATPI | YOLOv4 FP32 mAP@50 0.785 and mAP@50:95 0.476; small-object mAP@50:95 0.282; YOLOv4 FP16 nearly identical at mAP@50 0.784 | Closest UAV generic litter baseline, but class is generic rubbish; no UAVape failure-mode metadata |
| HAIDA | UAV | review reports garbage and bottles/plastic classes | exact format to inspect | YOLOv4-Tiny-3l | Details limited in review; multiple quantization configurations for hardware | Hardware-oriented optimization | AP@0.5, likely inference performance | Review reports AP@0.5 above 70% | Marine/coastal context, exact format not yet inspected, limited training/evaluation detail |
| SODA | UAV | drink can, clear plastic bottle, glass bottle, other plastic bottle, drink carton, glass jar | Polygon annotations | YOLOv5, YOLOv8, Faster R-CNN | Altitude-aware experiments: separate altitude-specific models vs one model trained across all altitudes | Altitude-stratified training comparison; object classes can be merged | mAP@0.5, AP by class/altitude | Review reports YOLOv8 mAP@0.5 89.4% at 5m with all-altitude training and 71.3% at 30m, compared with 43.7% for altitude-specific training at 30m; Faster R-CNN 31.7% at 30m in one comparison | Highly relevant UAV small-object dataset, but not vape-specific and needs taxonomy mapping |

## 2. UAVVaste Implementation Details

UAVVaste is the closest inspected public dataset to UAVape's UAV/aerial litter goal, but it remains generic rubbish rather than vape-specific hazardous micro-litter.

### Dataset Construction

- The UAVVaste paper introduces a dedicated aerial rubbish detection dataset because COCO and ground-level trash datasets do not represent the small object sizes and UAV viewpoints needed for aerial litter detection.
- The paper reports 772 images and 3,716 hand-labelled rubbish annotations in urban and natural environments such as streets, parks, and lawns.
- The local/current dataset inspected in this repo contains 772 local images, 772 COCO image records, and 3,718 annotations. This small count discrepancy should be treated as a dataset-version/source discrepancy.
- UAVVaste is publicly available in COCO format with bounding boxes and segmentation masks/polygons.
- The dataset was inspired partly by TACO, but the paper argues TACO objects are larger and captured from a near-earth/ground-level perspective, which makes TACO less suitable for aerial trash detection.

### Transfer Learning And Training

- UAVVaste uses transfer learning from models pretrained on COCO.
- The paper explicitly notes that COCO object sizes differ from UAVVaste objects, so anchor boxes were adapted to UAVVaste using k-means clustering with IoU as a metric, following YOLOv2-style anchor generation.
- Models tested include:
  - YOLOv4
  - YOLOv3
  - YOLOv4-CSP
  - YOLOv4-tiny-3l
  - YOLOv4-tiny
  - YOLOv3-tiny
  - EfficientDet-d1
  - EfficientDet-d3
  - MobileNetV2 SSD
- The review summarises UAVVaste as using lightweight object detectors including YOLOv3, YOLOv4, EfficientDet-d3, and MobileNetV2-SSD.

### Metrics Used

UAVVaste uses COCO-style evaluation with `cocoeval`, selecting metrics that are especially meaningful for aerial small-object detection:

- `M1`: mAP@50, treated as the main detection-quality metric because the goal is often to detect/map the object, and strict overlap can be difficult for tiny objects.
- `M2`: mAP@[.50:.95], the stricter COCO-style averaged IoU metric.
- `M3`, `M4`, `M5`: mAP@[.50:.95] by object size:
  - small: longer bbox side under 32 px
  - medium: 32-96 px
  - large: over 96 px
- `M6`, `M7`, `M8`: recall values corresponding to the same small/medium/large object groups.

Useful reported UAVVaste accuracy values:

| Model / representation | mAP@50 | mAP@50:95 | Small-object mAP@50:95 | Notes |
|---|---:|---:|---:|---|
| YOLOv4 FP32 | 0.785 | 0.476 | 0.282 | Best main metric in the paper table |
| YOLOv4 FP16 | 0.784 | 0.473 | 0.280 | Nearly no accuracy loss from FP16 |
| YOLOv3 FP32 | 0.694 | 0.342 | 0.152 | Older YOLO baseline |
| YOLOv4-CSP FP32 | 0.736 | 0.424 | 0.219 | Worse than expected on this domain |
| YOLOv4-tiny-3l FP32 | 0.615 | 0.336 | 0.137 | Lighter/faster model |
| EfficientDet-d3 FP32 | 0.751 | 0.440 | 0.150 | Higher recall in some categories, but slower |
| MobileNetV2 SSD FP32 | 0.545 | 0.255 | 0.068 | Lightweight but less accurate |

### Embedded / Edge Hardware Testing

The UAVVaste paper evaluates deployment, not only dataset accuracy:

- Nvidia Jetson Xavier NX
- Raspberry Pi 4
- Google Coral USB TPU
- Intel Neural Compute Stick 2
- FP32, FP16, and INT8 variants where possible
- TensorRT/OpenVINO/accelerator-specific compilation where relevant

Useful reported Xavier NX speed values:

| Model / representation | Average time per inference | FPS |
|---|---:|---:|
| YOLOv4 FP32 | 0.1868 s | 5.352 |
| YOLOv4 FP16 | 0.0519 s | 19.262 |
| YOLOv4 INT8 | 0.0288 s | 34.709 |
| YOLOv4-tiny FP16 | 0.0076 s | 132.245 |
| YOLOv3-tiny INT8 | 0.0045 s | 222.589 |
| EfficientDet-d3 FP32 | 0.3547 s | 2.819 |

Interpretation:

- FP16 gives major speed improvements on Xavier NX with little accuracy loss.
- INT8 is faster but can severely degrade accuracy.
- Tiny YOLO variants can be very fast but may lose recall.
- Larger models can be more accurate but may not meet onboard UAV constraints.

### Georeferencing / Camera Calibration

UAVVaste frames aerial litter detection as an "eye in the sky" sensor:

- Detections are intended to be placed onto a map using UAV onboard sensors.
- GPS/GNSS, altimeter, compass, camera field of view, image dimensions, and camera calibration are used to estimate real-world object location.
- The method assumes the camera points vertically downward/nadir.
- Camera calibration is needed to remove lens distortion and correctly relate image-plane coordinates to world coordinates.
- The paper notes that more precise altitude sensing can improve localisation precision.

This matters for UAVape because it shows that UAV litter datasets can be evaluated not only by detection mAP, but also by whether the pipeline can support practical field deployment and follow-up collection.

### UAVVaste Limitations And Future Work

- Dataset size is still modest compared with general object-detection datasets.
- Generic `rubbish` taxonomy does not identify specific hazardous objects such as disposable vapes.
- The paper notes future work to extend dataset variety.
- The paper suggests synthetic data generation through object pasting and blending into natural scenes.
- Tiling / splitting images can help detect small objects but requires post-processing to avoid duplicate detections and split-object issues.
- Lower recall for certain object-size groups suggests that size-aware evaluation matters.

## 3. Metrics Comparison

### Metric Definitions

| Metric | Meaning | Why it matters for UAVape |
|---|---|---|
| Precision | Of all predicted vape detections, how many are correct. `TP / (TP + FP)` | High precision means fewer false alarms on random litter, wrappers, sticks, or hard negatives. |
| Recall | Of all real vape objects, how many were found. `TP / (TP + FN)` | High recall matters if missing hazardous vape litter is costly. |
| F1 score | Harmonic mean of precision and recall | Useful single summary when precision/recall trade off. |
| IoU | Overlap between predicted and ground-truth box/mask | Determines whether a detection counts as correct. |
| AP | Area under the precision-recall curve for one class | Standard object-detection quality metric. |
| mAP@50 | Mean AP at IoU 0.50 | More forgiving; useful for small objects where exact box alignment is hard. |
| mAP@50:95 | Mean AP averaged across IoU 0.50 to 0.95 | Stricter COCO-style metric; penalizes poor localization. |
| False positives | Predicted vape where there is no vape | Critical for hard-negative evaluation. |
| False negatives | Missed vape objects | Critical for safety/environmental detection claims. |
| Inference time / FPS | Runtime per image or frames per second | Relevant if UAVape later moves toward UAV/field deployment. |
| Model size | Weight/checkpoint size and/or parameter count | Relevant for edge deployment and reproducibility. |
| Performance by metadata | Metrics grouped by surface, lighting, occlusion, clutter, condition, scale, viewpoint, blur | Core UAVape dissertation contribution: failure-mode-aware evaluation. |

### UAVape Recommended Metrics

| Metric | Report? | Stage | Notes |
|---|---|---|---|
| Precision | Yes | Baseline onward | Report overall and by failure mode. |
| Recall | Yes | Baseline onward | Especially important for missed vapes. |
| F1 | Yes | Baseline onward | Helpful for compact comparison, but do not use alone. |
| mAP@50 | Yes | Baseline onward | Main comparable object-detection metric; aligns with prior UAV litter studies. |
| mAP@50:95 | Yes | Baseline onward | Stricter COCO-style metric; use alongside mAP@50. |
| False positives | Yes | Hard-negative ablation onward | Count and inspect examples. |
| False negatives | Yes | Baseline onward | Count and inspect examples. |
| Inference time / FPS | Yes | After stable baseline | Report on local Mac first; embedded testing is optional/later. |
| Model size | Yes | Baseline onward | Include `.pt` size and model family. |
| Failure-mode breakdown | Yes | Once metadata coverage is sufficient | Surface, lighting, occlusion, clutter, condition, scale_band, viewpoint, motion_blur. |

Recommended reporting pattern:

1. Overall detection metrics: precision, recall, F1, mAP@50, mAP@50:95.
2. Operational metrics: inference time/FPS, model size.
3. Error analysis: false positives, false negatives, example thumbnails.
4. Failure-mode metrics: grouped by metadata fields.
5. Dataset balance: number of positives, clean negatives, hard negatives, annotation count, split counts.

## 4. Model Choices For UAVape

Start with a small model ladder:

| Model | Role | Why |
|---|---|---|
| YOLO11n | Smoke test and first baseline | Small, fast, easy to iterate; good for checking pipeline and low-cost baseline. |
| YOLO11s | Stronger baseline | More capacity than nano while still practical. |
| YOLOv8n / YOLOv8s | Optional reference | Useful if you want a familiar YOLO generation comparison or to align with recent litter papers using YOLOv8. |
| RT-DETR | Later optional | Transformer-style detector could be interesting, but should wait until the dataset and YOLO baselines are stable. |

Do not test too many models initially. The dataset and evaluation protocol matter more than a long leaderboard. A compact ladder is easier to defend:

- it controls scope
- it keeps experiments reproducible
- it reduces the risk of overfitting model choice to a tiny dataset
- it leaves time for more important UAVape-specific analysis, especially hard negatives and failure-mode breakdowns

## 5. Tunable Training Variables

| Variable | Example values | Why tune it | When to tune |
|---|---|---|---|
| Epochs | 3-5 smoke; 50-200 real | Controls training duration and convergence | Smoke test first, then baseline once dataset is larger. |
| Image size (`imgsz`) | 640, 960, 1280 | Small vapes may need higher resolution | After baseline. |
| Batch size | 2, 4, 8, auto/numeric depending Ultralytics version | Affects memory and stability | Tune based on hardware. |
| Model size | YOLO11n, YOLO11s, optional YOLOv8n/s | Speed/accuracy tradeoff | Baseline ladder. |
| Augmentation settings | mosaic, scale, HSV, flips, copy-paste later | Helps generalization but can distort small objects | After clean baseline. |
| Train/val/test split ratio | 70/20/10, 80/10/10, stratified | Affects evaluation reliability | Before real baseline. |
| Confidence threshold | 0.1-0.5 | Controls FP/FN tradeoff at inference | Evaluation/error analysis. |
| IoU threshold | 0.5 and 0.5:0.95 | Determines match strictness | Always report standard values. |
| Hard negatives included/excluded | positives only, positives + negatives, positives + hard negatives | Tests false-positive reduction | Dedicated ablation. |
| Transfer route | COCO -> UAVape vs COCO -> UAVVaste -> UAVape | Tests aerial-litter transfer | After baseline. |
| Class handling | vape only; public generic litter mapped cautiously | Prevents bad taxonomy merges | Public dataset experiments only. |
| Metadata stratification | by surface/lighting/occlusion/etc. | Reveals failure modes | Once metadata coverage is adequate. |

## 6. Proposed UAVape Experiment Ladder

| Stage | Experiment | Dataset/input | Model(s) | Metrics | Purpose |
|---|---|---|---|---|---|
| A | Smoke test | Current tiny UAVape YOLO pool | YOLO11n, 3-5 epochs | Training completes, prediction runs, split exists | Pipeline verification only. No accuracy claims. |
| B | UAVape baseline | Larger UAVape split | YOLO11n, YOLO11s | precision, recall, F1, mAP@50, mAP@50:95 | Establish basic vape detector baseline. |
| C | Image-size test | Same fixed split | Best baseline model at 640 vs 960/1280 | mAP, recall, inference time | Test whether higher resolution helps small vape detection. |
| D | Hard-negative ablation | positives + clean negatives vs positives + clean negatives + hard negatives | YOLO11n/s | FP count, precision, recall, mAP | Test whether hard negatives reduce false alarms. |
| E | Transfer learning test | COCO -> UAVape vs COCO -> UAVVaste -> UAVape | YOLO11n first, YOLO11s if useful | mAP, recall, failure modes | Test whether generic UAV litter helps aerial features despite weak vape specificity. |
| F | Failure-mode evaluation | Final/selected model and metadata-covered test set | Best compact model | metrics by surface, lighting, occlusion, clutter, condition, scale_band, viewpoint, motion_blur | Dissertation-specific analysis of where the detector fails. |

### A. Smoke Test

- Use the current UAVape annotated dataset.
- Use YOLO11n.
- Train 3-5 epochs.
- Goal: verify `COCO -> YOLO pool -> split -> train -> predict`.
- Do not report as meaningful accuracy.

Current smoke-test state:

- YOLO pool: 12 images, 12 label files, 19 boxes.
- Smoke split: 8 train images, 2 validation images, 2 test images.
- First smoke training completed with YOLO11n for 3 epochs.
- Prediction produced 0 detections on the tiny test split.
- This is acceptable because the dataset is far too small for meaningful training.

### B. UAVape Baseline

- Use a fixed split generated from the unsplit YOLO pool.
- Compare YOLO11n and YOLO11s.
- Report mAP@50, mAP@50:95, precision, recall, F1, FP/FN counts.
- Keep all hyperparameters fixed except model size.

### C. Image-Size Test

- Disposable vapes may be small, thin, or partially occluded.
- Test 640 against 960 or 1280 if hardware allows.
- Report both detection metrics and inference time.
- Higher image size may improve recall but increase training/inference cost.

### D. Hard-Negative Ablation

Compare:

1. positives + clean negatives
2. positives + clean negatives + hard negatives

Expected value:

- Hard negatives should reduce false positives on objects such as pens, wrappers, sticks, cables, batteries, and other small litter that resembles vape devices.
- If recall drops, report the tradeoff clearly.

### E. Transfer Learning Test

Compare:

1. COCO-pretrained YOLO -> UAVape
2. COCO-pretrained YOLO -> UAVVaste -> UAVape

Interpretation:

- UAVVaste may help with aerial litter features: small object scale, outdoor clutter, UAV viewpoint, and generic rubbish appearance.
- UAVVaste may not help vape specificity because its class is generic `rubbish`, not `vape`.
- Do not blindly merge UAVVaste annotations into UAVape. Preserve provenance and use transfer/fine-tuning as a controlled experiment.

### F. Failure-Mode Evaluation

Report performance grouped by:

- `surface`
- `lighting`
- `occlusion`
- `background_clutter`
- `condition`
- `scale_band`
- `viewpoint`
- `motion_blur`

This is central to UAVape's research contribution. Even if final mAP is modest, a failure-mode-aware dataset can show which visual conditions limit vape detection.

## 7. What UAVape Should Claim

Use careful dissertation wording:

- The first YOLO smoke test is not a meaningful accuracy result.
- It verifies that the ML pipeline works end-to-end: COCO annotations -> YOLO annotation pool -> train/val/test split -> YOLO training -> prediction outputs.
- Real evaluation requires more annotated images, a fixed split strategy, and enough positives/hard negatives to make precision/recall meaningful.
- UAVape's contribution is not only final mAP. It is the design and implementation of a dataset construction pipeline for vape-specific hazardous micro-litter.
- UAVape adds failure-mode metadata that most public litter datasets do not provide.
- UAVape enables evaluation by surface, lighting, occlusion, clutter, object condition, scale, viewpoint, and blur.
- UAVape is not a physical cleaning robot. It is upstream perception and decision-support infrastructure: the future layer can convert detections into map points, heatmaps, evidence crops, cleanup statuses, and task lists for human cleanup teams or future robotic systems.
- Public datasets such as UAVVaste and SODA are useful for comparison and transfer-learning experiments, but not automatic merging because their taxonomies and viewpoints differ.

Suggested wording:

> The initial YOLO run is a smoke test rather than a performance experiment. It demonstrates that UAVape's annotation pipeline can produce model-readable YOLO data and that the training/evaluation toolchain is operational. Meaningful performance claims are deferred until the dataset contains sufficient annotated positives, negatives, and hard negatives, and until evaluation can be stratified by UAVape's failure-mode metadata.

Another useful wording:

> UAVape's design contribution is not limited to object-detection accuracy. It provides a reproducible dataset construction engine linking web collection, curation, SAM-assisted COCO annotation, YOLO export, and failure-mode-aware evaluation for disposable vape litter.

And for the later operational layer:

> UAVape should be framed as perception and decision-support infrastructure rather than a cleaning robot. A trained detector can produce geolocated evidence points and litter-density heatmaps that help councils, facilities teams, cleaners, environmental monitoring companies, or future robots prioritise cleanup interventions.

## 8. Output Tables

### Prior Dataset / Model / Metric Comparison Table

See Section 1.

### Metric Definitions Table

See Section 3.

### UAVape Recommended Metrics Table

See Section 3.

### Tunable Hyperparameters Table

See Section 5.

### Proposed Experiment Ladder Table

See Section 6.

## Immediate Next Steps Before Real Training

1. Continue annotating curated positive images until there are enough vape instances for a stable split.
2. Curate clean negatives and hard negatives.
3. Improve metadata coverage for positives and hard negatives.
4. Decide a fixed split strategy, preferably stratified by image/source and possibly by metadata fields where counts allow.
5. Run YOLO11n/YOLO11s baselines only after the dataset is large enough.
6. Keep all public dataset use provenance-aware and license-checked.
