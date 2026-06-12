# Vape, Smoking, And UAV Litter Detection Method Deep Dive

This document records granular method details from the supplied papers and repositories. It is a research memory file, not final dissertation prose. Use it to answer later questions such as: what training settings did prior work use, did they use hard negatives, what augmentation was recommended, how did they evaluate small objects, and what is defensible for UAVape.

Kaggle YOLO12s cigarette/vape notebook is intentionally excluded from this pass, per user instruction.

## Source Set

| Short name | Source | Type | Relevance to UAVape |
| --- | --- | --- | --- |
| UAVVaste | `remotesensing-13-00965-v2.pdf` | Research paper | Closest end-to-end UAV litter detection, edge inference, and georeferencing precedent. |
| UAV litter review | `Litter Review Paper.pdf` | Review paper | Field-level framework for UAV litter datasets, preprocessing, annotation, augmentation, tiling, metrics, deployment. |
| Vassey social e-cig detector | `ntad224 (1).pdf` + `e-cigarette-marketing-ml/e-cigarette-object-detection` | Research paper + repo | Vape/e-cigarette object detection with human annotation, false-positive negatives, transfer learning, image-to-video deployment. |
| Tanvi Anand Vape-Detection | `tanviaanand/Vape-Detection` | GitHub repo | Student-style vape/smoke/hand YOLOv7 pipeline from TikTok videos. |
| YOLO-CD cigarette | `faa1b26b-2de7-4f2b-9494-f51b56eb147b.pdf` | Research paper | Cigarette small-object detection with architectural ablations and exact training recipe. |
| CCTV smoking YOLO paper | `2508.11696v1 (1).pdf` | Research paper | Smoking detection with YOLOv8/11/12 comparison, augmentation, and edge-device latency testing. |

## 1. UAVVaste: End-To-End UAV Litter Detection System

| Method field | What they did |
| --- | --- |
| Aim | Detect and localise generic rubbish/litter in low-altitude UAV imagery, then place detections on a map for pickup planning. |
| Motivation | General datasets such as COCO and TACO do not match UAV litter object scale or aerial viewpoint. Litter appears small, cluttered, and deployment requires onboard or near-real-time processing. |
| Data | Created UAVVaste: 772 UAV images and about 3,716 hand-labelled rubbish annotations. Local inspected version has 3,718 annotations, likely version discrepancy. |
| Annotation format | COCO-style annotations with bounding boxes and segmentation masks/polygons. Single generic class: rubbish/litter. |
| Object scale | Explicitly compared UAVVaste against TACO/COCO-style data to show aerial rubbish occupies much smaller image area. This directly motivates object-size distribution analysis. |
| Split | Dataset includes an original train/validation/test distribution file, but our notes do not yet preserve exact ratios. Need inspect dataset/paper if exact split is needed. |
| Pretraining | Used COCO-pretrained models, then fine-tuned on UAVVaste. |
| Anchor adaptation | For YOLOv3/v4-style models, generated dataset-specific anchors using k-means clustering with IoU because COCO anchor sizes differ from aerial litter boxes. |
| Models tested | YOLOv4, YOLOv3, YOLOv4-CSP, YOLOv4-tiny-3l, YOLOv4-tiny, YOLOv3-tiny, EfficientDet-d1, EfficientDet-d3, MobileNetV2 SSD. |
| Training hyperparameters | Exact epochs, batch size, optimizer, learning rate are not captured in our notes and were not visible in the extracted method snippets. Need further paper/table inspection if required. |
| Hyperparameter search | No evidence of grid/random/Bayesian hyperparameter search in available notes. Their optimisation emphasis was model family comparison, anchor adaptation, precision conversion, and hardware benchmarking. |
| Augmentation | Not detailed as a completed training component in our notes. Future work mentions synthetic data generation by object pasting/blending into UAV backgrounds. |
| Tiling | Discussed as future work for small/high-altitude objects, not part of the recorded core implementation. They note high altitude needs higher resolution or tiling to preserve object pixel size. |
| Metrics | COCO-style metrics: mAP@50, mAP@50:95, AP by small/medium/large object size, recall by small/medium/large object size. |
| Main accuracy result | YOLOv4 FP32: mAP@50 0.785, mAP@50:95 0.476, small-object mAP@50:95 0.282. YOLOv4 FP16 was nearly identical in accuracy. |
| Edge deployment | Tested Nvidia Jetson Xavier NX, Raspberry Pi 4, Google Coral USB TPU, Intel Neural Compute Stick 2. |
| Precision formats | Tested FP32, FP16, INT8 where supported. FP16 on Xavier NX gave major speedup with little accuracy loss; INT8 was faster but could harm accuracy severely. |
| Notable speed result | Xavier NX YOLOv4 FP16: about 0.0519 s per inference / 19.262 FPS. YOLOv4-tiny FP16: about 132 FPS but weaker recall. |
| Georeferencing | Used camera calibration, camera field of view, UAV altitude, image dimensions, GNSS/GPS, and nadir-camera assumptions to estimate object location on the ground. |
| Operational nuance | Litter clusters may reduce instance-level metrics if boxes are missed/extra, but still be useful if the cleanup location is found. |
| Limitations | Generic rubbish class, modest dataset size, small-object difficulty, no vape-specific taxonomy, future need for tiling/synthetic augmentation. |

### UAVVaste Lessons For UAVape

| Lesson | UAVape implication |
| --- | --- |
| Use transfer learning. | COCO-pretrained YOLO is defensible; training from scratch is unnecessary. |
| Inspect object size. | UAVape should plot bbox size distribution and compare small/medium/close vape cases. |
| Treat UAV scale seriously. | Test `imgsz` 640 vs 960 and consider tiling only if real UAV images make vapes very small. |
| Report speed, not only mAP. | UAV-ready claim needs model size and inference time/FPS. |
| Avoid assuming COCO ranking transfers. | Compare YOLO11n/YOLO11s on UAVape; do not assume bigger/newer always wins. |
| Use real target test. | UAVape should validate on real held-out images, not synthetic-only samples. |

## 2. UAV Litter Review: Field-Level Framework

The review is not one experiment. It is a framework paper summarising datasets, preprocessing, models, evaluation, deployment constraints, and future directions for UAV litter detection.

### End-To-End Framework Identified

| Stage | Review framing |
| --- | --- |
| Monitoring | UAVs can cover wide/top-down areas that manual patrols, CCTV, and satellites cannot handle as flexibly. |
| Detection | Object detection models locate litter in images; human-in-the-loop validation remains valuable for edge cases. |
| Georeferencing | Detection boxes become useful when mapped to ground coordinates using UAV metadata, camera geometry, GSD, altitude, and/or orthomosaic workflows. |
| Collection | Cleanup may be manual, semi-automated, or future robotic; detection should support actionable cleanup locations. |
| Legal/ethical constraints | UAV monitoring introduces privacy, access, safety, and liability issues. |

### Dataset And Split Lessons

| Topic | Review finding |
| --- | --- |
| Dataset fragmentation | Public litter datasets vary by viewpoint, taxonomy, object type, annotation geometry, capture altitude, environment, and model-readiness. |
| UAV datasets | Main UAV datasets reviewed include BDW, UAVVaste, HAIDA, and SODA. |
| Non-UAV datasets | TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste can support transfer/augmentation but do not solve UAV domain shift. |
| Cross-dataset evaluation | Can test generalisation if class labels align, but becomes weak when taxonomies differ. |
| Unified dataset gap | Review calls for larger, diverse, in-the-wild UAV datasets and standardised taxonomy/benchmarking. |
| Synthetic/semi-synthetic data | Considered valuable because UAV litter data are scarce, but should mimic deployment conditions and be evaluated carefully. |

### Annotation Recommendations

| Annotation type | Review interpretation |
| --- | --- |
| Horizontal bbox | Fast and accessible via tools like Roboflow/makesense, but includes background around irregular litter. |
| Oriented bbox | Useful for long/thin rotated objects and robotic pickup; BDW used OBBs for bottles. |
| Polygon | Tighter around irregular litter; SODA used polygons but trained detectors to output horizontal boxes for simplicity. |
| Masks | Most precise and useful for segmentation, but slower to annotate. |
| Background masking | Some studies mask known false-positive regions before inference, but review suggests it is better to strengthen the detector where possible. |

### Augmentation Recommendations

| Augmentation | Why review says it matters |
| --- | --- |
| Rotation | UAV yaw and object orientation are arbitrary. |
| Random crop / erasing | Simulates partial occlusion and fragmented/hidden litter. |
| Exposure / brightness | Simulates time-of-day and lighting variation. |
| Copy-paste / Transplanter | TACO-style transplanting can put litter into more representative backgrounds. |
| Background diversity | Litter must be recognised across grass, pavement, beaches, urban/rural contexts, glare, shadows, clutter. |
| Domain-mimicking principle | Augmentation should mimic the intended survey environment, not produce unrealistic variation for its own sake. |

### Tiling And Small Objects

| Topic | Review finding |
| --- | --- |
| Why tiling matters | Downscaling high-resolution UAV imagery can erase small litter. Tiling preserves detail. |
| Post-processing risk | If tiling splits an object, duplicate or partial detections need merging. |
| SODA example | Uses 5 x 5 tiling and adjusts tiles to 640 x 640 for YOLOv5/YOLOv8. |
| Altitude finding | SODA found training across all altitudes improved high-altitude performance compared with altitude-specific training. |
| UAVape implication | Do not tile by default; use it if target UAV imagery has vapes too small after resizing. |

### Model And Evaluation Recommendations

| Topic | Review finding |
| --- | --- |
| Dominant models | YOLO, Faster R-CNN, RetinaNet, EfficientDet; YOLO remains popular for speed/accuracy balance. |
| Edge models | Lightweight/quantized CNNs and Jetson/Coral-style hardware appear when real-time UAV processing is required. |
| Metrics | mAP, AP@0.5, precision, recall, F1, IoU, inference speed/FPS. |
| Generalisation | Evaluate with fixed tests, cross-dataset tests where labels align, or same model across multiple datasets. |
| Future architectures | RT-DETR, transformer YOLO variants, YOLO-World, zero-shot/VLM methods are emerging but heavier and less settled. |
| Optimal altitude/GSD | More work needed; performance depends on altitude, GSD, camera resolution, and tiling strategy. |

### Review Lessons For UAVape

| Review recommendation | UAVape action |
| --- | --- |
| Use representative target-domain data. | Keep real UAVape validation/test data central. |
| Use source-aware dataset records. | Preserve real/external/synthetic/hard-negative provenance. |
| Use augmentation deliberately. | Synthetic generator should vary scale, rotation, blur, brightness, colour, perspective, occlusion, and backgrounds because these map to known failure modes. |
| Do not rely only on aggregate mAP. | Add metadata/failure-mode breakdown and false-positive inspection. |
| Evaluate UAV readiness. | Report small-object behaviour, model size, inference time/FPS, and possibly high/medium/close scale bands. |

## 3. Vassey Et Al.: E-Cigarette Product Detection On Instagram/TikTok

| Method field | What they did |
| --- | --- |
| Aim | Detect e-cigarette products and related visual elements in Instagram images and TikTok/Instagram videos for tobacco regulatory surveillance. |
| Data source | Meltwater social media provider; 69,788 Instagram images and 38,376 Instagram/TikTok videos from >200 microinfluencers, 2019-2022. |
| Training sample | 6,999 Instagram images featuring e-cigarette products. |
| Classes | 8 object classes: mod device, pod device, e-juice bottle/container, packaging box, smoke cloud, nicotine warning label, e-juice flavour name, e-cigarette brand name. |
| Annotation | Human coders drew tight bounding boxes in V7 Labs. Two researchers reviewed labels for consistency. Annotation guideline is hosted in their GitHub repo. |
| Negative / hard-negative idea | Included 1,175 Instagram images with no e-cigarette products, tagged as non-vaping and not annotated with boxes, to reduce false positives. This is highly relevant to UAVape hard negatives. |
| Image-to-video strategy | Annotated images were used for training because video frames can be analysed as images; this reduced annotation burden. |
| Framework | Python 3.8, MMDetection 2.28.2, PyTorch 1.13. |
| Model | DyHead object detector with Swin-Large pretrained backbone. Backbone originally trained on ImageNet-scale data. |
| Model choice rationale | DyHead/Swin-Large selected due to competitive COCO leaderboard performance. |
| Training hardware | 2 NVIDIA RTX A6000 GPUs. |
| Epochs | 12. |
| Batch size | 2 images. |
| Learning rate | 5e-5. |
| LR schedule | Linear warm-up for 500 iterations; step decay at epochs 8 and 11. |
| Optimizer | AdamW. |
| Weight decay | 0.05. |
| Image resize | Width 2000 px; height between 480 and 1200 px. |
| Image test set | 20% of labelled images. |
| Image metrics | Class-specific mAP over IoU thresholds 0.5 to 0.95; precision/PPV at IoU 0.5 for sensitivity levels. |
| Video validation | 20 Instagram/TikTok videos, at least two e-cigarette-related objects, up to 30 s; annotated at 5 FPS; 1,509 frames. |
| Large-scale deployment | Applied model to 14,072 unlabeled TikTok videos / 10,276,485 frames. |
| Temporal smoothing | Used 5-frame moving average over confidence scores; object present if max smoothed probability >= 80%. |
| Main image mAP | Overall mAP 0.66. Class examples: e-juice container 0.89, pod 0.67, mod 0.54, box 0.84, warning label 0.86, brand 0.71, flavour 0.89, smoke 0.46. |
| Limitations | Social media domain, not UAV; weaker classes included smoke/mod; not trained for scene text recognition; object ambiguity between pod/mod noted. |
| Future suggestions | More varied training data; model-assisted annotation; YOLO or CLIP-style models could be considered. |

### Vassey Lessons For UAVape

| Lesson | UAVape implication |
| --- | --- |
| Negative images help reduce false positives. | Add empty-label hard negatives such as highlighters, pens, wrappers, batteries, cigarette butts. |
| Tight boxes matter. | Continue careful bbox/mask review; avoid sloppy labels. |
| Human review remains central. | AI proposals should remain draft suggestions, not automatic truth. |
| Image-trained models can process video frames. | UAVape can later process UAV video frame-by-frame if video is available. |
| Confidence smoothing is useful in video. | Future UAV video could use temporal smoothing/tracking, but not needed for current still-image pipeline. |
| Heavy Swin/DyHead is not UAV-lightweight. | Useful method precedent, but YOLO remains better aligned with UAV-ready deployment. |

## 4. Tanvi Anand Vape-Detection GitHub Repository

| Method field | What they did |
| --- | --- |
| Aim | Detect vape, hand, and smoke from TikTok/social video screenshots. |
| Data source | Collected TikTok videos using `tiktok-scraper`. |
| Raw data | 300 total videos. |
| Image extraction | Took 826 unique screenshots from videos. |
| Annotation tool | LabelImg. |
| Classes | `hand`, `smoke`, `vape`. |
| Annotation format | YOLO format. |
| Folder structure | YOLOv7 train/val image and label directories. |
| Model | YOLOv7 implementation from WongKinYiu/yolov7. |
| Training command from README | `train_.py`, `batch-size 16`, `img 640 640`, custom cfg, pretrained `yolov7_training.pt`, custom hyp yaml, `epochs 300`, `freeze 50`. |
| Inference confidence | `conf 0.6`. |
| Hyperparameters | README says custom hyperparameter YAML controls augmentation/settings, but the cloned local repo does not contain `yolov7/data`, so exact values are not available locally. |
| Split | README references train and validation sets, but exact split ratio is not stated. |
| Evaluation | Repo describes training/inference workflow but does not present a rigorous metric table in README. |
| Deployment | No edge/UAV deployment. |

### Tanvi Lessons For UAVape

| Lesson | UAVape implication |
| --- | --- |
| Their pipeline is similar but less rigorous. | UAVape should be more defensible via source-aware splits, hard negatives, held-out real test, and metadata error analysis. |
| Video-to-screenshot is a valid data creation pattern. | UAVape can use frame extraction later, but must deduplicate near-frames. |
| 300 epochs is common in small YOLO student projects. | UAVape can use fewer/more depending validation curves; do not copy blindly. |
| Multi-class vape/hand/smoke differs from UAVape. | UAVape should stay single-class vape for litter detection unless a multi-class objective is justified. |

## 5. YOLO-CD Cigarette Detection Paper

| Method field | What they did |
| --- | --- |
| Aim | Improve cigarette detection in diverse environments where small objects, lighting, and environmental interference reduce accuracy. |
| Dataset | Roboflow Universe open-source cigarette detection dataset. |
| Dataset size | 4,800 images. |
| Resolution | 640 x 640. |
| Class | `rokok` / cigarette. |
| Data cleaning | Removed noise and outliers. |
| Split | 8:1:1 train/validation/test. |
| Hardware | RTX 4090 24GB, 16-core Intel Xeon Gold 6430 CPU, 120GB RAM, Ubuntu 22.04. |
| Framework | PyTorch 2.1.0, Python 3.10. |
| Batch size | 32. |
| Learning rate | 0.01. |
| Epochs | 150. |
| Optimizer | SGD. |
| Model | YOLO-CD, built around YOLO/CSPDarknet-style lightweight detector. |
| Model modifications | Adaptive multi-scale convolution module, hybrid downsampling, auxiliary detection heads with deep supervision. |
| Motivation for modifications | Preserve fine-grained small-object features and reduce information loss from downsampling. |
| Comparisons | Faster R-CNN, SSD, YOLOv3, YOLOv5, YOLOv6, YOLOv8, YOLO-CD. |
| Metrics | Precision, recall, mAP50, mAP50:95, parameters, GFLOPs. |
| Main result | YOLO-CD: P 79.6%, R 61.8%, mAP50 71.0%, mAP50:95 35.8%, 2.60M params. |
| Ablation | Tested C2f-AMSC, HDS, ADH individually/combined. Full method improved mAP50 from YOLOv8 baseline 68.0 to 71.0. |
| Hyperparameter search | No grid/random/Bayesian search reported. Tuning was architectural ablation. |
| Hard negatives | No explicit hard-negative dataset described. |
| Deployment | No edge deployment reported. |

### YOLO-CD Lessons For UAVape

| Lesson | UAVape implication |
| --- | --- |
| Small-object architecture matters. | If YOLO11n/s struggles, small-object-focused models/heads may be future work. |
| Ablations are defensible. | UAVape can do dataset ablations rather than architecture ablations. |
| Exact training recipe is simple. | 150 epochs, batch 32, LR 0.01, SGD gives precedent for a serious run, but hardware differs. |
| They did not do advanced HPO. | Supports our choice to use controlled grids/ablations, not heavy Bayesian search. |

## 6. CCTV Smoking YOLOv8/11/12 Paper

| Method field | What they did |
| --- | --- |
| Aim | Real-time smoking detection in fire-exit CCTV areas under safety-critical, low-light, occluded conditions. |
| Raw dataset | 2,708 samples from 20 scenarios, mostly CCTV footage, including low-light samples. |
| Classes | Binary: smoking and not smoking. |
| Resize | 640 x 640. |
| Augmentation | Rotation, exposure adjustment, 0.1% noise injection. Text says augmentations simulate poor lighting, occlusion, varied camera angles. |
| Final dataset size | 8,124 images. |
| Split | 5,687 train, 1,623 validation, 814 test. This is approximately 70/20/10. |
| Models | YOLOv8, YOLOv11, YOLOv12, and custom YOLOv8-derived/proposed model. |
| Custom model | Retains YOLO-style backbone/neck/head logic but described with reduced/simple convolutional layers and dense classification head for two classes. |
| Motivation | Reduce false negatives in fire-exit safety surveillance and support edge deployment. |
| Metrics | Accuracy, precision, recall, F1, mAP@50. |
| Main result | Proposed model: accuracy 78.45%, precision 78.01%, recall 78.90%, F1 78.44%, mAP@50 83.70%. |
| Compared result | YOLOv12 had accuracy 78.65%, precision 81.50%, recall 76.00%, mAP@50 82.70. |
| Training hyperparameters | Exact epochs, batch size, LR, optimizer are not reported in extracted text. |
| Hyperparameter search | No formal HPO reported. Comparison was model benchmarking plus custom architecture. |
| Hard negatives | Conclusion says false positives from vapor, steam, or similar gestures remain a limitation; no explicit hard-negative loop reported. |
| Edge hardware | Raspberry Pi 4, Raspberry Pi 5, Jetson Nano, Jetson Xavier NX, Intel Core i3. |
| Optimisation | Multithreading; Jetson Xavier NX used TensorRT FP16. |
| Latency | Xavier NX 52-97 ms; Jetson Nano 230-290 ms; Pi 5 260-310 ms; Pi 4 about 441 ms; i3 about 278 ms. |
| Deployment framing | Edge feasibility is part of the evaluation, not an afterthought. |

### CCTV Smoking Lessons For UAVape

| Lesson | UAVape implication |
| --- | --- |
| Augment for deployment conditions. | UAVape synthetic/augmentation settings should map to UAV/outdoor failure modes. |
| Recall may be prioritised when missed detection is costly. | Vape litter recall matters, but precision must also be managed due to hard negatives. |
| Edge latency reporting strengthens claims. | UAV-ready means include inference timing and model size. |
| Binary classification is not enough for UAVape. | UAVape needs object localisation, not just smoking/no-smoking presence. |
| Missing hard-negative handling is a gap. | UAVape can improve defensibility by explicitly training/evaluating hard negatives. |

## Cross-Source Answers For Later Questions

### Did These Sources Use Advanced Hyperparameter Search?

| Source | Evidence of grid/random/Bayesian HPO? | What they did instead |
| --- | --- | --- |
| UAVVaste | No evidence in notes/extracted text. | Model comparison, COCO transfer, anchor adaptation, precision/hardware comparison. |
| UAV review | Discusses many techniques but does not recommend HPO as central. | Recommends dataset quality, augmentation, tiling, model choice, metrics, deployment context. |
| Vassey | No. | Selected DyHead/Swin-Large from COCO leaderboard, used fixed training recipe. |
| Tanvi repo | No rigorous HPO visible. | YOLOv7 with custom hyp file and long training. |
| YOLO-CD | No. | Architectural ablation of proposed modules. |
| CCTV smoking | No. | YOLO model benchmarking and custom architecture comparison. |

Conclusion for UAVape: advanced HPO is optional and not required for defensibility. A small controlled grid over model size, image size, dataset variant, and confidence threshold is better aligned with the design-engineering aim.

### Did These Sources Use Hard Negatives?

| Source | Hard-negative / negative handling |
| --- | --- |
| UAVVaste | No explicit hard-negative loop in notes. Generic rubbish class only. |
| UAV review | Mentions masking known false-positive regions but suggests strengthening the model is preferable. |
| Vassey | Yes, strong precedent: added 1,175 non-vaping Instagram images to reduce false positives. |
| Tanvi repo | Not visible from README. |
| YOLO-CD | No explicit hard-negative handling. |
| CCTV smoking | No explicit hard-negative loop; false positives from vapor/steam/gestures remain a limitation. |

Conclusion for UAVape: hard negatives are defensible and possibly a stronger contribution because visually similar non-vape objects are central to the design problem.

### Did These Sources Care About Small Objects?

| Source | Small-object treatment |
| --- | --- |
| UAVVaste | Yes. Object-size distribution, small/medium/large AP/recall, anchor adaptation. |
| UAV review | Yes. GSD, altitude, tiling, small-object detection, scale-aware training. |
| Vassey | Indirectly. Products may be small in video frames, but not UAV-specific. |
| Tanvi repo | Indirectly. Vape/smoke/hand in screenshots, but no small-object protocol visible. |
| YOLO-CD | Yes. Multi-scale modules, hybrid downsampling, auxiliary heads specifically for small cigarettes. |
| CCTV smoking | Yes, through low-light/occlusion/camera-angle challenge, but less rigorous small-object metrics. |

Conclusion for UAVape: small-object analysis should be central: bbox size distribution, `imgsz` comparison, possible tiling, and scale-band metadata.

### What ML Optimisation Styles Appear?

| Style | Sources using it | UAVape relevance |
| --- | --- | --- |
| Transfer learning | UAVVaste, Vassey, review recommendations | Use COCO-pretrained YOLO. |
| Architecture comparison | UAVVaste, YOLO-CD, CCTV smoking, review | Compare YOLO11n/YOLO11s; avoid huge leaderboard. |
| Architecture modification | YOLO-CD, CCTV smoking | Future work only unless baseline fails. |
| Anchor adaptation | UAVVaste | Conceptually relevant, but YOLO11 is anchor-free, so use object-size analysis instead. |
| Dataset ablation | Implied by review and our protocol | Core UAVape method: real/external/synthetic/hard-negative variants. |
| Tiling | Review, SODA, future UAVVaste | Conditional for high-res/far UAV data. |
| Quantisation/edge optimisation | UAVVaste, CCTV smoking | Later UAV-ready evaluation: FP16/ONNX/TensorRT/Jetson if available. |
| Model-assisted annotation | Vassey future suggestion; UAVape already uses DINO/SAM/SAM2 | Defensible as human-reviewed acceleration. |

## UAVape Method Implications

| UAVape decision | Supported by |
| --- | --- |
| Use YOLO as main detector | UAVVaste, UAV review, Tanvi, CCTV smoking, YOLO-CD. |
| Use COCO-pretrained weights | UAVVaste, Vassey transfer-learning framing, review. |
| Keep a real held-out test set | Review generalisation concerns and UAVape target-domain aim. |
| Add external data as controlled ablation | Review cross-dataset/domain-shift discussion. |
| Add synthetic data as train augmentation, not final test | Review semi-synthetic usefulness + domain-mimicking caution. |
| Add hard negatives | Vassey negative images + review false-positive discussion + UAVape design problem. |
| Use bbox size distribution and scale-band analysis | UAVVaste small-object metrics + review GSD/tiling discussion. |
| Use metadata error analysis | Not common in prior work; differentiates UAVape. |
| Avoid heavy advanced HPO as core method | Prior sources mainly use fixed recipes, model comparison, and ablation rather than Bayesian/random search. |
| Report inference speed/model size | UAVVaste and CCTV smoking edge-deployment evaluation. |

## Current Open Checks

| Missing detail | Why it matters |
| --- | --- |
| UAVVaste exact training epochs/batch/LR/optimizer | Needed if comparing final YOLO recipe to their exact training recipe. |
| UAVVaste exact train/val/test split ratio from original split file | Needed for precise method comparison. |
| Tanvi repo exact hyperparameter YAML | README references it, but local clone does not include `yolov7/data`. |
| CCTV smoking exact training hyperparameters | Paper reports dataset/model/results but extracted text did not show epochs/LR/batch. |
| YOLO-CD augmentation settings | Dataset/training recipe is clear, but augmentation details are not visible beyond cleaning/split. |

