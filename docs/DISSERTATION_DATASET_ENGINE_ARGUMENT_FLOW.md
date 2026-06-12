# UAVape Dataset Construction Engine: Dissertation Argument Flow

This document aggregates the current UAVape dataset-engine planning notes into one dissertation-facing structure. It is not a new implementation plan. It is a writing and argument map for the latter half of the dissertation, focused specifically on the dataset construction engine across:

```text
Design requirements -> Methodology -> Findings / Results -> Discussion
```

The purpose is to stop the report from reading as a list of tools. The argument should be:

> UAVape answers the research question by treating dataset construction as a design-engineering problem: fragmented vape/litter imagery is collected, curated, metadata-labelled, human-audited, annotated, checked, and exported into detection-ready data.

This document should be used as the single working bridge when writing the dataset construction engine sections.

## 0. Wider Dissertation Spine

This document covers only the first workstream in the wider dissertation plan. The overall write-up is being organised around three connected workstreams:

```text
Dataset Construction Engine
-> UAVape dataset and detection model
-> Cleanup mapping / UI workflow
```

The wider dissertation research question is:

> How can an integrated image detection dataset construction pipeline, combined with deep learning evaluation and workflow prototyping, overcome the structural barriers to identifying and operationalising disposable vapes as hazardous micro-e-waste in UAV-oriented imagery for UK urban environments?

These should not read as three separate projects. The dissertation argument is:

> Disposable vape litter detection needs more than a detector. It needs an auditable dataset construction pipeline, a detection-ready UAVape dataset/model evaluation workflow, and a future-facing cleanup workflow showing how detections become useful decisions.

The same structure should be used for each workstream:

```text
Design requirements
-> Methodology
-> Findings / Results
-> Discussion
```

The current state of the wider plan is:

| Workstream | Role in dissertation | Current planning state | Future document to add |
|---|---|---|---|
| 1. Dataset Construction Engine | Core contribution. Shows how fragmented vape/litter imagery becomes accessible, consistent, auditable, metadata-rich, COCO-native and YOLO-ready. | Covered in this document. | This file remains the DCE source of truth. |
| 2. UAVape dataset and detection model | Detection/evaluation layer. Tests whether the constructed dataset supports object detection and how data-source choices affect performance. | Partly covered in detection-methodology and ML-results notes. | `docs/DISSERTATION_DATASET_MODEL_ARGUMENT_FLOW.md` |
| 3. Cleanup mapping / UI workflow | Human-centred operational layer. Shows how future detections could become evidence-backed map points, heatmaps and cleanup tasks. | Partly covered in cleanup prototype discussion and UI workflow notes. | `docs/DISSERTATION_CLEANUP_WORKFLOW_ARGUMENT_FLOW.md` |

Recommended weighting:

| Workstream | Approximate emphasis |
|---|---:|
| Dataset Construction Engine | 50-60% |
| UAVape dataset and detection model | 25-35% |
| Cleanup mapping / UI workflow | 10-15% |

The single-story version is:

```text
DCE builds trustworthy data infrastructure.
UAVape dataset/model tests whether that data supports detection.
UI workflow shows why detections matter operationally.
```

## 1. Core Argument

The dataset construction engine is the dissertation's main design-engineering contribution. The model training and cleanup workflow depend on it, but they should not replace it as the central argument.

The dataset construction engine addresses the first part of that wider research question. Its narrower workstream question is:

> How can a dataset construction pipeline improve the accessibility, consistency, auditability, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

The dataset engine answers this by showing that vape imagery can be moved through a controlled pipeline:

```text
Raw image sources
-> staging / ingest
-> review and curation
-> metadata labelling
-> human-audited AI-assisted annotation
-> COCO source of truth
-> audit and diagnostics
-> YOLO export
-> downstream detection evaluation
```

The dissertation should keep the distinction clear:

| Layer | Role in the argument |
|---|---|
| Dataset construction engine | Main contribution. It makes fragmented imagery accessible, consistent, auditable and model-ready. |
| YOLO training/evaluation | Validation that the exported data is detection-ready, plus downstream performance evidence. |
| Cleanup workflow/wireframes | Future-facing operational concept showing why detections matter for decision support. |

## 2. Report Placement

Use this structure in the latter half of the dissertation:

| Dissertation area | Dataset-engine content |
|---|---|
| Design Requirements / System Architecture | Define what the dataset engine must achieve to answer the research question. |
| Methodology | Explain the pipeline and how each requirement was implemented and validated. |
| Results / Findings | Report the engine's evidence against the requirements, then show the final feature inventory. |
| Discussion | Interpret what the evidence proves, where it is limited, and how it supports model training and cleanup decision support. |

The clean sequence is:

1. **Design requirements** define success.
2. **Methodology** explains the process and validation approach.
3. **Findings** report whether each requirement was met.
4. **Feature inventory** shows what was ultimately built.
5. **Discussion** recombines the evidence into the research-question answer.

## 3. Design Requirements

These requirements should appear before the Methodology and Results. They translate the research question into testable claims.

| ID | Requirement / claim | Relation to research question | How to validate | Evidence / metric |
|---|---|---|---|---|
| DR1 | The system supports controlled multi-source dataset intake. | Tests whether fragmented image sources can become usable dataset inputs without losing source context. | Check whether scraped images, uploaded photos, uploaded video frames and synthetic candidates can enter Review without manual file surgery; verify scrape controls for backend, category, query text, image limit and slow mode. | Stage counts, source/batch records, scrape run summaries where available, upload batch records, Review queue state, duplicate/low-resolution/corrupt filtering counts. |
| DR2 | The system maintains structural dataset consistency. | Tests whether files, metadata, COCO and YOLO exports remain coherent as data moves through the engine. | Run or inspect metadata/folder diagnostics, COCO audit, duplicate audit and YOLO export checks. | COCO image/annotation count, audit status, mismatch counts, duplicate report, YOLO label/box counts. |
| DR3 | The system supports human curation before training use. | Tests whether candidate images are actively triaged rather than treated as automatically valid. | Count reviewed, curated and rejected images; inspect category assignment. | Curated count, rejected count, positive / hard-negative / negative counts. |
| DR4 | The system supports deliberate dataset balance. | Tests whether the training-candidate dataset can be shaped deliberately rather than collected accidentally. | Compare current positive / hard-negative / clean-negative ratio against the intended composition. | Current ratio, target ratio, needed-to-target counts. |
| DR5 | The system records failure-mode metadata for later evaluation. | Tests whether the dataset carries information needed for more than aggregate mAP. | Measure metadata coverage across the failure-mode fields. | Coverage and distributions for surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur. |
| DR6 | The system supports semi-automated VLM metadata labelling. | Tests whether metadata entry can be accelerated while remaining human-reviewable. | Count AI metadata suggestions, failures, confidence values, human edits and agreement/correction rates where logged. | Suggestion count, successful/failed suggestions, per-field confidence, AI-human agreement/correction metrics. |
| DR7 | The system supports human-audited AI annotation assistance. | Tests whether SAM2/DINO can reduce annotation burden without becoming automatic ground truth. | Count generated, accepted, cleared, deleted and corrected proposals; compare annotation time if available. | SAM2/DINO proposals created, accepted, cleared, correction events, first-click accuracy, mean time per accepted annotation. |
| DR8 | The system keeps synthetic data tunable, auditable and separate. | Tests whether the engine can expand candidate data under realistic transformation bounds without contaminating real annotations. | Check that synthetic generation exposes bounded controls for object scale, background source/category, object count, blur, noise, shadow, perspective, colour/hue shift and occlusion; verify transform previews and manual promote/reject review before synthetic data enters any training pool. | Synthetic settings summary, transform preview screenshots, generated count, promoted count, rejected count, promotion rate, separate folders/manifests, mixed-export status. |
| DR9 | YOLO readiness is achieved. | Tests whether accepted COCO annotations become model-readable object-detection data. | Export YOLO labels and verify image/label/box consistency. | YOLO label files, YOLO box count, `dataset.yaml`, export manifest. |
| DR10 | The system preserves decision traceability. | Tests whether the pipeline can be inspected and defended as a dataset-construction process. | Check that decisions, AI drafts, exports, backups and source-of-truth records are preserved. | JSONL logs, COCO backups, audit/export artifacts, manifest files, no auto-accept from AI drafts. |

Model-evaluation and cleanup-workflow requirements are deliberately excluded from the dataset construction engine requirement table. They belong to the separate UAVape dataset/model and cleanup workflow workstreams. For this section, validation stops at multi-source intake, curation, metadata, annotation, auditability, COCO source-of-truth management and YOLO-ready export.

DR1, DR2 and DR10 are intentionally distinct. DR1 asks whether data can enter and move through the pipeline. DR2 asks whether the dataset remains structurally coherent while moving through it. DR10 asks whether the process leaves a defensible decision trail after the work has happened.

### Design Requirements Paragraph

Use wording like:

> The requirements were derived from the research question rather than from software features alone. To answer whether a dataset construction pipeline can improve access to disposable-vape imagery, the engine had to demonstrate that images could be acquired from multiple sources, curated before training use, described with failure-mode metadata, assisted by AI without losing human control, checked for structural consistency, and exported into a model-readable format. The requirements therefore form the validation spine for the methodology and results.

## 4. Methodology

The methodology should describe a dataset-construction method first, then UAVape as the system that operationalises it. Do not begin with "I built a React app." Begin with the dataset problem and the pipeline response.

### 4.1 Methodology Logic

Use this order:

1. State the dataset-construction problem.
2. State the response: a multi-source, curated, metadata-rich, COCO-native, YOLO-exportable pipeline.
3. Introduce UAVape as the implementation mechanism.
4. Explain the stages: controlled scraping/upload intake, synthetic augmentation, curation, VLM-assisted metadata, annotation, audit/export.
5. Explain how validation was mapped to the design requirements.

### 4.2 Pipeline Overview

```mermaid
flowchart LR
  A["Raw image sources"] --> B["Staging and validation"]
  B --> C["Review and curation"]
  C --> D["Metadata labelling"]
  D --> E["COCO annotation"]
  E --> F["COCO master"]
  F --> G["Audit"]
  G --> H["YOLO export"]
  E --> I["Accepted mask cutouts"]
  I --> J["Synthetic copy-paste augmentation"]
  J --> C
  K["Hard negatives"] --> C
```

Methodology wording:

> The literature review identified dataset construction as a primary bottleneck in UAV-assisted litter detection. Existing datasets vary in viewpoint, taxonomy, annotation format and metadata depth, while disposable vapes are absent as a dedicated hazardous micro-e-waste class. Creating detection-ready vape data therefore required more than image collection alone: it required a structured process for acquiring, filtering, describing, annotating and exporting data in a consistent and auditable form.

> UAVape used a multi-source dataset construction pipeline combining real vape imagery, hard-negative distractors, synthetic UAV-style composites, failure-mode metadata, COCO annotations and YOLO export. The UAVape dataset engine, implemented with a React/FastAPI interface and Python data-processing scripts, operationalised this workflow so that collection, curation, annotation, audit and export could be carried out in one reproducible pipeline.

### 4.3 Data Acquisition And Source Strategy

The acquisition method should be framed as source-aware, not as one undifferentiated image pool.

| Source type | Role |
|---|---|
| Uploaded field/staged photos | Target-domain evidence for the object class and controlled in-field capture. |
| Uploaded video frames | Converts longer capture sessions into reviewable frames. |
| Web-scraped image candidates | Expands candidate diversity through controlled query runs, but only after curation. |
| External vape datasets | Auxiliary object diversity, subject to inspection and licensing. |
| Synthetic composites | Controlled augmentation using bounded transform settings and manual promotion, tested by ablation rather than treated as real evidence. |
| Hard negatives | False-positive pressure from visually similar non-vape objects. |
| Clean negatives | Background/no-object examples where useful. |

Key writing point:

> The app is not the method by itself. It is the infrastructure that makes the method repeatable and auditable.

Scraping should be described as controlled candidate acquisition rather than automatic dataset creation:

> The scraping workflow used Bing as the active backend and allowed the user to choose the image category, edit run-specific queries, set the maximum images per query, and enable slow mode to reduce request pressure. The backend clamps each run to a safe range of 1-50 images per query, records URLs found, downloaded, failed, accepted into Review and duplicates skipped, and moves accepted candidates into Review rather than directly into the curated dataset. Earlier DuckDuckGo-style scraping was superseded because rate limiting made it less reliable.

### 4.4 In-Field Data Sourcing

The in-field method should be presented as a UAV-oriented proxy method rather than a full UAV deployment.

Use the following argument:

> UAVape's field data sourcing was designed to reproduce the visual conditions that matter for UAV-style object detection: small target scale, downward and oblique viewpoints, outdoor ground textures, clutter, occlusion and visually similar hard negatives. An iPhone was used as a controlled low-altitude sensor proxy because practical constraints prevented UAV deployment during collection. This does not claim mechanical equivalence with a UAV platform, but it does target the visual variables that govern detector difficulty.

The dataset design used:

| Element | Purpose |
|---|---|
| Positive vape inventory | Covers colour, brand, shape and finish diversity. |
| Hard-negative lighter inventory | Tests confusion with vape-like non-vape objects. |
| Stations | Physical ground patches / capture locations. |
| Scenes | Object arrangements within a station. |
| Frames | Still images or decimated video frames from a scene. |
| Height and angle variation | Creates scale and viewpoint variation. |
| Surface variation | Reduces background shortcut learning. |
| Inventory rotation | Reduces overfitting to a small set of repeated products. |

Important caution:

> If the dissertation states `50 stations x 3 scenes x 5 frames = 2,490 images`, the arithmetic must be clarified. That expression equals `750`; therefore the final text should explain whether the higher count includes additional stills, video frames, extra stations or extra captures.

### 4.5 Curation And Hard-Negative Construction

Curation is central because raw data is not automatically valid data.

```mermaid
flowchart LR
  A["Raw candidate image"] --> B["Review"]
  B --> C["Positive"]
  B --> D["Hard negative"]
  B --> E["Clean negative"]
  B --> F["Rejected"]
  C --> G["Metadata and annotation"]
  D --> H["Metadata and empty-label training role"]
  E --> I["Optional empty-label training role"]
  F --> J["Excluded but logged"]
```

Writing point:

> The review stage separates candidate imagery from accepted dataset material. This is important for auditability because a scraped, uploaded or generated image is not treated as training data until it has passed a human curation decision.

### 4.6 Metadata Labelling And VLM Assistance

The metadata layer is the answer to the problem that aggregate mAP cannot explain failure modes.

| Metadata field | Purpose |
|---|---|
| Surface | Tests background texture effects. |
| Lighting | Tests daylight, overcast, shadow and low-light effects. |
| Background clutter | Tests clutter-driven misses and false positives. |
| Condition | Tests damaged, dirty, wet or partial vape appearance. |
| Viewpoint | Tests top-down, oblique and close-view variation. |
| Occlusion | Tests partial visibility. |
| Motion blur | Tests blur from camera/object movement. |
| Scale band | Tests small-object failure modes. |

Writing point:

> Metadata makes the dataset observable. It allows later results to be broken down by surface, lighting, clutter, occlusion, viewpoint, blur and scale rather than reported only as a single headline mAP value.

VLM assistance should be described as semi-automation, not as automatic truth:

> UAVape used VLM metadata suggestions to reduce the manual burden of describing each image. The VLM could suggest failure-mode fields such as surface, lighting, clutter and occlusion, but these values remained reviewable and editable by the user. The important result is therefore not only metadata coverage, but the extent to which metadata could be proposed automatically, where suggestions failed, and where human correction was required.

Scale-band note:

> Scale band should be derived from annotation geometry where possible, for example by comparing bounding-box area with full image area.

### 4.7 AI-Assisted Annotation

The report should say "human-audited AI-assisted annotation", not "automated labelling".

```mermaid
flowchart LR
  A["Curated positive image"] --> B["SAM2 or DINO+SAM2 proposal"]
  B --> C["Human review"]
  C --> D["Reject / clear"]
  C --> E["Refine"]
  C --> F["Accept"]
  F --> G["COCO master"]
  G --> H["YOLO export"]
```

Methodology wording:

> SAM2 and GroundingDINO were used as annotation assistants. SAM2 generated mask proposals from user prompts, while GroundingDINO could produce text-prompt box proposals that were then passed to SAM2. In both cases, proposals remained drafts until manually accepted. This preserves the COCO file as a human-reviewed source of truth and prevents foundation-model outputs from silently becoming ground-truth annotations.

### 4.8 Synthetic Data Tuning And Review

Synthetic generation should be framed as a controlled design space, not just as "more images".

| Synthetic control | Implemented options / bounds | Purpose |
|---|---|---|
| Images per run | 1-500 generated images. | Controls generation volume. |
| Foreground source | All cutouts or uploaded cutouts. | Controls vape appearance source. |
| Background source | All backgrounds, uploaded backgrounds or UAVVaste drone frames. | Controls domain/background source. |
| Background category | Any, pavement, grass, curb/road, far/UAV. | Targets deployment-like surfaces. |
| Scale preset | UAV high, UAV medium, close inspection, custom. | Controls object size realism. |
| Custom scale range | UI: min 1-80%, max 1-95%; backend clamps to 0.5-95% of background width. | Prevents unusably tiny or implausibly huge composites. |
| Objects per image | 1-3. | Allows isolated or clustered synthetic vapes. |
| Rotation | -180 to 180 degrees. | Randomises orientation. |
| Blur | 0-8 px. | Simulates camera/scale softness without unbounded distortion. |
| Noise | On/off, strength 0-20. | Adds mild image noise. |
| Shadow | On/off, strength 0-100, blur 0-20 px. | Helps composites sit on the background. |
| Perspective warp | On/off, strength 0-20%. | Simulates oblique view distortion. |
| Partial occlusion | On/off. | Simulates partly hidden litter. |
| Colour jitter | 0-50%. | Tests colour/lighting variation. |
| Hue shift | 0-45 degrees. | Tests colour variation without unconstrained recolouring. |
| Cutout cleanup | Alpha threshold 0-254, padding 0-80 px. | Removes poor cutout edges before generation. |

Writing point:

> Synthetic data was therefore controlled at two levels. First, generation was parameterised through bounded sliders and presets so that transformation ranges could be tuned before generation. Second, generated images remained reviewable artifacts: the user could inspect them, open enlarged previews, reject poor composites, promote acceptable examples, or promote visible batches. Promotion copied only selected synthetic images and labels into the synthetic YOLO pool, while real COCO annotations remained unchanged.

### 4.9 COCO Source Of Truth And YOLO Export

COCO is the master annotation format. YOLO is an export artifact.

```mermaid
flowchart LR
  A["Accepted human-reviewed annotations"] --> B["COCO master"]
  B --> C["Annotation audit"]
  C --> D["Duplicate / consistency checks"]
  D --> E["YOLO export pool"]
  E --> F["Dataset YAML"]
  E --> G["Model workstream handoff"]
```

Writing point:

> Editing YOLO labels directly would make the dataset harder to audit because YOLO labels are split-specific training artifacts. UAVape therefore stores accepted annotations in a COCO master file and generates YOLO labels during export. This preserves a single annotation source of truth while supporting downstream object-detection training.

### 4.10 Requirement-Led Validation Method

The methodology should explicitly say that validation was requirement-led.

| Requirement | Implementation method | Validation method |
|---|---|---|
| DR1 Controlled multi-source intake | Scraping, photo upload, video-frame upload and synthetic candidate entry points. Scraping includes Bing backend, category, run-specific queries, max images per query and slow mode. | Report stage counts, source/batch state, scrape/upload summaries where available, and filtering counts for duplicates, low-resolution or corrupt files. |
| DR2 Structural consistency | Central dataset-state metrics, metadata/folder diagnostics, COCO source of truth and YOLO export checks. | Run or inspect COCO audit, duplicate audit, metadata/folder diagnostics and export counts. |
| DR3 Human curation | Review workflow for positive, negative, hard_negative and rejected decisions. | Report curated, rejected and category counts. |
| DR4 Dataset balance | Dataset composition dashboard. | Report current ratio versus target ratio. |
| DR5 Failure-mode metadata | Metadata fields and batch editing. | Report metadata coverage and field distributions. |
| DR6 VLM metadata assistance | OpenAI/VLM metadata suggestions with editable final metadata values. | Report suggestion count, success/failure count, confidence, and human correction/agreement metrics where logged. |
| DR7 AI-assisted annotation | SAM2 and DINO/SAM2 draft proposals with manual accept/reject. | Report proposal counts, accept/reject/clear/edit counts and timing if available. |
| DR8 Synthetic tuning and control | Bounded copy-paste generation with transform previews, cutout cleanup, review and promotion, kept separate from real COCO. | Report transform settings, preview evidence, generated/promoted/rejected counts, separate folders and mixed-export status. |
| DR9 YOLO readiness | COCO-to-YOLO export and export manifests. | Verify label files, box counts, dataset YAML and export summary. |
| DR10 Decision traceability | JSONL logs, backups, reports, diagnostics and no auto-accept from AI drafts. | Show logs, reports, backups and source-of-truth file structure. |

Methodology paragraph:

> The dataset engine was evaluated using a requirement-led validation approach. The design requirements define what needed to be proven, while the methodology explains how those requirements were implemented and measured. This avoids repetition: the requirement table states the claim, the method table links the claim to system mechanisms and evidence sources, and the findings table reports the observed values.

## 5. Findings / Results

The Results chapter should not start by saying "the app has these tabs." It should report against the requirements first, then show the feature inventory as evidence of the implemented system.

### 5.1 Findings Against Design Requirements

Use this as the main results table for the dataset engine. The result values are scoped to the dataset construction engine only; later model training and cleanup workflow findings should be reported in their own workstream tables.

| Requirement | Finding to report | Result value |
|---|---|---|
| DR1 Controlled multi-source intake | The engine provided intake routes for scraping, photo upload, video-frame upload and synthetic candidates. | Current final folders contain 661 originals, 645 curated images, 15 rejected images and 0 remaining in review/staging. Scraping supports Bing backend, category selection, run-specific query text, max images per query, slow mode, duplicate filtering and low-resolution/corrupt filtering. The current clean snapshot does not contain `scrape_runs.jsonl`, so final scrape tries/outputs cannot be numerically reported from the active logs. |
| DR2 Structural consistency | Metadata, folders, COCO and YOLO state were checked and discrepancies were documented. | Current COCO contains 459 images, 644 vape annotations and one class, `vape`. The last saved annotation audit recorded 421 COCO images, 595 annotations, 0 errors and 0 warnings, but this audit artifact is stale against the current COCO snapshot. Current duplicate and reconciliation reports are not present in the active snapshot. |
| DR3 Human curation | Candidate images were separated into positive, hard-negative and rejected categories before training use. | Curation log: 746 entries across 661 unique files. Latest curation state: 458 positive, 188 hard-negative and 15 rejected/reject images. |
| DR4 Dataset balance | The active curated dataset composition was visible and measurable. | Excluding rejected images, the accepted curation mix was approximately 70.9% positive and 29.1% hard-negative. Including rejected images, the full reviewed mix was approximately 69.3% positive, 28.4% hard-negative and 2.3% rejected. No clean-negative subset is present in the current final counts. |
| DR5 Failure-mode metadata | Metadata fields were available for later failure-mode analysis and coverage was measurable. | Known-field coverage from metadata suggestions: surface 82.2%, lighting 84.3%, background clutter 100.0%, condition 80.0%, viewpoint 83.8%, occlusion 99.8%, motion blur 100.0%, scale band 12.5%. |
| DR6 VLM metadata assistance | The system semi-automated metadata entry using VLM suggestions while keeping values reviewable. | Metadata suggestion log: 790 entries for 661 unique files; 650 successful suggestions and 140 failures. The active snapshot does not contain `ai_metadata_review_log.jsonl`, so AI-human agreement/correction rates cannot be reported from the current final logs. |
| DR7 AI-assisted annotation | SAM2 and DINO/SAM2 generated draft proposals while COCO remained human-accepted only. | SAM2 review log: 1,731 events, including 880 proposals created, 693 accepted, 77 cleared, 37 accepted annotations deleted and 44 polygon edits. Logged proposal accept rate was 78.7%; first-click success was 90.3%; mean accept time was 1.43 seconds. |
| DR8 Synthetic tuning and control | Synthetic candidates were generated through bounded transformation controls, previewed/reviewed by the user, and kept separate from real curated data and real COCO. | Synthetic controls include scale presets, custom scale range, object count, background source/category, blur, noise, shadow, perspective, colour/hue shift, occlusion and cutout cleanup. In the current final dataset snapshot, synthetic generated/promoted folders contain 0 generated images, 0 promoted images and 0 synthetic labels, so synthetic should be reported as a supported audited workflow, not as a measured contributor to the final DCE dataset. |
| DR9 YOLO readiness | Accepted COCO annotations exported into YOLO-compatible labels and dataset files. | `data/yolo_export/all` contains 414 images, 414 labels and 595 boxes. The training-batch export summary records 502 images, 502 labels, 509 boxes and 0 skipped files, including 377 positive images with 509 boxes and 125 hard-negative images with empty labels. |
| DR10 Decision traceability | Logs, source-of-truth files and export artifacts preserved the decision trail. | Evidence includes `coco_master.json`, curation logs, SAM2 review logs, AI metadata suggestion logs, annotation session logs, deleted-image logs, export manifests, skipped-file reports and export summaries. AI proposals remain drafts until manually accepted, so COCO is not automatically overwritten by model output. |

Results wording:

> The results are reported against the design requirements rather than as a disconnected list of interface features. This makes the validation traceable: the requirements define success, the methodology explains how the system was built and tested, and the findings show whether the system met those criteria.

### 5.2 Core Dataset Engine Features

This table is the feature inventory. It belongs after the requirement findings, because it shows what was built as evidence of the final design response.

| Feature | What it does | Result / evidence to report | Requirement(s) |
|---|---|---|---|
| Collection / scraping | Finds image candidates and brings them into the pipeline through controlled query runs. | Backend, category, query text, max images per query, slow mode, URLs found, images downloaded, failures, duplicates skipped, weak-signal warnings if scrape logs are present. | DR1, DR3, DR10 |
| Photo upload | Adds field or staged still images into the dataset engine. | Upload batch ID, uploaded image count, review/stage counts. | DR1, DR10 |
| Video upload / frame extraction | Converts video capture into reviewable image frames. | Uploaded video batch ID, frame count, skipped near-duplicates if used. | DR1, DR10 |
| Staging / batch ingest | Holds new batches before Review. | Batch size, accepted count, rejected/skipped count, corrupt or low-resolution count. | DR1, DR2 |
| Duplicate detection | Prevents repeated images from silently entering the dataset. | MD5 duplicates, pHash near-duplicates, filename collisions, source URL duplicates. | DR2, DR10 |
| Review / curation | Classifies candidates as positive, negative, hard_negative or rejected. | Review queue count, curated count, rejected count, category counts. | DR3, DR4, DR10 |
| Dataset composition dashboard | Shows active curated training-candidate composition. | Positive / hard-negative / clean-negative ratio and target comparison. | DR4 |
| Metadata editing | Adds image-level failure-mode fields. | Metadata coverage and distributions. | DR5 |
| Batch metadata editing | Applies metadata updates to selected image groups. | Number of images updated and before/after coverage. | DR5, DR10 |
| AI metadata suggestions | Suggests metadata fields for human review. | Suggestion count, failures, confidence, agreement/correction rate if logged. | DR6, DR10 |
| SAM2 annotation | Converts prompts into draft masks/boxes. | Proposal count, accepted count, rejected/cleared count, correction count, time if logged. | DR7, DR10 |
| GroundingDINO + SAM2 drafts | Uses text-prompt boxes and SAM2 masks as annotation drafts. | Raw DINO proposals, SAM2 drafts, accepted/rejected draft count. | DR7, DR10 |
| COCO master annotations | Stores accepted vape annotations as source of truth. | COCO image count, annotation count, category ID check, backups. | DR2, DR9, DR10 |
| YOLO export pool | Converts accepted COCO annotations into YOLO-compatible images/labels. | Exported images, label files, box count, `dataset.yaml`, manifest. | DR9 |
| Synthetic generation and review | Generates bounded synthetic samples, previews transform effects and requires promotion before training use. | Transform settings, preview screenshots, generated, promoted, rejected, promotion rate, diversity evidence. | DR8, DR10 |
| Audit / export panel | Runs quality checks and export scripts. | Annotation audit, duplicate audit, dataset report, export status. | DR2, DR9, DR10 |
| Dataset consistency diagnostics | Compares metadata, folders and COCO records. | Mismatch count, orphan files, duplicate records, reconciliation report. | DR2, DR10 |
| Public dataset inspection scaffold | Supports comparison with public litter datasets before transfer/merging. | Dataset registry and comparison matrix. | Contextual investigation |
| Model handoff scaffold | Verifies that exported YOLO data can enter later model work. | Export files, split-ready labels and dataset YAML; report model performance in the model workstream, not DCE. | DR9 / model handoff |

### 5.3 Actual Metrics Exposed By The Engine

This table prevents the Results chapter from drifting into invented validation. It lists what the app actually measures or exposes in the current implementation.

| Engine area | Metrics exposed by the app/code | Current evidence status |
|---|---|---|
| Collection / scraping | Backend, category, query text, max images per query, slow mode, last run ID, URLs found, downloaded, failed, accepted into Review, duplicates skipped, low-resolution/corrupt skipped, weak-signal warnings. | Implemented in collection and dataset-state services, but current active snapshot does not contain `data/metadata/scrape_runs.jsonl`; final scrape numbers cannot be reported from current logs. |
| Upload / batch grouping | Batch key, source type, total images, stage counts, category counts. | Available through batch validation summaries and metadata records. |
| Curation | Review/curated/rejected folder counts, category counts, ratios and needed-to-target counts. | Current result values are reported in DR1, DR3 and DR4. |
| Metadata coverage | Done/total, missing/failed, per-field coverage, per-field value distributions. | Current result values are reported in DR5. |
| VLM metadata | Suggested images, suggested fields, failed suggestions, average confidence, low-confidence fields, human-reviewed rows, changed/unchanged rows, agreement/correction rates. | Suggestion/failure counts exist in current logs; current human-review log is missing, so agreement/correction rates are not reportable from the active snapshot. |
| SAM2 annotation | Proposals created, accepted, cleared, deleted annotations, polygon edits, accept rate, first-click accuracy, interaction efficiency, correction events and mean time to accept. | Current result values are reported in DR7. |
| COCO state | COCO image count, annotation count, annotated positives and unannotated positives. | Current result values are reported in DR2 and DR9. |
| Audit / export | Annotation audit artifact, duplicate audit artifact, YOLO export artifact, mixed export artifact, manifest generation and dataset report generation. | Annotation audit and YOLO export artifacts exist; duplicate/reconciliation/dataset-report artifacts are missing in the active snapshot. |
| YOLO readiness | YOLO label files, YOLO boxes, dataset YAML, export manifest and training-batch export summary. | Current result values are reported in DR9. |
| Synthetic workflow | Generation settings, transform previews, cutout cleanup settings, generated images/labels, promoted images/labels, rejected/reset decisions, mixed real+synthetic pool status. | Current synthetic generated/promoted folders are empty, so synthetic is a capability and control result rather than a quantity result in this snapshot. |

### 5.4 DCE-Specific Discussion Evidence

These points belong in the DCE discussion. Model performance, edge deployment and cleanup UI feedback should be handled in their own workstream sections.

| Theme | DCE discussion point | Evidence / caution |
|---|---|---|
| SAM2 worked best on clear vapes | SAM2 was useful when the vape was visually clear and close enough for the user to click the right region. | Supported by accepted SAM2 proposals and low mean accept time, but should be discussed as annotation-assistance quality, not detector accuracy. |
| SAM2 struggled on ambiguous appearances | Light purple, dark purple, light green, translucent vapes, translucent tips, occluded vapes, same-colour occlusion and far-away/high-distortion vapes were difficult. | Use as qualitative failure-mode discussion from annotation iteration; do not overclaim without per-category counts. |
| Annotation tooling became a limitation | Adding polygon nodes and correcting masks increased complexity; some vapes had to be rejected or reworked when the tool could not produce usable annotation quickly. | Reflected by clears, deletes and polygon-edit events in the SAM2 log. |
| Human review remained necessary | AI mode and SAM2 were useful, but slow loading and proposal errors meant automation could not replace human judgement. | Supports the design decision that drafts never auto-write to COCO. |
| Metadata semi-automation was valuable but approximate | VLM suggestions accelerated metadata entry, but the final report should treat confidence, failures and human edits as validation evidence. | Current suggestion/failure counts exist; current human correction log is missing. |
| Workflow speed mattered | Keyboard shortcuts, immediate metadata saving, batch views and measurement dashboards were added because dataset construction is a repeated workflow, not a one-off form. | Supports the DCE as a designed workflow system rather than a static annotation script. |
| Metrics became part of the tool | The app embedded SAM2, metadata, batch and export metrics so the dataset engine could be evaluated while being used. | Links directly to the requirement-led results table. |
| Transfer beyond vapes is plausible but not proven | The DCE is intentionally framed as a dataset construction engine, not only a vape labeller, but transfer to other litter classes remains future work. | Safe discussion claim: the architecture is transferable; only vape-specific evidence is validated here. |

## 6. Discussion

The Discussion should not repeat the features. It should recombine the evidence into an answer to the research question.

### 6.1 Answer The Research Question

Use this structure:

| Research-question term | What UAVape showed | Evidence |
|---|---|---|
| Multi-source access | Fragmented images could be brought into a single review/annotation/export workflow. | Stage counts, batch/source grouping, upload/scrape/synthetic intake capabilities. |
| Consistency | Metadata, folders, COCO annotations and YOLO exports could be checked and reconciled. | COCO state, audit/export artifacts, diagnostics where available. |
| Human control | Candidate data, metadata suggestions and AI annotation drafts required human decisions before becoming final dataset material. | Curation logs, metadata suggestion logs, SAM2 review logs, no auto-accept rule. |
| Detection-readiness | Accepted annotations could be converted into YOLO-readable data. | YOLO export counts, label files, box counts, dataset YAML and export manifest. |
| Traceability | Human decisions, AI drafts, backups and source-of-truth records were preserved. | JSONL logs, export summaries, manifests and COCO source-of-truth file. |

Discussion wording:

> UAVape demonstrates that the bottleneck for disposable-vape detection is not only model choice. Before robust detection can be evaluated, the imagery must first become accessible, curated, metadata-labelled, annotated, traceable and exportable. The dataset engine addresses this upstream infrastructure gap by turning fragmented candidate imagery into a structured COCO-native and YOLO-ready dataset pipeline.

### 6.2 What Was Proven

Make these claims if supported by final evidence:

| Claim | Safe wording |
|---|---|
| Pipeline integration | The pipeline connected collection, review, metadata, annotation, audit and export in one workflow. |
| Human-audited annotation | AI proposals accelerated annotation possibilities but did not automatically alter ground truth. |
| Metadata observability | VLM-assisted and editable metadata made later failure-mode evaluation possible. |
| Export readiness | Accepted COCO annotations could be exported into YOLO format and used for downstream training. |
| Reproducibility | Logs, backups and audits made the dataset construction process inspectable. |

### 6.3 What Was Not Proven

Be explicit about limits:

| Avoided overclaim | Better discussion wording |
|---|---|
| UAVape robustly detects vapes. | Detector performance depends on final dataset scale, split quality and validation results. |
| SAM/DINO automate labelling. | SAM/DINO provide draft proposals that require human acceptance. |
| VLM metadata is ground truth. | VLM metadata provides editable suggestions; final metadata requires human review or at least traceable acceptance. |
| Synthetic data improves real detection. | Synthetic data is a controlled augmentation source whose value must be tested by real held-out ablation. |
| Public datasets can simply be merged. | Public datasets require inspection for taxonomy, format, viewpoint, licensing and annotation compatibility. |
| UAVape is a deployed cleanup/UAV system. | UAVape is upstream dataset and perception infrastructure; cleanup mapping remains a future decision-support layer unless validated separately. |

### 6.4 Design-Engineering Interpretation

This is where the report should connect back to Imperial design-engineering expectations:

> The dataset engine is a design response, not merely a software tool. It converts an ill-structured environmental data problem into a controlled workflow with explicit states, review gates, VLM-assisted metadata, human-audited annotation, source-of-truth records and validation checks. The design value is therefore in the infrastructure around the model: how data is collected, made trustworthy and prepared for modelling.

### 6.5 Boundary To Later Workstreams

The dataset-engine discussion should hand off to the model and UI sections without trying to report their results here.

Use these bridges:

> The model workstream tests whether the curated and exported data can support vape object detection. The dataset-engine section stops at explaining how that data was constructed, audited and made export-ready.

> The cleanup workflow workstream later explains how detections could become operational decision support. The DCE section should not claim cleanup deployment.

## 7. Figure And Table Checklist

Use these as the core dataset-engine visuals:

| Figure/table | Best section | Purpose |
|---|---|---|
| Dataset construction pipeline diagram | Methodology | Shows the whole engine logic. |
| Data source table | Methodology | Explains source-aware acquisition. |
| In-field station/scene/frame diagram | Methodology | Explains controlled collection and leakage risk. |
| Metadata schema table | Methodology | Defines failure-mode labels. |
| Annotation workflow diagram | Methodology | Shows SAM2/DINO as human-reviewed drafts. |
| COCO-to-YOLO export diagram | Methodology | Shows source of truth and export logic. |
| Design requirements table | Design requirements chapter | Defines validation criteria. |
| Findings against design requirements table | Results | Reports whether criteria were met. |
| Core dataset engine features table | Results | Summarises final implemented system. |
| Synthetic control row | Results | Shows synthetic data as controlled and separate in the current DCE snapshot. |
| Limitations / overclaims table | Discussion | Keeps claims defensible. |

## 8. Single Narrative For The Latter Half

Use this as the internal test for every paragraph:

> The requirements define what dataset construction needed to prove; the methodology explains how UAVape operationalised that process; the findings show that the pipeline produced curated, traceable, metadata-rich and YOLO-ready data; and the discussion argues that this upstream infrastructure is the necessary foundation for disposable-vape detection.

## 9. Source Notes

This document aggregates and simplifies material from:

| Source file | Used for |
|---|---|
| `docs/DISSERTATION_DATASET_ENGINE_FEATURES_AND_VALIDATION_PLAN.md` | Requirements, findings tables, feature inventory, dissertation placement. |
| `docs/M1_DATASET_CONSTRUCTION_PIPELINE_DRAFT.md` | Polished methodology structure and stage-by-stage dataset construction wording. |
| `docs/ENGINE_VALIDATION_METRICS.md` | Metric definitions for annotation, metadata, audit/export and model-readiness validation. |
| `docs/DETECTION_METHODOLOGY_FLOW.md` | Handoff from dataset engine to YOLO formatting, splitting, evaluation and error analysis. |
| `docs/SYNTHETIC_DATA_METHOD_AND_VALIDATION.md` | Synthetic data framing and validation logic. |

Use this file as the main writing bridge. Use the source files only when you need more detailed wording, equations or implementation specifics.

## 10. Current Overleaf Integration Plan

This section records the live integration plan so the dissertation merge does not drift across chats.

### 10.1 Working Principle

The Overleaf dissertation is the final source, but this MD remains the DCE planning and drafting anchor. Do not create additional DCE planning files unless necessary. New DCE material should be drafted here or in chat first, then converted into Overleaf-ready LaTeX section by section.

The current task is not to paste this MD into the dissertation wholesale. The task is to merge:

| Source | What to preserve |
|---|---|
| Current Overleaf dissertation | Overall narrative flow, literature-to-investigation build-up, existing figures, system scope placement, and any earlier DCE method ideas worth saving. |
| Recovered older DCE method draft | "Data factory" framing, sourcing deficit rationale, SAM2 Mode workflow, keyboard shortcuts, FCA/interaction-efficiency/time-reduction metrics, VLM-vs-segmentation distinction, scale-band-from-geometry idea, duplicate audit, COCO source of truth and YOLO export. |
| This DCE argument-flow MD | Clean DR alignment, controlled intake/curation structure, metadata and VLM framing, human-audited annotation framing, synthetic tuning/review controls, audit/export logic, results mapping and discussion boundaries. |

### 10.2 Current Section Order

The DCE integration should proceed in small blocks:

| Step | Overleaf area | Status | Action |
|---|---|---|---|
| 1 | Design Requirements | In progress / DCE drafted | Keep DCE-DR1 to DCE-DR10. UAVape model and UI DRs remain provisional until their own packets are reviewed. |
| 2 | Methodology: DCE | Next | Replace current weak DCE placeholder with a hybrid method that preserves the older draft's useful details and this MD's cleaner structure. |
| 3 | Results: DCE | Later | Build results directly against DCE-DR1 to DCE-DR10 using the findings table in this MD. |
| 4 | Discussion: DCE | Later | Replace rough SAM/SAM3 notes with DCE interpretation, limitations and future-work framing. |
| 5 | UAVape dataset/model | Wait | Do not lock DRs/results/discussion until the updated UAVape method/results/discussion packet is provided. |
| 6 | Cleaner workflow | Wait / minor edits later | Keep current UI workflow material provisionally; align later with the final three-workstream narrative. |

### 10.3 DCE Method Integration Plan

The new DCE Method should replace the Overleaf subsection beginning:

```latex
\subsection{Overcoming the structual barriers to UAV-Litter Data Creation: Data Engineering (The Dataset Construction Pipeline (DCP))}
```

and ending before:

```latex
\subsection{Cleaner Workflow}
```

The replacement should be a hybrid, not a direct paste from either source.

| Method subsection | Main content | Source priority |
|---|---|---|
| DCE rationale and role | Dataset construction as the upstream structural barrier; DCE as a generalised "data factory" / infrastructure layer. | Older draft + MD framing |
| Pipeline overview | Raw sources -> staging/validation -> review/curation -> metadata -> annotation -> COCO master -> audit -> YOLO export. | MD |
| Controlled intake | Upload, video frames, web scraping, external candidates and synthetic candidates; scraping as candidate acquisition, not automatic dataset creation. | MD + old sourcing rationale |
| Synthetic data creation | Outdoor backgrounds easier to obtain than isolated vape objects; bounded controls; transform preview; manual promote/reject; synthetic kept separate. | Older draft + MD |
| Human-audited annotation | SAM2 Mode, click/re-click/enter workflow, keyboard shortcuts, human acceptance before COCO; keep FCA, interaction efficiency and time-reduction metrics if supported by results. | Older draft + MD |
| Metadata and VLM assistance | VLMs used for descriptive metadata rather than pixel-accurate annotation; metadata fields; scale band derived from geometry where possible; human review/editability. | Older draft + MD |
| Audit and export | Duplicate detection, COCO as source of truth, YOLO as export artifact, logs/backups/manifests. | Older draft + MD |
| Validation bridge | End by saying results are reported against DCE-DR1 to DCE-DR10. | MD |

### 10.4 Important Scope Decision: DINO/SAM2

GroundingDINO + SAM2 should not be treated as a core rigorously validated method in the current DCE Method unless final evidence is provided. It belongs mainly in Discussion/Future Work as an explored AI-mode direction:

| Topic | Dissertation placement |
|---|---|
| SAM2 click-based annotation workflow | DCE Method and Results, because it was actively used/logged. |
| GroundingDINO prompt proposals + SAM2 automation | Discussion/Future Work or exploratory iteration, unless later evidence supports a full method/result claim. |
| SAM3 access issue | Discussion/Future Work / limitations, not core method. |

### 10.5 Writing Rules For The DCE Method

| Avoid | Use instead |
|---|---|
| "DCP" and "DCE" interchangeably | Define once. Prefer "Dataset Construction Engine (DCE)"; use "pipeline" only as workflow language. |
| "Automated annotation" | "Human-audited AI-assisted annotation" or "draft proposal". |
| "Free from error" | "Reduces manual friction while preserving auditability." |
| "VLM metadata is ground truth" | "VLM metadata suggestions remained reviewable/editable." |
| Repeating UAVape field sourcing | Keep DCE method focused on construction infrastructure; leave inventory/station/scene/frame details in UAVape dataset/model method. |
| Final dataset/model metrics | Wait for the UAVape dataset/model packet. |

### 10.6 Immediate Next Action

Draft the DCE Method in chat first for review. After approval, convert it into an Overleaf-ready LaTeX block and patch the local Overleaf copy. The user will then paste the same block into their live Overleaf project.

## 11. Draft Write-Up: DCE Methodology Section

This section is the current working draft for the dissertation's Dataset Construction Engine Methodology subsection. It is intentionally separated from the planning notes above so it can be copied, revised, and later converted into Overleaf-ready LaTeX.

### Dataset Construction Engine Method

As established in the literature review and contextual investigation, one of the main structural barriers to UAV-oriented disposable vape detection is not only the absence of a trained model, but the absence of a practical process for creating the dataset that such a model requires. Existing litter datasets are fragmented across viewpoints, object categories, annotation formats and metadata depth. Commercial annotation tools also tend to assume that the user already possesses a clean and sufficiently large image set. For a novel hazardous micro-WEEE class such as disposable vapes, this assumption does not hold: images must first be sourced, filtered, annotated, described, audited and exported before model training can begin.

To address this, a Dataset Construction Engine (DCE) was developed as the infrastructure layer for SRQ1. The DCE functions as a controlled "data factory" for image-detection dataset construction. Its central purpose is to combine three acquisition routes that would otherwise remain fragmented: real-data upload, AI-assisted web scraping, and synthetic data creation. These routes are then connected to a common workflow for review, curation, metadata labelling, human-audited annotation, audit and YOLO export. The aim was therefore not simply to build an annotation interface, but to make the construction of UAV-oriented micro-WEEE datasets more accessible, auditable and repeatable.

The DCE workflow followed the sequence:

```text
real uploads / video frames / scraped images / synthetic candidates
-> staging and validation
-> review and curation
-> metadata labelling
-> human-audited annotation
-> COCO source of truth
-> audit and diagnostics
-> YOLO export
```

This workflow was designed around a human-in-the-loop principle. In this context, human-in-the-loop means that AI tools can propose or accelerate parts of the workflow, but the final dataset state is controlled by the user. No scraped, uploaded, generated or AI-annotated item automatically becomes training data. Candidate images first enter a review state, and AI annotation outputs remain drafts until accepted by the user.

The DCE was therefore evaluated as a pipeline rather than as a single interface. Each major workflow stage produced evidence for a specific design requirement: intake and curation were tested through source records and category counts; metadata assistance through coverage and VLM suggestion logs; annotation through SAM2 interaction logs; synthetic generation through bounded settings and promotion decisions; and export readiness through COCO and YOLO audit artifacts. The Results chapter uses these logged states to show whether the DCE actually met the requirements rather than simply listing features that were implemented.

**Design requirements addressed:** DCE-DR1 to DCE-DR10.

### Controlled Image Intake

The first methodological requirement was to overcome the sourcing deficit. Disposable vape litter imagery is not available as a mature UAV dataset, so the DCE needed to support multiple intake routes rather than rely on one collection method. The engine therefore accepted uploaded field or staged images, uploaded video frames, web-scraped image candidates, external candidate datasets and synthetic generated images.

Uploaded still images and video-derived frames were used for real or staged evidence. These files entered the same dataset state system and were grouped through source and batch records so that provenance remained visible. This was important because real-world images, scraped images, hard negatives and synthetic candidates have different methodological roles and should not be collapsed into an undifferentiated image pool.

The scraping module was designed as controlled candidate acquisition rather than automatic dataset creation. The user could choose the image category, edit the query text, set the maximum number of images per query and enable slow mode to reduce request pressure. Bing was used as the active scraping backend after earlier scraping approaches proved more vulnerable to rate limiting. Scraped images were filtered for duplicate, low-resolution or corrupt files before entering Review. They did not directly enter the curated dataset. This meant scraping could increase candidate diversity while preserving human control over final inclusion.

This controlled intake process allowed the DCE to treat collection as a reviewable dataset-construction stage. A scraped image, uploaded frame or external image was therefore only a candidate until it had passed curation.

This part of the method was validated by checking whether each intake route produced a traceable dataset state. For uploads and video frames, the evidence came from source or batch records, stage counts and whether files reached the Review queue without manual folder editing. For scraping, the validation focused on whether the system recorded the query configuration and run outcome: backend used, category selected, query text, maximum images requested, slow-mode state, URLs found, images downloaded, failed downloads, duplicates skipped, low-resolution or corrupt images skipped, and images accepted into Review. The exact scrape-run values should be reported in the Results section from the final scrape logs [insert final scrape log table/counts here]. The key methodological test was not whether every scraped image was useful, but whether scraping became a controlled and auditable candidate-acquisition route.

**Design requirements addressed:** DCE-DR1, DCE-DR5.

### Review, Curation And Dataset Balance

The review stage separated raw candidate imagery from accepted dataset material. Each candidate image could be classified as a positive vape image, a hard-negative image, a clean-negative image or a rejected image. This classification step was necessary because a vape detector needs more than positive examples. It also needs difficult non-vape examples that test whether the model has learned the vape class boundary rather than a loose rule based on colour, scale or cylindrical shape.

Hard negatives were therefore treated as a deliberate dataset component. Objects such as lighters, pens, markers or small cylindrical debris can resemble disposable vapes from low-altitude or oblique viewpoints. By explicitly reviewing and storing hard negatives, the DCE made false-positive pressure part of dataset construction rather than an afterthought during model evaluation.

The DCE also exposed category counts and composition ratios. This allowed the dataset to be shaped deliberately instead of being passively determined by whichever images were easiest to collect. The purpose was not only to increase volume, but to maintain an interpretable balance between positives, hard negatives, clean negatives and rejected candidates.

This review workflow was tested using the curation log and final folder/category state. The validation asked three questions: how many images were reviewed, how many were accepted or rejected, and what proportion of the accepted material represented positives, hard negatives and clean negatives. This matters because a high image count alone would not prove dataset quality. A dataset with many easy positives but few hard negatives would be less useful for vape detection than a smaller but better-balanced dataset. The Results section should therefore report the curation entries, unique files reviewed, final positive count, hard-negative count, rejected count and accepted category ratios.

**Design requirements addressed:** DCE-DR2, DCE-DR3.

### Synthetic Data Creation And Review

Synthetic data was included because outdoor backgrounds are easier to obtain than large numbers of isolated, diverse, deployment-relevant vape objects. Commercial annotation tools often assume that users already have enough source data, but this is not true for novel micro-WEEE hazards. The DCE therefore included a synthetic copy-paste pipeline that could composite isolated vape cutouts onto varied backgrounds.

The synthetic module was designed as a controlled generation system, not simply as an image multiplier. Generated images can easily become unrealistic if the object is too large, too small, too distorted, badly blended or visually detached from the background. To prevent this, the DCE exposed bounded controls for generation. These included foreground source, background source, background category, object scale, number of objects per image, rotation, blur, noise, shadow, perspective warp, partial occlusion, colour jitter, hue shift and cutout cleanup.

The scale controls were especially important for UAV-oriented imagery because object size in the frame directly affects detection difficulty. The interface therefore provided scale presets and custom scale bounds so the user could tune the apparent vape size rather than generate arbitrary composites. Preview tools were also included so that the user could inspect how transformations affected the foreground object before committing to a generation run.

Generated synthetic images remained separate from the real curated dataset. The user could inspect outputs, open enlarged previews, reject poor composites, promote acceptable examples or promote visible batches. Promotion copied only selected synthetic images and labels into the synthetic YOLO pool, while real COCO annotations remained unchanged. This preserved the methodological distinction between real evidence and synthetic augmentation.

The synthetic workflow was validated differently from real-data collection. The first test was whether generation was parameter controlled: the system needed to expose bounded values for scale, blur, noise, shadow, perspective, occlusion, colour and background choice, rather than allowing arbitrary transformations. The second test was visual auditability: the user needed to be able to preview transformation effects, inspect generated images and reject unrealistic composites. The third test was separation: generated examples should not silently modify the real COCO master file. The intended result evidence is therefore not only a generated image count, but a settings summary, preview screenshots, generated/promoted/rejected counts, promotion rate and confirmation that synthetic examples remained in a separate promoted pool until deliberately exported for training.

This distinction is important for interpreting the final results. Synthetic generation can be described as a validated DCE capability if the controls, preview and promotion workflow exist; however, any claim that synthetic data improved detector performance must be made in the later UAVape model workstream through an ablation study, not inside the DCE method alone.

**Design requirements addressed:** DCE-DR1, DCE-DR3, DCE-DR5, DCE-DR9.

### Human-Audited SAM2 Annotation

Manual polygon annotation was identified as one of the largest mechanical bottlenecks in micro-WEEE dataset construction. Disposable vapes are small, slender and often diagonal in the frame, so loose bounding boxes can include large amounts of background texture around the object. This matters because the model may then learn parts of the background as if they belong to the vape. However, manually tracing high-quality masks across hundreds of images is slow and inconsistent.

To reduce this burden, the DCE integrated Meta's Segment Anything Model 2 (SAM2) as an annotation assistant. SAM2 is a foundation segmentation model that can generate an object mask from a user prompt, such as a click on the target object. In the DCE, SAM2 was not used as an autonomous labelling system. Instead, it was embedded into a human-audited workflow: the user clicked on a vape, SAM2 generated a draft mask, the user reviewed the result, and the mask only entered the dataset after manual acceptance.

The DCE implemented this as a dedicated SAM2 Mode for batch annotation. The intended interaction was deliberately lightweight: click the object to request a mask, press Enter to accept a suitable mask, re-click if the proposal was poor, and move through the unannotated queue. Keyboard shortcuts were included because small repeated actions accumulate into significant time cost during large annotation sessions. The design therefore treated annotation as a repeated workflow problem rather than a single image-labelling task.

Accepted masks were stored in the COCO master annotation structure and used to derive tight bounding boxes for YOLO detection export. Poor proposals could be cleared, corrected or deleted. This maintained the human-in-the-loop principle: SAM2 accelerated geometric tracing, but did not decide the ground truth.

To evaluate the annotation workflow, three metrics were defined. First-click accuracy measured the proportion of final accepted annotations that succeeded from the first SAM2 click without requiring a corrective re-click:

```text
FCA = (1 - N_rc / N) x 100
```

where `N` is the number of finalised annotations and `N_rc` is the number of those annotations that required at least one corrective re-click.

Because first-click accuracy treats a single correction and multiple corrections equally, interaction efficiency was also defined:

```text
E = (N / (N + R)) x 100
```

where `R` is the cumulative number of corrective interactions. This metric captures the total mechanical burden of correction rather than only whether a correction occurred.

Finally, mean annotation time was defined as:

```text
t_avg = T_total / N
```

and time reduction relative to manual annotation was defined as:

```text
TR = (1 - t_SAM / t_manual) x 100
```

These metrics were included to evaluate not just the raw segmentation capability of SAM2, but the practical efficiency of the full human-in-the-loop annotation workflow.

The validation evidence for this subsection came from the annotation interaction logs. These logs allowed the DCE to count how many SAM2 proposals were created, accepted, cleared, deleted or later edited. They also allowed the workflow to distinguish between a mask that worked on the first click and a mask that required corrective prompts. This is important because the research claim is not merely that SAM2 can segment images; the claim is that SAM2 can be embedded into a practical annotation workflow that reduces manual tracing while preserving human control. The Results section should therefore report proposal counts, acceptance counts, clear/delete/edit events, first-click accuracy, interaction efficiency and mean acceptance time. If a manual annotation baseline is included, the time-reduction metric should be reported against that baseline; if not, it should be presented as a defined validation metric rather than an overclaimed result.

**Design requirements addressed:** DCE-DR5, DCE-DR8, DCE-DR10.

### Metadata Labelling And VLM Assistance

Spatial annotation identifies where the vape is, but it does not explain the visual conditions surrounding the image. This is a major limitation for UAV-oriented litter detection because aggregate model metrics do not explain why a detector fails. A model may perform well overall but fail specifically on grass, under shadow, under heavy occlusion, in clutter, or when the object is very small. For this reason, the DCE included a metadata layer for failure-mode analysis.

Metadata labelling creates a second manual burden. After annotating the object itself, the user must also describe the image conditions. This becomes time-consuming when each image needs fields such as surface, lighting, clutter, occlusion, object condition, viewpoint and blur. To reduce this burden, the DCE used a vision-language model (VLM) as a metadata assistant.

A VLM is a model that can process both image and text inputs and produce text-based descriptions or classifications. In this project, the VLM was accessed through an OpenAI API key using a GPT-4o-mini style workflow. This required token usage, meaning that each API call had a cost and therefore needed to be used selectively. The DCE used the VLM for descriptive metadata, not for pixel-level annotation. This distinction is important: VLMs are useful for interpreting image characteristics such as "grass background", "shadow lighting" or "partial occlusion", but they are not the appropriate tool for drawing precise object masks around small vapes.

The DCE therefore used the VLM to suggest metadata fields while keeping those suggestions editable. The metadata schema included surface, lighting, background clutter, condition, viewpoint, occlusion and motion blur. The user could review or correct the suggested values before they were treated as final metadata.

The implementation also included a token-saving human-in-the-loop strategy. The VLM was not run on every raw image at the initial audit stage, because many raw scraped or uploaded images might later be rejected. Running the VLM before curation would waste tokens on images that would never enter the dataset. Instead, VLM metadata generation was triggered after image curation and during the annotation workflow, so metadata could be filled under the hood while the user continued working. This preserved efficiency while reducing unnecessary API use.

Scale band was always treated separately from the VLM suggestion process. Rather than asking the VLM to judge whether the vape was small, medium or large, scale band was derived from annotation geometry. Once an annotation was accepted, the object bounding box could be compared with the full image area to calculate relative object scale. This made scale-band metadata more consistent and directly connected it to the small-object detection problem.

The purpose of this metadata layer was to make the dataset observable. It allowed later model evaluation to move beyond a single aggregate score and instead ask where the model failed: for example, whether recall dropped under heavy occlusion, on wet pavement, in shadow, or at small object scale.

Suggested figure to include after this subsection: `Metadata_Flow.png`.

The metadata workflow was tested in two layers. The first layer was coverage: after curation and annotation, the system needed to show whether the target metadata fields were actually populated. This is reported as per-field coverage for surface, lighting, clutter, condition, viewpoint, occlusion, motion blur and scale band. Coverage is important because metadata is only useful for failure-mode analysis if enough images contain the fields needed for stratification.

The second layer was VLM assistance. Because the VLM was introduced specifically to reduce manual metadata effort, the evaluation needed to count how often suggestions were attempted, how often they succeeded, how often they failed and, where a review log exists, how often the human user corrected the suggestion. This separates two different claims: metadata support means the dataset can store failure-mode fields, while VLM assistance means the system can help populate them. The Results section should therefore report suggestion count, successful suggestions, failed suggestions, field coverage and any available human correction or agreement metrics. The scale-band result should be reported separately because it was derived from annotation geometry rather than from the VLM.

**Design requirements addressed:** DCE-DR5, DCE-DR6, DCE-DR7.

### COCO Source Of Truth, Audit And YOLO Export

After annotation and metadata labelling, the DCE needed a format that could preserve the dataset in an auditable and reusable way. The COCO format was selected as the master annotation structure. COCO is a widely used computer-vision annotation format that can store image records, category IDs, annotation IDs, bounding boxes and segmentation polygons in a single JSON file. This made it more suitable as a source of truth than storing only YOLO text labels.

This choice was important because the project used YOLO-style object detection for model evaluation, but the annotation process could produce richer mask information. YOLO detection labels are lightweight training files, usually storing only the class ID and normalised bounding-box coordinates. They are useful for training, but they are less expressive and less auditable than a COCO master file. By storing accepted annotations in COCO first, the DCE preserved segmentation masks and traceable annotation IDs while still allowing YOLO labels to be generated when needed.

The DCE therefore treated YOLO labels as export artifacts rather than manually edited ground truth. During export, accepted COCO annotations were converted into YOLO-compatible label files, matched with the corresponding images, and written alongside a dataset configuration file. This supported downstream object-detection training while keeping the source annotation state reproducible.

Quality checks were embedded around this process. Duplicate handling, metadata/folder diagnostics, COCO audits, skipped-file reports, backups and export manifests were used to preserve traceability. This meant that the dataset construction process could be inspected after the fact, including which images were curated, rejected, annotated, deleted, exported or left as drafts.

This stage was validated by checking both structural correctness and downstream readiness. Structural correctness was tested through COCO state and audit evidence: image count, annotation count, category consistency, annotation ID validity, missing-file checks and any duplicate or reconciliation reports. Export readiness was tested by inspecting the YOLO export: number of exported images, number of label files, number of boxes, skipped files, dataset configuration and export manifest. These checks are deliberately more formal than simply opening a few labels by hand, because the DCE is making a reproducibility claim. If the COCO master is the source of truth, then the export process must be repeatable and inspectable.

Traceability was evaluated through the presence of logs and artifacts rather than through a single numeric score. Curation logs, SAM2 review logs, metadata suggestion logs, deleted-image logs, COCO backups, export summaries and manifests collectively show whether the dataset history can be reconstructed. This is especially important for AI-assisted workflows: if SAM2 or a VLM produced a draft, the system must still show whether a human accepted, edited, rejected or ignored it.

**Design requirements addressed:** DCE-DR4, DCE-DR5, DCE-DR10.

### Requirement-Led Validation Bridge

The DCE methodology was evaluated against the design requirements defined in the Design Requirements section. Controlled intake and curation addressed DCE-DR1 to DCE-DR3. Structural consistency and traceability addressed DCE-DR4 and DCE-DR5. Failure-mode metadata and VLM assistance addressed DCE-DR6 and DCE-DR7. Human-audited annotation, synthetic review and YOLO export addressed DCE-DR8 to DCE-DR10.

The Results chapter should therefore report DCE findings against those same requirements using dataset counts, curation logs, metadata coverage, annotation logs, synthetic workflow evidence, audit artifacts and YOLO export summaries.

**Design requirements addressed:** DCE-DR1, DCE-DR2, DCE-DR3, DCE-DR4, DCE-DR5, DCE-DR6, DCE-DR7, DCE-DR8, DCE-DR9, DCE-DR10.
