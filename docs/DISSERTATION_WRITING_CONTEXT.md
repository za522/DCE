# UAVape Dissertation Writing Context

This document is the master writing reference for the UAVape Master's dissertation. It summarises the project framing, current implementation, literature argument, rubric alignment, validation plan, and writing style. It is a writing-support document only; it does not change the coded pipeline.

## Project Summary

Project name: UAVape

Working title:

> UAVape: A dataset construction and perception pipeline for disposable vape litter detection as hazardous micro-e-waste.

Core idea:

UAVape is a Master's Design Engineering project focused on disposable vape litter. The project argues that discarded vapes are not ordinary litter. They are small, visually varied, easy to miss, and contain plastics, metals, residual e-liquid, and lithium-ion batteries. This makes them hazardous micro-e-waste.

The project originally explored a full drone/ground-robot cleanup pipeline, but the scope has narrowed. UAVape does not attempt to build a physical litter-picking robot. Instead, it focuses on the upstream infrastructure needed before cleanup can happen:

```text
collect images
-> curate positives / negatives / hard negatives
-> add failure-mode metadata
-> SAM-assisted COCO annotation
-> export YOLO-ready data
-> train/evaluate detectors
-> later map detections into cleanup intelligence
```

Current coded system:

- React/FastAPI dataset construction engine
- existing Python pipeline scripts as the backend/data engine
- image collection/scraping
- staging and ingest
- duplicate detection and force-ingest override
- review/curation
- single-image and batch metadata editing
- SAM 2-assisted annotation
- COCO master annotations
- audit/export panel
- YOLO annotation pool export
- YOLO smoke-test scaffold
- public dataset inspection scaffold
- UAVVaste inspection
- model/evaluation research notes

## Current Project Framing

Strongest framing:

> UAVape is not just "training YOLO on vape images." It is a dataset construction and perception pipeline that makes fragmented litter imagery more accessible, auditable and detection-ready, using disposable vape litter as a hazardous micro-e-waste case study.

The core contribution is the design and implementation of a reproducible dataset engine that turns fragmented, messy vape-litter imagery into auditable, COCO-native, YOLO-ready data. SAM-assisted annotation and failure-mode metadata are important implementation contributions, but they should usually be presented as methods and sub-contributions rather than the whole umbrella research question.

Useful phrases:

- "UAVape treats dataset creation itself as a design-engineering problem."
- "In a field where datasets are small, fragmented and inconsistently annotated, UAVape builds a repeatable pipeline that turns messy web, field and future video data into auditable, failure-mode-labelled, COCO-native annotations for hazardous micro-litter detection."
- "UAVape does not attempt to build a physical cleaning robot; it builds the upstream data, perception and tasking infrastructure needed before hazardous micro-litter recovery can be automated."
- "The useful system is not simply 'AI detects litter'. The useful system is: detect the object, verify it, locate it, and turn it into a cleanup task."

## Research Question Options

Recommended direction:

1. How can a dataset construction pipeline improve the accessibility, consistency, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

2. How can a dataset construction pipeline transform fragmented litter imagery into accessible, auditable, detection-ready data for cleanup-oriented computer vision workflows?

3. How can an end-to-end dataset engine turn messy litter imagery into structured, model-ready data for hazardous micro-litter detection and future cleanup tasking?

4. To what extent can a structured dataset construction workflow improve the usability, annotation consistency, and model-readiness of fragmented litter imagery for hazardous micro-litter detection?

Best current choice:

> How can a dataset construction pipeline improve the accessibility, consistency, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

Why:

- It keeps the umbrella question focused on the actual design-engineering problem: turning fragmented imagery into usable, auditable, model-ready data.
- It does not over-emphasise SAM, failure-mode metadata or UAV-style environments as if they are the whole project.
- It keeps disposable vape litter specific enough to avoid becoming a generic litter-data project.
- It leaves space for the three workstreams: dataset engine, detection evaluation and future cleanup workflow concept.

SAM-assisted annotation, failure-mode metadata, COCO-native structure and cleanup mapping should be handled as sub-questions, contributions and validation themes.

## Key Sub-Questions

| Area | Sub-question |
|---|---|
| Dataset | How can disposable vape litter be represented as structured, accessible, detection-ready data while preserving small-object and in-the-wild failure modes? |
| Annotation | How can foundation-model-assisted annotation reduce manual labelling effort while preserving human audit and COCO compatibility? |
| Detection | How effectively can a YOLO-based detector learn from a vape-specific dataset? |
| Failure-mode evaluation | How does detector performance vary by surface, lighting, occlusion, scale, clutter, motion blur and object condition? |
| Public dataset comparison | How do existing public litter datasets differ in viewpoint, taxonomy, annotation format and metadata depth, and what does this imply for transfer learning or dataset unification? |
| Operational tasking | How can detections eventually be translated into geotagged cleanup tasks, heatmaps or decision-support outputs for human cleaners or future robots? |

## Rubric Alignment

The dissertation is assessed across six learning outcomes:

1. Contextual Investigation
2. Project Management
3. Design Engineering Process
4. Validation
5. Reflection
6. Communication

The report is for a Design Engineering Master's Project, Project Category 1: Design, Build, & Test.

Report constraints:

- maximum 35 pages main body
- 12pt font
- PDF submission
- front/back matter excluded
- appendices excluded but not guaranteed to be read
- important figures/tables should appear in the main body, not only appendices

### 1. Contextual Investigation

Learning outcome:

> Analyse and define original insights from research into complex scenarios for design engineering.

Mapped AHEP-4:

- M4 Technical literature
- M5 Design

How UAVape should address this:

- Explain disposable vape litter as hazardous micro-e-waste.
- Explain environmental and waste-system risks: plastic, metal, residual e-liquid, lithium-ion batteries, small object size, manual cleanup difficulty.
- Review UAV litter detection work and the public litter dataset landscape.
- Analyse dataset fragmentation across viewpoint, taxonomy, annotation type, deployment context and metadata depth.
- Explain why generic litter datasets do not adequately represent disposable vapes.
- Position UAVape as a vape-specific, COCO-native, failure-mode-aware data pipeline.

Evidence to use:

- public dataset inspection scaffold
- UAV litter review analysis
- UAVVaste inspection
- dataset unification notes
- comparison of TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste, UAV-BD, UAVVaste, HAIDA and SODA

### 2. Project Management

Learning outcome:

> Manage a significant design engineering project with high complexity and uncertainty.

Mapped AHEP-4:

- M14 Quality management

How UAVape should address this:

- Explain the pivot from full robotic cleanup to upstream dataset/perception/tasking infrastructure.
- Explain why physical pickup was scoped out.
- Explain why dataset quality became the central bottleneck.
- Present staged implementation as project-management evidence.
- Show Git checkpoints, logs, COCO backups, metadata audit trails, project status docs and implementation changelog as resource management.

Implementation stages to cite:

- Stage 0: Python dataset pipeline foundations
- Stage 1: React/FastAPI annotation MVP
- Stage 2A: single-image metadata editing
- Stage 2B: metadata coverage dashboard
- Stage 2C: batch metadata editing
- Stage 2D: review/curation
- Stage 2E: audit/export panel
- Stage 2F: scraper/ingest
- Stage 2F.1: duplicate review/force ingest
- public dataset inspection scaffold
- ML smoke-test scaffold

### 3. Design Engineering Process

Learning outcome:

> Create an original resolved response to complex challenges by applying design engineering tools and methods.

Mapped AHEP-4:

- M6 Integrated/systems approach
- M13 Materials, equipment, technologies and processes

How UAVape should address this:

- Show the integrated pipeline:

```text
Collect -> Review -> Annotate -> Audit/Export -> YOLO-ready dataset -> Train/Evaluate later -> Cleanup mapping/tasking later
```

- Justify React/FastAPI replacing Streamlit for annotation UX.
- Justify SAM 2 as a visual-prompt annotation assistant, not an automatic detector.
- Justify COCO as the source of truth for accepted annotations.
- Justify YOLO as the deployable detection baseline.
- Justify failure-mode metadata for analysis beyond aggregate mAP.
- Justify public dataset inspection before transfer learning or unification.

Tool limitations to discuss:

- SAM 2 does not detect vapes automatically from text; it proposes masks from human prompts.
- SAM 3 could support text-prompt proposals but is blocked by gated model access.
- YOLO smoke test proves pipeline function only, not accuracy.
- Public datasets cannot be blindly merged because their taxonomies, viewpoints, formats and licenses differ.
- Web-scraped imagery is useful for bootstrapping but not a substitute for controlled UAV field capture.

### 4. Validation

Learning outcome:

> Evaluate complex/ambiguous systems with appropriate design engineering methods, assessing social, environmental, technological and economic impact.

Mapped AHEP-4:

- M2 Problem analysis

Validation layers:

| Layer | Validation evidence |
|---|---|
| Dataset validation | image count, annotation count, positive/negative/hard-negative ratio, metadata coverage, duplicate audit, metadata/folder reconciliation, COCO integrity |
| Annotation validation | SAM-assisted review flow, accepted/rejected proposals, accept/delete/replace tests, multiple annotations per image, COCO `category_id = 1`, YOLO `class_id = 0`, annotation quality checks |
| Model validation | precision, recall, F1, mAP@50, mAP@50:95, false positives, false negatives, inference time/FPS, model size |
| Failure-mode validation | performance by surface, lighting, occlusion, clutter, condition, scale band, viewpoint, motion blur |
| Operational validation | whether detections can become map points, heatmaps or cleanup tasks for cleaners, councils, facilities teams or future robots |

Important:

The current YOLO smoke test is pipeline validation only, not performance validation.

### 5. Reflection

Learning outcome:

> Reflect critically on project work in the context of well-selected benchmarks and a growth mindset.

Mapped AHEP-4:

- M18 Lifelong learning

Reflection points:

- Initial ambition was a full drone/robot cleanup system.
- Scope shifted to upstream infrastructure because physical pickup is a separate major robotics challenge.
- Dataset quality and annotation consistency emerged as central bottlenecks.
- Streamlit was useful for prototyping but unsuitable for fast annotation, motivating React/FastAPI.
- The project evolved from "train YOLO" into a stronger dataset-engineering and failure-mode-evaluation contribution.
- Public datasets were inspected rather than blindly merged.
- Future work includes full field UAV data collection, video/temporal consolidation, geotagged cleanup maps and stakeholder testing.

### 6. Communication

Learning outcome:

> Synthesise design engineering outcomes in effective communication materials.

Mapped AHEP-4:

- M17 Communication

Visuals to include in the main report:

- full UAVape pipeline diagram
- React/FastAPI dataset engine architecture
- Collect -> Review -> Annotate -> Audit/Export -> YOLO-ready dataset diagram
- COCO vs YOLO data flow
- SAM 2 annotation workflow
- public dataset comparison table
- metadata coverage chart
- dataset composition ratio
- example accepted annotations
- failure-mode metadata examples
- future cleanup heatmap/tasking mockup

## Recommended Report Structure

### Abstract

Summarise the problem, pipeline, implementation, validation and future detection-to-tasking layer. Avoid claiming model accuracy unless a real evaluation has been completed.

### 1. Introduction

- vape waste problem
- why vapes are hazardous micro-e-waste
- cleanup remains manual
- UAV/computer vision opportunity
- dataset fragmentation/literature gap
- project aim/research question
- contributions
- report structure

### 2. Context and Literature Review

Organise this as an argument, not a topic dump:

- disposable vape litter as hazardous micro-e-waste
- the complete cleanup pipeline: scouting, perception, localisation, tasking, retrieval and disposal
- why this project focuses on upstream data, perception and tasking readiness rather than physical retrieval
- why data is the bottleneck: public litter datasets are fragmented across viewpoint, taxonomy, annotation format and metadata depth
- public datasets: TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste, UAV-BD, UAVVaste, HAIDA, SODA
- why annotation methods matter: classification, bbox, OBB, polygon, masks and COCO/YOLO conversion
- UAV litter benchmarks and small-object challenges
- video/VIS and temporal consolidation gap
- operational mapping and cleanup decision-support
- synthesised research gap

### 3. Design Requirements and System Architecture

- scope boundary
- not physical pickup
- perception/data-to-tasking pipeline
- design requirements table
- quantified success benchmarks / validation targets
- system architecture
- data architecture: metadata, COCO, YOLO
- safety/ethics
- risk plan

This chapter should define what counts as success before the Results chapter reports whether it was achieved. Example benchmark areas:

- dataset engine workflow completeness
- COCO audit validity
- metadata/folder consistency
- multiple annotation correctness
- YOLO pool export image/label/box counts
- metadata coverage and unknown counts
- public dataset comparison coverage
- YOLO smoke-test completion
- future stakeholder feedback targets for cleanup mapping

### 4. Dataset and Annotation Methodology

- data sources
- scraping/ingest pipeline
- staging/batch explanation
- deduplication
- review/curation
- positive/negative/hard-negative categories
- metadata schema
- SAM 2 annotation workflow
- COCO master
- YOLO pool export
- React/FastAPI interface
- audit/reconciliation

The Methodology can be organised around the three workstreams:

1. Dataset construction engine
2. Detection evaluation
3. Cleanup mapping / workflow concept

This is clearer than treating the app, YOLO and cleanup workflow as disconnected sections.

Preferred writing style for methodology subsections:

- keep each subsection concise and argument-led;
- start with the design problem created by the requirements and context;
- state the proposed implementation as a method, not as a chatty build log;
- justify key choices with relevant literature, standards, or established ML/design frameworks;
- end with a compact table, protocol, or decision summary where useful.

For example, the detection dataset protocol should read as: design problem -> framework-backed method -> experiment table. Avoid long descriptive paragraphs unless the detail is necessary for reproducibility.

### 5. Model Training and Evaluation

- YOLO smoke test
- why smoke test is not accuracy
- proposed baseline model ladder
- YOLO11n/YOLO11s
- train/val/test later
- precision, recall, F1, mAP@50, mAP@50:95
- hard-negative ablation
- transfer learning from UAVVaste
- failure-mode evaluation

### 6. Results

- dataset stats
- metadata coverage
- annotation workflow results
- public dataset inspection
- YOLO smoke test result
- UI/system validation
- limitations

The Results chapter should mirror the three workstreams:

1. Dataset engine results: counts, metadata coverage, audit/reconciliation, annotation examples.
2. Detection evaluation results: YOLO pool export and smoke-test evidence, with real accuracy deferred until the dataset is large enough.
3. Cleanup workflow concept results: mockups, stakeholder feedback or planned validation evidence if available.

### 7. Discussion

- why dataset construction matters
- SAM-assisted annotation value
- comparison to UAVVaste/SODA/TACO
- limitations: dataset size, web/staged data, domain shift, SAM errors, no field drone deployment yet
- operational implications
- future cleanup heatmap/tasking layer

The Discussion should recombine the three workstreams into one argument rather than repeating the Results structure mechanically.

### 8. Reflection

- scope decisions
- pivots
- technical learning
- project management
- design-engineering growth
- limitations and future development

### 9. Conclusion and Future Work

- summarise contribution
- full dataset scale-up
- train/evaluate YOLO
- UAVVaste/SODA comparisons
- video/temporal consolidation
- geotagged cleanup maps
- stakeholder testing
- future robotic retrieval integration

### Appendices

- dataset schema
- metadata fields
- public dataset registry
- annotation examples
- UI screenshots
- risk logs
- experiment configs

## Public Dataset Context

The UAV litter review paper discusses nine datasets.

### Non-UAV Datasets

| Dataset | Key characteristics | Relevance to UAVape |
|---|---|---|
| TrashNet | Controlled classification dataset; classes: glass, paper, cardboard, plastic, metal, trash; classification only | Literature context. Shows early waste datasets were not detection-ready. |
| TACO | Natural in-the-wild litter scenes; 1,500 images; 4,784 annotations; 60 categories / 28 super-categories; COCO-like polygons/masks | Useful for annotation format and augmentation ideas, but not UAV-specific. |
| MJU-Waste | RGB-D waste segmentation; non-UAV; segmentation/depth annotations | Useful for segmentation and modality comparison. |
| PlastOPol | Outdoor litter detection; 2,418 images; 5,300 annotations; one-class litter framing | Useful outdoor clutter comparison. |
| ZeroWaste | Industrial conveyor/MRF waste; 10,715 total context; 27,744 instances; classes include cardboard, soft plastic, rigid plastic, metal | Useful for domain-shift discussion, not direct UAVape training. |

### UAV-Based Datasets

| Dataset | Key characteristics | Relevance to UAVape |
|---|---|---|
| UAV-BD / BDW | UAV plastic bottle detection; 25,407 images; 34,791 instances; oriented bounding boxes | Useful for UAV small-object and annotation geometry comparison. |
| UAVVaste | UAV generic rubbish/litter; inspected locally with 772 images, 772 COCO image records, 3,718 annotations; class `rubbish`; bbox + segmentation polygons | Closest generic UAV litter baseline; useful for transfer learning and benchmark comparison, not directly vape-specific. |
| HAIDA | UAV/marine trash; review reports 1,319 annotated images, 6,475 instances, 456 no-litter images; garbage/bottles/plastic taxonomy needs inspection | Useful for marine/aerial monitoring and georeferencing context. |
| SODA | UAV small-object litter; 829 images; 6,719 annotations; classes include drink can, clear plastic bottle, glass bottle, other plastic bottle, drink carton, glass jar; polygon annotations | Strong relevance to UAVape as a UAV small-object benchmark. |

Key literature argument:

> Existing litter datasets are fragmented by viewpoint, taxonomy, annotation type, deployment context and metadata depth. UAVape responds with a COCO-native, vape-specific, failure-mode-aware construction pipeline.

## UAVVaste Implementation Details

Source: `remotesensing-13-00965-v2.pdf`

Key details:

- built a UAV-based rubbish detection dataset
- used COCO-pretrained transfer learning
- adapted anchor boxes using k-means IoU because COCO object sizes differ from UAVVaste small aerial litter
- tested YOLOv3, YOLOv4, YOLOv4-CSP, YOLOv4-tiny variants, EfficientDet-d1/d3, MobileNetV2 SSD
- used COCO-style metrics: mAP@50, mAP@50:95, size-specific AP/recall
- evaluated embedded hardware: Jetson Xavier NX, Raspberry Pi 4, Google Coral USB TPU, Intel Neural Compute Stick 2
- tested FP32, FP16, INT8 variants where relevant
- showed FP16 can give speed gains with little accuracy loss
- used georeferencing / GPS / camera calibration / FOV / altitude geometry to place detections on a map
- assumes nadir/downward camera
- notes future work around synthetic augmentation, image tiling, and better small-object detection

Useful UAVVaste results:

| Model | mAP@50 | mAP@50:95 | Notes |
|---|---:|---:|---|
| YOLOv4 FP32 | 0.785 | 0.476 | Best main metric in UAVVaste table |
| YOLOv4 FP16 | 0.784 | 0.473 | Similar accuracy with faster inference |
| YOLOv3 FP32 | 0.694 | 0.342 | Older YOLO baseline |
| EfficientDet-d3 | 0.751 | 0.440 | Strong accuracy but slower |

Why this matters:

UAVape should not only report mAP. It should also consider false positives/negatives, speed, model size, failure modes and eventual mapping/tasking.

## Metrics for UAVape

Recommended metrics:

| Metric | Meaning | Why it matters |
|---|---|---|
| Precision | When the model says "vape," how often is it correct? | Avoids sending cleaners to false vape locations. |
| Recall | Of all real vapes, how many did it find? | Missing hazardous battery-containing litter matters. |
| F1 | Balance of precision and recall | Useful compact comparison, but not enough alone. |
| mAP@50 | Detection quality at IoU 0.5 | Main comparable object-detection metric. |
| mAP@50:95 | Stricter COCO-style average | Shows localization quality. |
| False positives | Non-vapes detected as vapes | Important for hard-negative evaluation. |
| False negatives | Missed vapes | Important for environmental risk. |
| Inference time/FPS | Deployment practicality | Useful if moving toward UAV or field deployment. |
| Model size | Edge deployment practicality | Helps compare YOLO11n/s and future models. |
| Failure-mode breakdown | Performance by metadata field | Core UAVape contribution beyond aggregate mAP. |

Failure-mode fields:

- `surface`
- `lighting`
- `occlusion`
- `background_clutter`
- `condition`
- `scale_band`
- `viewpoint`
- `motion_blur`

## Model Experiment Plan

Current smoke-test result:

- YOLO pool: 12 images, 12 label files, 19 boxes
- smoke split:
  - train: 8 images, 15 boxes
  - val: 2 images, 2 boxes
  - test: 2 images, 2 boxes
- YOLO11n trained for 3 epochs
- prediction on 2 images produced 0 detections
- this is acceptable because the dataset is tiny
- this validates pipeline, not accuracy

Recommended model ladder:

1. YOLO11n
2. YOLO11s
3. optional YOLOv8n/s reference
4. RT-DETR later if time

Experiment ladder:

| Stage | Experiment | Purpose |
|---|---|---|
| A | Smoke test: tiny current dataset, YOLO11n, 3-5 epochs | Pipeline verification only |
| B | UAVape baseline: larger dataset, YOLO11n and YOLO11s, fixed split | Establish baseline metrics |
| C | Image-size test: 640 vs 960/1280 | Test small-vape detection sensitivity |
| D | Hard-negative ablation | Measure false-positive reduction |
| E | Transfer learning: COCO -> UAVape vs COCO -> UAVVaste -> UAVape | Test whether generic UAV litter helps |
| F | Failure-mode evaluation | Report performance grouped by metadata fields |

## Current Coded System State

Current React/FastAPI app covers:

- Collect
- Review
- Annotate
- Audit/Export
- dataset dashboard
- metadata editing
- batch metadata editing
- duplicate review / force ingest
- YOLO pool export
- public dataset inspection scaffold
- ML smoke-test scaffold

Current key implemented pipeline:

```text
scrape/search
-> staging batch
-> ingest/validate/deduplicate
-> Review queue
-> curate as positive/negative/hard_negative or reject
-> edit metadata
-> SAM 2-assisted annotation
-> COCO master
-> audit/export
-> YOLO-ready pool
-> ML smoke test
```

Important next steps:

- continue building the actual annotated vape dataset
- annotate many more positive images
- curate hard negatives and clean negatives
- improve metadata coverage
- inspect SODA and other public datasets
- later train real YOLO baselines
- later explore UAVVaste transfer
- later build detection-to-map/heatmap/tasking layer

## Future Cleanup Mapping Layer

This is conceptually important for the dissertation.

UAVape should not end at model predictions. The future operational layer is:

```text
detections
-> map points
-> heatmap of vape litter density
-> cleanup task list
-> evidence crops / confidence / hazard status
-> assigned / collected / verified status
-> possible route prioritisation for cleaners
-> future robot tasking
```

Planned fields:

- detection ID
- image or frame ID
- evidence crop
- confidence score
- model version
- estimated map point
- hazard status
- cleanup status: `uncollected`, `assigned`, `collected`, `verified`
- assigned cleaner/team if used
- verification image/status if used

Stakeholders:

- councils
- facilities/estate teams
- street cleaners
- environmental monitoring companies
- companies such as Ellipsis Earth that use ML/image-based litter mapping
- future robotic cleanup systems

This layer does not need to be fully implemented yet, but it should appear as future work and system vision.

## Writing Style Guidance

Write in concise, clear, design-engineering dissertation style.

Avoid:

- overclaiming
- saying SAM eliminates human bias
- pretending smoke-test accuracy matters
- pretending public datasets can be merged blindly
- focusing too much on physical robot pickup

Use:

- failure-mode-aware
- COCO-native
- SAM-assisted
- human-audited
- hazardous micro-e-waste
- dataset construction pipeline
- perception-to-tasking
- cleanup-ready decision support

Write naturally and directly. Use technical terms where needed, but keep explanations clear.

## Claims To Use Carefully

Safe claims:

- UAVape demonstrates a working dataset construction engine for vape-specific litter detection.
- UAVape creates an auditable path from messy image collection to COCO annotations and YOLO-ready data.
- The smoke test verifies that the ML pipeline is operational.
- Failure-mode metadata creates a route toward more informative evaluation than aggregate mAP alone.
- Public litter datasets are useful for comparison and transfer-learning hypotheses, but require careful mapping.

Claims to avoid unless later evidence supports them:

- "UAVape achieves robust vape detection."
- "The model is accurate."
- "SAM automatically labels vapes."
- "Public datasets can be merged into UAVape."
- "The system is ready for autonomous cleanup."

## Missing Information To Fill Later

The dissertation will need the following when available:

- final research question selection
- final dataset counts at write-up time
- final metadata coverage statistics
- final annotation count and examples
- final public dataset inspection status beyond UAVVaste
- real YOLO baseline results after more annotation
- stakeholder/user feedback if gathered
- screenshots of the final React/FastAPI app
- figure exports for pipeline, architecture, COCO/YOLO flow and future cleanup mapping
