# UAVape V2 Method Benchmark From Adjacent Detection Literature

This is a working methodology-benchmark note, not dissertation prose. It re-reads the existing literature notes as source material and compares the completed UAVape V2 experiment against adjacent vape, cigarette, smoking, UAV litter and object-detection studies.

The purpose is not to force V2 to look good. The purpose is to identify what V2 did defensibly, what it did weakly, and what further ablation-specific literature is needed before deciding whether to keep V2, rerun missing artifacts, or design V3.

## Current UAVape V2 Baseline For Comparison

### V2 Experiment Actually Run

| Dissertation label | Colab/run label | Training data | Validation/test data | Official test mAP50-95 |
|---|---|---|---|---:|
| E1 | `E1_real_positive_only` | Real positives | Fixed mixed real positives + hard negatives | 0.488 |
| E2 | `E2_real_positive_hardneg` | Real positives + hard negatives | Fixed mixed real positives + hard negatives | 0.561 |
| E3 | `E3_real_hardneg_scraped` | Real positives + hard negatives + scraped positives | Fixed mixed real positives + hard negatives | 0.542 |
| E4 | `E5_real_hardneg_synthetic` | Real positives + hard negatives + synthetic positives | Fixed mixed real positives + hard negatives | 0.494 |
| E5 | `E4_real_hardneg_scraped_synthetic` | Real positives + hard negatives + scraped positives + synthetic positives | Fixed mixed real positives + hard negatives | 0.542 |

### V2 Design Choices

| Choice | What V2 did |
|---|---|
| Detector | YOLOv10n pretrained weights. |
| Image size | 960. |
| Epochs/patience | 100 max epochs, patience 20. |
| Checkpoint rule | Official `best.pt` selected by validation mAP50-95. |
| Test set | Fixed mixed real test: 80 positive images, 63 hard negatives, 143 images total, 135 boxes. |
| Validation set | Fixed mixed real validation: 57 positive images, 45 hard negatives, 102 images total, 63 boxes. |
| External/synthetic policy | Scraped and synthetic positives used only for training, not validation/test. |
| V2 correction over V1 | V1 validation/test had mismatched hard-negative proportions; V2 matched validation/test as the same type of mixed real exam. |
| Missing artifact limitation | E1-E3 run folders were lost from Colab `/content` because model artifacts were not backed up to Google Drive. Numeric outputs survive in tables, but full post-training plots/prediction-level analysis require rerun or recovery. |

### V2 Main Concern

E2 performed best, but E2 is also the model whose training source types most closely match validation/test: real positives plus hard negatives. This does not automatically invalidate V2. It changes the claim.

Defensible narrow claim:

> Under a fixed real-positive plus hard-negative evaluation protocol, the most domain-matched training recipe, real positives plus hard negatives, performed best.

Not yet defensible broader claim:

> Scraped or synthetic positives are generally ineffective for vape detection.

The distinction matters because adjacent UAV/litter literature repeatedly warns that viewpoint, object scale and domain match strongly affect detection performance.

## Source-By-Source Method Benchmark

### 1. UAVVaste: UAV Litter Detection And Edge Deployment

| Field | Method details extracted from notes |
|---|---|
| Task | Detect and localise generic rubbish/litter in low-altitude UAV imagery, then map detections for pickup planning. |
| Why it matters for UAVape | Closest end-to-end precedent for UAV litter detection, small objects, edge inference and georeferencing. |
| Dataset | 772 UAV images; about 3,716 reported annotations, with local inspected version showing 3,718 annotations. |
| Annotation | COCO-style bounding boxes and segmentation masks/polygons; single generic class `rubbish/litter`. |
| Domain argument | COCO/TACO-style data do not match UAV litter scale or aerial viewpoint. UAVVaste explicitly motivates target-domain data. |
| Object scale | Compared UAVVaste object sizes with general datasets; reports small/medium/large AP/recall. |
| Split | Dataset has original train/validation/test distribution file, but exact ratio was not preserved in current notes. |
| Pretraining | COCO-pretrained models fine-tuned on UAVVaste. |
| Anchor adaptation | For YOLOv3/v4-style models, used k-means anchor generation with IoU because COCO anchors differ from aerial litter boxes. |
| Models | YOLOv4, YOLOv3, YOLOv4-CSP, YOLOv4-tiny-3l, YOLOv4-tiny, YOLOv3-tiny, EfficientDet-d1/d3, MobileNetV2 SSD. |
| Metrics | mAP@50, mAP@50:95, AP by object size, recall by object size, inference time/FPS. |
| Main reported accuracy | YOLOv4 FP32: mAP@50 0.785, mAP@50:95 0.476, small-object mAP@50:95 0.282. |
| Deployment | Tested Xavier NX, Raspberry Pi 4, Coral USB TPU, Intel Neural Compute Stick 2. |
| Precision/quantisation | FP16 on Xavier NX gave speedup with little accuracy loss; INT8 could be faster but harmful. |
| Speed example | YOLOv4 FP16 on Xavier NX: about 0.0519 s/inference, 19.262 FPS. |
| Georeferencing | Used UAV sensors/camera geometry to map detections to ground coordinates, assuming nadir camera. |
| Synthetic/tiling | Synthetic object pasting/blending and tiling discussed as future work, especially for high altitude/small objects. |

My interpretation for UAVape:

UAVVaste strongly supports keeping a real target-domain test set and reporting object-scale behaviour. It also shows that mAP50 and mAP50:95 can tell different stories: YOLOv4 mAP50 was high, but mAP50:95 and small-object mAP were much lower. This is directly relevant to UAVape, where small vape boxes make strict localisation difficult.

UAVVaste does not prove that external training data should help. In fact, its motivation suggests the opposite risk: general datasets may not match UAV litter scale or viewpoint. This supports the possibility that UAVape E3/E4/E5 underperformed E2 because scraped/synthetic positives shifted the training distribution away from the real hard-negative test domain.

What UAVape V2 did similarly:

- used transfer learning;
- used fixed real target-domain validation/test;
- reported mAP50 and mAP50-95;
- characterised object scale;
- kept synthetic/external data out of test.

What UAVape V2 did less completely:

- did not complete size-specific AP/recall for all five models;
- did not report inference speed/model size in a final table;
- did not preserve model artifacts for E1-E3;
- did not test model families or edge deployment;
- did not evaluate tiling or altitude/GSD.

### 2. UAV Litter Review: Dataset, Preprocessing And Evaluation Framework

| Field | Method details extracted from notes |
|---|---|
| Type | Review paper, not one experiment. |
| Focus | UAV litter datasets, preprocessing, annotation, augmentation, tiling, models, metrics, deployment gaps. |
| Dataset warning | Public litter datasets vary by viewpoint, taxonomy, annotation geometry, altitude, environment and model-readiness. |
| UAV datasets | BDW/UAV-BD, UAVVaste, HAIDA, SODA. |
| Non-UAV datasets | TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste. |
| Annotation discussion | Horizontal boxes, oriented boxes, polygons, masks; each trades speed vs precision. |
| Augmentation guidance | Rotation, crop/erasing, exposure/brightness, copy-paste/Transplanter, background diversity. |
| Central augmentation principle | Augmentation should mimic deployment conditions, not add unrealistic variation for its own sake. |
| Tiling | Important when downscaling high-resolution UAV imagery erases small litter. Needs post-processing to avoid duplicate/partial detections. |
| SODA detail | Uses 5 x 5 tiling and adjusts tiles to 640 x 640 for YOLOv5/YOLOv8. |
| Altitude detail | SODA reported all-altitude training improved high-altitude performance compared with altitude-specific training. |
| Model families | YOLO, Faster R-CNN, RetinaNet, EfficientDet; YOLO popular for speed/accuracy. |
| Metrics | mAP, AP@0.5, precision, recall, F1, IoU, speed/FPS. |
| Generalisation | Recommends fixed tests, cross-dataset tests where labels align, or same model across multiple datasets. |
| Synthetic data | Valuable because UAV litter data are scarce, but should mimic deployment conditions and be evaluated carefully. |

My interpretation for UAVape:

The review is probably the most important lens for the V2 concern. It says domain, viewpoint, taxonomy and deployment context matter. V2's outcome, where domain-matched E2 wins, is therefore not surprising and may be a legitimate lesson rather than a failed experiment.

However, the review also implies that testing synthetic/scraped data only through one fixed real hard-negative test set may be too narrow. If synthetic data was intended to improve scale/viewpoint robustness, we need failure-mode evaluation by scale/viewpoint/blur/clutter. If scraped data was intended to improve appearance diversity, we need appearance-oriented subsets or qualitative analysis. Aggregate mAP alone is insufficient.

What UAVape V2 did similarly:

- preserved source provenance;
- kept real validation/test central;
- used fixed test across ablations;
- reported dataset composition and scale bands;
- treated synthetic as training enrichment, not test data.

What UAVape V2 did less completely:

- did not finish metadata failure-mode heatmaps;
- did not complete false-positive analysis for all models;
- did not include multiple real test domains or cross-domain tests;
- did not evaluate whether synthetic examples actually mimic target deployment conditions.

### 3. Vassey Et Al.: E-Cigarette Product Detection On Social Media

| Field | Method details extracted from notes |
|---|---|
| Task | Detect e-cigarette products and related visual elements in Instagram/TikTok content for regulatory surveillance. |
| Data source | Meltwater social media provider; tens of thousands of Instagram images/videos and TikTok videos. |
| Training sample | 6,999 Instagram images featuring e-cigarette products. |
| Negative images | 1,175 Instagram images with no e-cigarette products, tagged non-vaping and left without boxes, to reduce false positives. |
| Classes | 8 classes: mod device, pod device, e-juice bottle/container, packaging box, smoke cloud, nicotine warning label, flavour name, brand name. |
| Annotation | Human coders used V7 Labs; two researchers reviewed labels for consistency. |
| Model | DyHead detector with Swin-Large pretrained backbone, using MMDetection/PyTorch. |
| Training recipe | 12 epochs, batch size 2, learning rate 5e-5, AdamW, weight decay 0.05, linear warmup 500 iterations, step decay at epochs 8 and 11. |
| Resize | Width 2000 px, height 480-1200 px. |
| Test split | 20% of labelled images. |
| Image metrics | Class-specific mAP over IoU 0.5 to 0.95; precision/PPV at IoU 0.5 for sensitivity levels. |
| Video validation | 20 videos, up to 30s, annotated at 5 FPS, 1,509 frames. |
| Deployment | Applied to 14,072 unlabeled TikTok videos / 10,276,485 frames. |
| Temporal smoothing | 5-frame moving average over confidence scores; object present if max smoothed probability >= 80%. |
| Main mAP | Overall mAP 0.66; class variation substantial. |
| Limitations | Social media domain, not UAV; weaker classes included smoke/mod; ambiguity between device types. |

My interpretation for UAVape:

Vassey is the strongest direct support for hard negatives. Their non-vaping images are conceptually similar to UAVape hard negatives: images without the target object included to reduce false positives. This supports E2's construction.

But Vassey does not use a dataset ablation to show negative images caused an improvement, at least not in the current notes. It supports including negatives as a good method, not necessarily proving our E2 causal claim.

Vassey also handles a different domain: social media product and video surveillance, not ground litter. That matters because their e-cigarette products may be visually larger/clearer, while UAVape vapes are small litter-like objects.

What UAVape V2 did similarly:

- used empty-label negative/hard-negative images;
- used human-reviewed annotations;
- reported mAP50:95-style detection performance;
- kept non-target images relevant to false-positive reduction.

What UAVape V2 did less completely:

- did not finish false-positive counts for all models;
- did not evaluate confidence-threshold choices;
- did not preserve prediction-level outputs for later threshold analysis.

### 4. Tanvi Anand Vape-Detection Repository

| Field | Method details extracted from notes |
|---|---|
| Task | Detect vape, hand and smoke from TikTok/social video screenshots. |
| Raw data | 300 TikTok videos. |
| Extracted images | 826 unique screenshots. |
| Annotation | LabelImg, YOLO format. |
| Classes | `hand`, `smoke`, `vape`. |
| Model | YOLOv7. |
| Training command | batch size 16, image size 640, custom config, pretrained `yolov7_training.pt`, custom hyp YAML, epochs 300, freeze 50. |
| Inference confidence | 0.6. |
| Split | Train/validation folder structure, but exact ratio not stated in notes. |
| Evaluation | README workflow does not present a rigorous metric table. |
| Deployment | No UAV or edge deployment. |

My interpretation for UAVape:

This is useful as a weak baseline of what a vape-detection repo often looks like: video screenshots, YOLO format, long training, simple inference. It is not strong enough to benchmark rigorous methodology.

UAVape is already more defensible than this repo in source-aware splits, hard negatives, real held-out test design and dataset characterisation. The repo is useful mainly to show there is vape-detection interest, but it should not be used as a methodological gold standard.

### 5. YOLO-CD Cigarette Detection Paper

| Field | Method details extracted from notes |
|---|---|
| Task | Cigarette detection in diverse environments with small objects, lighting variation and interference. |
| Dataset | Roboflow Universe cigarette detection dataset. |
| Size | 4,800 images. |
| Resolution | 640 x 640. |
| Class | `rokok` / cigarette. |
| Cleaning | Removed noise and outliers. |
| Split | 8:1:1 train/validation/test. |
| Model | YOLO-CD, a YOLO-style lightweight cigarette detector. |
| Model changes | Adaptive multi-scale convolution, hybrid downsampling, auxiliary detection heads/deep supervision. |
| Motivation | Preserve fine-grained small-object features and reduce downsampling information loss. |
| Comparisons | Faster R-CNN, SSD, YOLOv3, YOLOv5, YOLOv6, YOLOv8, YOLO-CD. |
| Training recipe | 150 epochs, batch size 32, LR 0.01, SGD, RTX 4090. |
| Metrics | Precision, recall, mAP50, mAP50:95, parameters, GFLOPs. |
| Main result | YOLO-CD: P 79.6%, R 61.8%, mAP50 71.0%, mAP50:95 35.8%, 2.60M parameters. |
| Ablation | Tested proposed modules individually and combined; full method improved mAP50 over YOLOv8 baseline. |
| Hard negatives | No explicit hard-negative dataset described in notes. |
| HPO | No formal grid/random/Bayesian search reported; optimisation was architectural ablation. |

My interpretation for UAVape:

YOLO-CD shows what a rigorous object-detection ablation can look like: fixed dataset split, fixed metrics, multiple baselines, proposed modules tested individually and together, and model complexity reported. It is architecture-centric rather than data-centric, but the ablation logic is directly relevant.

Compared with YOLO-CD, UAVape V2 has a clear ablation table but lacks completed post-training analysis and repeatability artifacts. YOLO-CD also reports parameters/GFLOPs, which UAVape should include for deployment credibility.

Important metric insight: YOLO-CD's mAP50:95 is much lower than mAP50. This supports reporting both metrics and cautions against overinterpreting mAP50 alone.

### 6. CCTV Smoking YOLOv8/11/12 Paper

| Field | Method details extracted from notes |
|---|---|
| Task | Real-time smoking detection in fire-exit CCTV areas. |
| Raw data | 2,708 samples from 20 scenarios, mostly CCTV footage, including low-light samples. |
| Classes | Binary: smoking and not smoking. |
| Augmentation | Rotation, exposure adjustment, 0.1% noise injection; intended to simulate poor lighting, occlusion and varied camera angles. |
| Final dataset size | 8,124 images. |
| Split | 5,687 train, 1,623 validation, 814 test, about 70/20/10. |
| Models | YOLOv8, YOLOv11, YOLOv12 and custom YOLOv8-derived/proposed model. |
| Metrics | Accuracy, precision, recall, F1, mAP@50. |
| Main result | Proposed model: accuracy 78.45%, precision 78.01%, recall 78.90%, F1 78.44%, mAP@50 83.70%. |
| Compared result | YOLOv12 had higher precision but lower recall and slightly lower mAP50. |
| Edge hardware | Raspberry Pi 4/5, Jetson Nano, Jetson Xavier NX, Intel Core i3. |
| Edge optimisation | Multithreading; Jetson Xavier NX TensorRT FP16. |
| Latency | Xavier NX 52-97 ms, Jetson Nano 230-290 ms, Pi 5 260-310 ms, Pi 4 about 441 ms, i3 about 278 ms. |
| Hard negatives | False positives from vapor/steam/similar gestures remain a limitation; no explicit hard-negative loop reported in notes. |

My interpretation for UAVape:

The CCTV paper reinforces three things: deployment-context augmentation, precision/recall tradeoffs, and edge latency reporting. It also shows that a model with higher precision is not automatically best if recall/mAP differ, which maps directly to UAVape E4 last-vs-best and synthetic-only behaviour.

However, it is less relevant for bounding-box small litter because its task is smoking presence/person-context detection. It also uses mAP50 but not mAP50:95 in the notes, so it is less strict than UAVVaste/YOLO-CD/Vassey.

## Cross-Literature Benchmark Against UAVape V2

### What V2 Already Does Defensibly

| Benchmark criterion | Evidence from adjacent literature | V2 status |
|---|---|---|
| Fixed held-out real test | UAVVaste/review emphasise target-domain UAV/litter evaluation. | Strong: V2 uses fixed real mixed test for every experiment. |
| Source-aware training composition | Review warns datasets differ by viewpoint/taxonomy/domain. | Strong: V2 tracks real/scraped/synthetic/hard-negative pools. |
| Hard negatives | Vassey used non-vaping images to reduce false positives. | Strong conceptually: E2 directly tests hard-negative inclusion. |
| mAP50 and mAP50-95 | UAVVaste, YOLO-CD, Vassey report strict object-detection metrics. | Strong: V2 reports both. |
| Small-object dataset characterisation | UAVVaste and review emphasise scale/GSD/tiling. | Moderate/strong: V2 has bbox area and scale-band composition. |
| Synthetic data excluded from test | Review says synthetic is useful but must be evaluated carefully. | Strong: V2 uses synthetic only in train. |
| Human-reviewed annotations | Vassey used human coders/review. | Strong: UAVape annotation pipeline is human-reviewed. |

### What V2 Is Weak On Compared With Literature

| Weakness | Why it matters | Adjacent literature pressure |
|---|---|---|
| Missing post-training artifacts for E1-E3 | Cannot produce all-five curves, confusion matrices, FP counts, threshold curves, failure-mode tables. | YOLO-CD/UAVVaste-style reporting expects reproducible artifacts and full metric breakdowns. |
| No all-five hard-negative FP table | Hard negatives are a central hypothesis; aggregate precision is not enough. | Vassey negative-image precedent makes false-positive reporting important. |
| No all-five failure-mode heatmap | Synthetic and scraped data were supposed to affect specific modes such as scale/viewpoint/appearance. | UAV review explicitly says aggregate mAP is insufficient. |
| No inference/model-size table yet | UAV-oriented work should report deployability. | UAVVaste and CCTV smoking report hardware/latency. |
| No model-size or image-size ladder | V2 tests data composition only, not model/image-size sensitivity. | Research notes recommend compact model/image-size ladder for UAVape. |
| Possible domain-match confound | E2 training source types match validation/test source types. | UAVVaste/review warn domain shift is central. |
| No repeated seeds | Single runs may be unstable with small data. | Not strongly present in supplied notes, but important for rigorous ablations. Needs ablation-specific literature check. |
| No external-domain test | Scraped/synthetic value might not appear on real hard-negative test alone. | Review discusses cross-dataset/domain generalisation when labels align. |

## New Insights From Re-Reading The Adjacent Papers After V2

These are insights that become clearer only after seeing the V2 results.

### New Insight 1: E2 Winning Is Not Automatically A Flaw

The adjacent UAV/litter literature repeatedly says target-domain match matters. So E2 winning on a real-positive plus hard-negative test set is not necessarily a methodological failure. It may be the expected outcome when external data is less matched to the target domain.

The flaw would be overclaiming. V2 should not claim that synthetic/scraped data are bad in general. It can claim that, under this protocol, domain-matched real positives plus hard negatives were most effective.

### New Insight 2: V2's Test Set Is Legitimate But Narrow

The fixed mixed real test set is defensible because it represents the intended target domain. But it mainly asks:

> Which training recipe best performs on real positives plus real hard negatives?

It does not separately test:

- robustness to appearance diversity;
- performance on out-of-domain vape images;
- scale-specific benefit from synthetic data;
- viewpoint/occlusion/blur benefit from synthetic data.

This explains why E3/E4/E5 can fail on aggregate mAP while still potentially being useful in unmeasured subconditions.

### New Insight 3: Aggregate mAP Is Not Enough To Judge Synthetic Data

The review and UAVVaste make scale and failure-mode analysis central. Because synthetic positives were intended to improve scale/viewpoint/background robustness, the absence of completed failure-mode analysis is a serious limitation.

If E4 underperforms on aggregate mAP but improves tiny-object recall or hard-negative confidence separation, that would matter. Without prediction-level artifacts, this remains unknown.

### New Insight 4: UAVape's Strongest Current Methodological Feature Is Source-Aware Evaluation

Compared with the weaker vape GitHub repo and many generic detection workflows, UAVape's source-aware design is strong: real, hard-negative, scraped and synthetic sources are tracked separately. This makes the ablation auditable.

The next methodological upgrade should not be "more epochs" first. It should be:

- preserve artifacts;
- add prediction-level post-analysis;
- compare against ablation-specific paper standards;
- possibly rerun with a redesigned V3 protocol.

### New Insight 5: The Literature Supports Hard Negatives More Than It Supports Scraped Positives

Vassey provides direct precedent for negative non-target images. The review provides broad support for external/synthetic augmentation, but with the caveat that it must mimic deployment conditions. Therefore, E2 currently has stronger adjacent-literature support than E3/E4/E5.

This helps explain why the E2 finding feels more stable than the scraped/synthetic findings.

## V2 Claims: What Is Safe, What Is Risky

### Safer Claims

| Claim | Why it is safe |
|---|---|
| V2 fixed a V1 validation/test mismatch. | V2 matched validation/test as mixed real positives plus hard negatives. |
| Hard negatives are methodologically justified. | Vassey used non-vaping negatives; UAVape target domain contains confusing non-vape objects. |
| E2 was the best official V2 model by test mAP50-95. | Direct metric result. |
| External/synthetic positives did not improve aggregate real-test mAP under this protocol. | Direct metric result. |
| Domain matching likely influenced the result. | Supported by adjacent UAV/litter literature and V2 design. |

### Risky Claims

| Claim | Why risky |
|---|---|
| Synthetic data does not help vape detection. | We only tested one synthetic set, one integration strategy, one target test, and no full failure-mode analysis. |
| Scraped data is harmful. | E3 improved recall and may help appearance diversity, but aggregate mAP fell. |
| E2 is the universally best training recipe. | E2 is best for this fixed real-positive/hard-negative test, not necessarily all deployment conditions. |
| Validation/test design proves fairness for all data sources. | It proves fixed evaluation, but may favour domain-matched training. |
| V2 is a complete final methodology. | Missing artifacts/post-analysis and literature ablation benchmark remain. |

## What Ablation-Specific Literature Is Still Needed

The supplied sources are useful but not enough. They are adjacent-domain methodology sources, not primarily data-centric ablation studies. The next literature search should target papers that answer the exact methodological questions V2 raises.

### Search Target 1: Data-Centric Object-Detection Ablations

Need papers where authors vary training data composition while holding model/test fixed.

Questions to extract:

- Do they use the same validation/test for every ablation?
- Do they report source/domain composition?
- Do they test external data separately from in-domain data?
- Do they report whether extra data can hurt?
- Do they run repeated seeds?
- Do they select checkpoints by validation mAP, loss, or another metric?

Search phrases:

- "object detection data ablation training data composition YOLO"
- "YOLO dataset ablation external data object detection"
- "data-centric object detection ablation study"
- "training data composition ablation object detection mAP"

### Search Target 2: Synthetic Data Augmentation For Object Detection

Need papers testing synthetic/composite data and measuring whether it helps real test performance.

Questions to extract:

- Is synthetic data train-only?
- Is test real-only?
- Do they vary synthetic/real ratio?
- Do they filter synthetic quality?
- Do they compare synthetic-only, real-only, real+synthetic?
- Do they test domain gap?
- Do they report failure modes where synthetic helps/hurts?

Search phrases:

- "synthetic data augmentation object detection real test ablation YOLO"
- "copy paste augmentation object detection ablation real dataset"
- "synthetic-to-real object detection domain gap YOLO"
- "object detection synthetic data ratio ablation"

### Search Target 3: Hard-Negative Mining / Negative Images In Object Detection

Need papers where non-target images or hard negatives are added to reduce false positives.

Questions to extract:

- Are hard negatives included as empty-label images?
- Do they report false positives on negative images?
- Do they report precision/recall tradeoff?
- Do they mine false positives iteratively?
- Is hard-negative evaluation separate from positive test evaluation?

Search phrases:

- "hard negative mining YOLO object detection false positives"
- "negative images object detection YOLO false positives"
- "empty label images YOLO training hard negatives"
- "object detection hard negative ablation precision recall"

### Search Target 4: Small-Object Detection Ablations

Need papers where small-object metrics drive design.

Questions to extract:

- Do they report AP small/medium/large?
- Do they test image size, tiling, feature heads, or augmentation?
- Is mAP50 or mAP50:95 treated as main?
- How do they handle tiny object localisation errors?

Search phrases:

- "YOLO small object detection ablation mAP50 mAP50-95"
- "UAV small object detection YOLO ablation tiling image size"
- "small object detection synthetic data ablation"
- "cigarette small object detection YOLO ablation"

### Search Target 5: Domain Shift / External Dataset Evaluation

Need papers addressing the exact E2 concern: external data can hurt if domain mismatch is large.

Questions to extract:

- Do they use multiple test domains?
- Do they train on source vs target vs mixed data?
- Do they report target-domain-only test performance?
- Do they treat domain-matched data as more valuable than volume?
- Do they use cross-dataset evaluation?

Search phrases:

- "object detection domain shift external training data hurts"
- "cross dataset object detection ablation YOLO domain shift"
- "UAV litter detection domain shift external dataset"
- "synthetic real domain gap object detection evaluation"

## Possible V3 Designs To Consider After Literature Search

These are not recommendations yet. They are candidate designs to evaluate against the ablation-specific literature.

### V3 Candidate A: Keep V2 But Frame It Narrowly

Use V2 as final if literature suggests fixed real target test and domain-matched training conclusions are acceptable.

Requirements:

- rerun/recover model artifacts only if needed for figures;
- back up all artifacts immediately;
- complete hard-negative FP and failure-mode analysis;
- avoid broad claims about synthetic/scraped data.

### V3 Candidate B: Add Multiple Test Views

Keep the fixed real target test, but report separate test slices:

- positive-only real test;
- hard-negative-only test;
- full mixed real test;
- scale bands;
- possibly scraped-style or synthetic-style diagnostic test if justified.

This would reduce ambiguity about whether E2 wins only because of the mixed real target test.

### V3 Candidate C: Synthetic Ratio / Quality Ablation

Instead of one synthetic condition, test:

- E2 baseline;
- E2 + low synthetic ratio;
- E2 + medium synthetic ratio;
- E2 + only high-quality synthetic;
- E2 + synthetic targeted at tiny/small cases.

This would test whether synthetic failed because of the idea itself or because of the particular synthetic set/ratio.

### V3 Candidate D: Hard-Negative Iterative Mining

Train E2, inspect false positives, add mined hard negatives, retrain. This would align with hard-negative mining literature if found.

This is more operationally convincing but changes the experiment from simple ablation to iterative data-centric improvement.

### V3 Candidate E: Model/Image-Size Ladder Before Data Ablation

Because small-object detection is central, first select a model/image size:

- YOLOv10n or YOLO11n/s;
- image size 640 vs 960 vs 1280;
- maybe tiling if object size demands it.

Then run data ablations only after the base detector setting is justified.

## Immediate Next Actions

1. Do not rerun E1-E3 just to recover plots until the methodology direction is decided.
2. Search and ingest ablation-specific literature using the targets above.
3. Build a second benchmark table from those ablation-specific papers.
4. Compare V2 against both:
   - adjacent-domain detection literature;
   - ablation-specific object-detection literature.
5. Decide whether V2 is final-with-limitations or whether V3 is required.
6. If rerunning anything, add immediate Drive backup after every model and preserve prediction-level outputs.



---

# Addendum: Online Search for Ablation-Specific YOLO / Object-Detection Methodology

Date searched: 2026-06-07.

This addendum extends the adjacent-domain benchmark with papers whose value is specifically methodological: they show how stronger object-detection papers structure ablations, diagnostics, and claims. The goal is not to copy their architecture work, but to extract experimental design lessons for UAVape V2/V3.

## Search Scope

Search targets used:

- YOLO small-object detection ablation studies;
- UAV / remote-sensing object-detection ablations;
- synthetic-data augmentation ablations for YOLO/object detection;
- hard-negative / hard-example mining for YOLO or single-shot detectors;
- multi-dataset/domain-transfer object-detection ablations.

Main source types used:

- open-access journal articles;
- arXiv preprints;
- CVPR open-access papers;
- publisher pages where abstracts/tables were visible.

## Papers and What Their Ablation Structure Teaches

| Paper / area | What they ablate | What they keep fixed | Metrics / diagnostics | Method lesson for UAVape |
|---|---|---|---|---|
| DFAS-YOLO, small-object remote sensing | SAAF, GDLA, P2-P5 head adjustment, WIoU loss; also upsampling methods, loss functions, window sizes, larger backbones, and object-size slices | Fixed VisDrone validation/test setting and baseline YOLOv8s comparisons | mAP50, mAP50:95, precision, recall, FPS, parameters, GFLOPs, AP by small/medium/large object scale | Strong ablations are multi-level: first individual modules, then combinations, then complexity and slice analysis. UAVape should do the same for data sources: source alone, source combinations, false positives, object scale, and inference cost. |
| DMS-YOLO, YOLOv11 small-target detection | DMS-EdgeNet, DySAN, skip connections, P2 small-object detection layer | Same datasets and baseline YOLOv11n | mAP50, mAP50-95, mAP50-small, PR curves, qualitative detections, heatmaps, limitations | Aggregate mAP is not enough. They add a task-specific small-object metric and qualitative explanations of missed/false detections. UAVape should add tiny/small vape metrics and failure montages. |
| LRDS-YOLO / EMFE-YOLO / CRL-YOLOv5 family | Sequential module addition or module count changes | Fixed detector baseline and fixed benchmark dataset | Precision, recall, mAP50, mAP50:95, parameters, GFLOPs, FPS | Their tables show each proposed change in isolation and in combination. UAVape’s data ablation can mirror this: real-only, +hard negatives, +scraped, +synthetic, +scraped+synthetic, but must also show diagnostics explaining *why*. |
| Hard-example mining for real-time detectors / YOLOv5 | Hard mining losses or strategies such as LRM and focal-loss variants | Same detector/task while changing mining method | mAP gains on hard-example-heavy detection tasks | Hard negatives are not a methodological oddity; they are a known response to background imbalance in real-time detectors. For UAVape, E2 is defensible as a hard-negative condition, but should be framed as target-domain hard-negative training, not as universal proof that all external data hurts. |
| Synthetic-domain-randomization object detection | Randomization components in synthetic pipeline | Real target-domain evaluation after synthetic pretraining/fine-tuning | mAP improvement over fine-tuning baseline under limited labelled real data | Synthetic data should be evaluated as a controlled augmentation/pretraining variable. UAVape’s single synthetic condition is too coarse to decide whether synthetic data helps in principle. |
| Synthetic augmentation for YOLO across generators/ratios/datasets | GAN/diffusion/hybrid generator type, augmentation ratio, dataset complexity, COCO pretraining vs from-scratch | Held-out real test splits | mAP@0.50:0.95 and correlations between dataset metrics and downstream detection | This is the closest methodological warning for UAVape: synthetic benefit is regime-dependent. A proper synthetic V3 should vary ratio/quality and test on real data, rather than treating synthetic positives as one binary variable. |
| Synthetic/natural perturbation robustness study | Perturbation type and severity for blur, brightness, lighting, etc. | COCO/ExDark-style real distribution-shift evaluation across multiple detectors, including YOLOv4 variants | Robustness under shifted evaluation conditions | If UAVape cares about deployment robustness, augmentation should match real failure modes: altitude blur, small scale, shadows, clutter, motion blur, reflective packaging, and lookalike litter. |
| ScaleDet multi-dataset object detector | Number/type of upstream datasets and loss terms | Upstream and downstream benchmarks fixed enough to compare transfer | mAP across source datasets and downstream ODinW transfer | More datasets can help, but strong papers test whether extra sources improve transfer, not just in-domain performance. UAVape needs either source-specific test slices or an external-domain test to judge scraped/synthetic sources fairly. |

## Cross-Paper Pattern: What Strong Ablation Studies Usually Do

Strong object-detection ablation studies tend to have this structure:

1. Define a clear baseline.
2. Change one thing at a time.
3. Add components progressively, not only as isolated alternatives.
4. Keep validation/test data fixed while training variants change.
5. Report both lenient and strict localisation metrics: mAP50 and mAP50:95.
6. Report precision and recall separately, because two models can have similar mAP but different operating behaviour.
7. Report complexity: parameters, GFLOPs, FPS, inference time, or model size.
8. Include task-specific slice metrics, such as small-object AP, occlusion cases, scale bands, or hard-example performance.
9. Include qualitative figures showing missed detections and false detections.
10. Treat PR curves and confidence-threshold behaviour as diagnostics, not as post-hoc test-set model selection.
11. For synthetic data, vary ratio/quality/generator/domain gap rather than using one binary synthetic condition.
12. For multi-source data, check whether extra sources improve target-domain results and/or external-domain transfer.

## Direct Comparison to UAVape V2

| Benchmark criterion from stronger studies | UAVape V2 status | Comment |
|---|---|---|
| Clear baseline | Partly yes | E1 is a positive-only baseline, but E2 is arguably the true operational baseline because deployment includes hard negatives. |
| One-factor ablation | Mostly yes | V2 changes data composition progressively, but scraped and synthetic quality/ratio are not separately controlled. |
| Fixed test protocol | Yes | All experiments used the same real-positive + hard-negative validation/test protocol. This is a major improvement over V1. |
| mAP50 and mAP50:95 | Yes | V2 reported both, and checkpoint selection used validation mAP50:95. |
| Precision and recall | Yes | V2 reported both, and the differences are meaningful: E4 became more precise but less sensitive. |
| Complexity / speed | Weak | Logs contain some timing, but V2 does not yet present a systematic model-size/FPS/latency table. |
| Small-object / scale slice metrics | Partly yes pre-training, weak post-training | Dataset scale composition exists, but model performance by scale band is missing because prediction artifacts were lost. |
| Hard-negative false-positive analysis | Incomplete | We briefly had E4/E5 hard-negative FP counts, but not all five. This is one of the most important missing outputs. |
| PR/confidence-threshold analysis | Missing | Needed to explain precision-recall tradeoff and deployment threshold choice. |
| Confusion matrices | Missing now | Generated for E4/E5 before reset, but artifacts were lost. Need all five if rerun. |
| Qualitative failure montage | Missing | Strong papers commonly show why errors happen; UAVape needs this for dissertation defensibility. |
| Synthetic ratio/quality ablation | Missing | V2 only tests synthetic as one added source. Literature suggests this is too blunt. |
| External-domain / source-slice evaluation | Missing | V2 can answer target-domain performance, but cannot prove scraped/synthetic are generally worse. |
| Repeated seeds | Missing | Not always present in YOLO applied papers, but useful if results are close and dataset is small. |

## What This Means for Our E2 Concern

The literature does **not** imply that E2 winning makes V2 invalid.

A fixed target-domain validation/test set is normal and defensible. If deployment data is real UAVape positives plus hard negatives, then E2 winning means: training on the closest target-domain distribution performed best. That is a legitimate result.

However, the literature **does** imply that V2 should not overclaim. V2 does not prove that scraped positives or synthetic positives are useless. It only shows that, under this fixed real-positive + hard-negative target evaluation, these added sources did not improve the official aggregate test mAP50:95.

The strongest interpretation is:

> V2 demonstrates that target-domain hard-negative training was the best-performing recipe under the current real-world evaluation protocol, while externally sourced positives introduced a distribution shift that did not improve aggregate test performance.

The weakest/risky interpretation is:

> Synthetic and scraped data do not help vape detection.

That claim is too broad for the evidence we have.

## New Insights from the Online Ablation Search

1. **UAVape V2 is closer to a valid data-composition ablation than I feared, but it is diagnostically incomplete.**
   The fixed test set and progressive data-source variants are normal. The missing part is not the whole premise; it is the lack of post-hoc diagnostic breakdowns.

2. **The E2 result should be framed as target-domain alignment, not methodological failure.**
   Strong object-detection papers often reward methods that better match the evaluation domain. That is acceptable if stated clearly.

3. **Synthetic data needs a V3-style ratio/quality experiment before we judge it.**
   Ablation-specific synthetic literature treats synthetic augmentation as a parameterized design space. Our single synthetic condition is exploratory, not conclusive.

4. **Small-object slice metrics are central.**
   Many strong YOLO small-object papers introduce explicit small-object metrics. Since vape objects are often tiny/small, UAVape should not rely only on aggregate mAP.

5. **Hard-negative analysis is not optional for this dissertation.**
   Because the project’s practical purpose is avoiding false vape detections on lookalike litter/backgrounds, hard-negative FP counts and examples are among the most important post-training results.

6. **A V3 does not necessarily need to redo everything immediately.**
   First, recover/rerun enough to obtain diagnostics. Then decide whether the story is: V2 final-with-limitations, or V3 with targeted synthetic/hard-negative/scale ablations.

## Recommended V3 / Dissertation Benchmark Design After This Search

If we continue from V2 without a full redesign, the minimum defensible post-analysis should include:

1. Official all-five metric table: precision, recall, mAP50, mAP50:95.
2. Training checkpoint table: best epoch, validation metrics, elapsed time.
3. Validation-vs-test gap table.
4. All-five hard-negative false-positive table.
5. All-five prediction-confidence distribution.
6. All-five PR / confidence-threshold analysis.
7. All-five confusion matrices.
8. Performance by object scale band: tiny, small, medium, large.
9. Qualitative failure montage: false positives, false negatives, poor localisation.
10. Source/domain interpretation table: real vs scraped vs synthetic contribution.
11. Complexity table: model, image size, inference speed, parameter count if available.

If we redesign as V3, a stronger experiment would be:

1. Select one operational baseline: real positives + hard negatives.
2. Run controlled additions:
   - + scraped positives;
   - + synthetic low ratio;
   - + synthetic medium ratio;
   - + synthetic high-quality/tiny-target-only;
   - + scraped + best synthetic setting.
3. Keep the real target-domain test fixed.
4. Add source-slice or external-domain tests if available.
5. Report aggregate metrics plus hard-negative FP and scale-band performance.
6. Save every run folder immediately to Drive.

## Sources Added in This Online Pass

- DFAS-YOLO: Dual Feature-Aware Sampling for Small-Object Detection in Remote Sensing Images. Remote Sensing, 2025. https://www.mdpi.com/2072-4292/17/20/3476
- DMS-YOLO: Small target detection algorithm based on YOLOv11. PLOS One, 2026. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0341991
- PPM-YOLOv11: Improved YOLOv11n-Based Algorithm for Small-Object Detection in Aerial Images. PMC-indexed article. https://pmc.ncbi.nlm.nih.gov/articles/PMC13074917/
- LRDS-YOLO: Lightweight and efficient small-object UAV detection. PMC-indexed article. https://pmc.ncbi.nlm.nih.gov/articles/PMC12215997/
- EMFE-YOLO: A Lightweight Small Object Detection Model for UAVs. PMC-indexed article. https://pmc.ncbi.nlm.nih.gov/articles/PMC12390314/
- Improved Small Object Detection Algorithm CRL-YOLOv5. PMC-indexed article. https://pmc.ncbi.nlm.nih.gov/articles/PMC11479313/
- Loss Rank Mining: A General Hard Example Mining Method for Real-time Detectors. arXiv, 2018. https://arxiv.org/abs/1804.04606
- Improved Hard Example Mining Approach for Single Shot Object Detectors. arXiv, 2022. https://arxiv.org/abs/2202.13080
- Applying Domain Randomization to Synthetic Data for Object Category Detection. arXiv, 2018. https://arxiv.org/abs/1807.09834
- Do Generative Metrics Predict YOLO Performance? An Evaluation Across Models, Augmentation Ratios, and Dataset Complexity. arXiv, 2026. https://arxiv.org/abs/2602.18525
- Enhancing object detection robustness: A synthetic and natural perturbation approach. arXiv, 2023. https://arxiv.org/abs/2304.10622
- ScaleDet: A Scalable Multi-Dataset Object Detector. CVPR, 2023. https://openaccess.thecvf.com/content/CVPR2023/papers/Chen_ScaleDet_A_Scalable_Multi-Dataset_Object_Detector_CVPR_2023_paper.pdf
