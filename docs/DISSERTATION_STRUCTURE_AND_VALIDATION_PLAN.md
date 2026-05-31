# UAVape Dissertation Structure And Validation Plan

This document turns the UAVape technical work into a coherent dissertation argument. It is a planning document only. Do not treat it as approval to modify the app, train models, change data, or merge public datasets.

Core framing:

> UAVape is a dataset construction and perception pipeline that makes fragmented litter imagery more accessible, auditable and detection-ready, using disposable vape litter as a hazardous micro-e-waste case study and preparing a future path toward cleanup-ready spatial intelligence.

The dissertation spine should be three connected workstreams:

1. Dataset construction engine
2. Detection evaluation
3. Cleanup mapping / workflow concept

## 1. Recommended Research Question Options

### Ranked Options

| Rank | Research question | Why |
|---:|---|---|
| 1 | How can a dataset construction pipeline improve the accessibility, consistency, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study? | Best fit for the current project. It keeps the umbrella question at system level, avoids over-emphasising specific methods such as SAM or failure-mode metadata, and makes vape litter the applied case study. |
| 2 | How can a dataset construction pipeline transform fragmented litter imagery into accessible, auditable, detection-ready data for cleanup-oriented computer vision workflows? | Strong if the dissertation wants to foreground the general pipeline contribution and treat vape litter as the main demonstrator. |
| 3 | How can an end-to-end dataset engine turn messy litter imagery into structured, model-ready data for hazardous micro-litter detection and future cleanup tasking? | More design-engineering in tone and clear about future tasking, but less precise about disposable vapes. |
| 4 | To what extent can a structured dataset construction workflow improve the usability, annotation consistency, and model-readiness of fragmented litter imagery for hazardous micro-litter detection? | More academic and evaluative, but slightly less connected to cleanup decision support. |

Recommended final choice:

> How can a dataset construction pipeline improve the accessibility, consistency, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

Why this is strongest:

- It frames the project around the main design-engineering contribution: making messy litter imagery usable, auditable and model-ready.
- It does not make SAM, failure-mode metadata, or UAV-style imagery carry the whole research question. Those are methods and sub-questions rather than the umbrella question.
- It avoids overclaiming field UAV deployment or completed cleanup mapping.
- It still leaves room for the three workstreams: dataset construction, detection evaluation, and future cleanup workflow design.
- It makes disposable vape litter the case study, which keeps the project specific without making the question too narrow.

Possible subtitle / explanatory sentence:

> UAVape explores this question through a React/FastAPI dataset engine for disposable vape litter, combining staged collection, curation, failure-mode metadata, SAM-assisted annotation, COCO/YOLO export, and a future path toward cleanup-ready spatial intelligence.

## 2. Final Dissertation Structure

### Abstract

Purpose:

Summarise the problem, the implemented dataset engine, the validation carried out, and the future perception-to-tasking layer.

Key argument:

Disposable vape litter is hazardous micro-e-waste, and robust detection requires more than a model. It requires a reproducible dataset construction pipeline and a path from detections to cleanup decisions.

Subsections:

- No subsections; keep concise.

Figures/tables needed:

- None, unless graphical abstract is allowed.

Evidence/data needed:

- final dataset counts
- current implementation summary
- smoke-test wording
- public dataset comparison result

Placeholders:

- final annotated image count
- final metadata coverage
- final validation results

### 1. Introduction

Purpose:

Hook the reader, define the problem, set the scope boundary, state the research question and contributions.

Key argument:

Vapes are not ordinary litter; they are hazardous micro-e-waste. Existing litter datasets and cleanup workflows do not adequately address this object class, so UAVape focuses on the upstream dataset/perception infrastructure needed before cleanup can be automated.

Suggested subsections:

1. Disposable vape litter as hazardous micro-e-waste
2. Why small vape litter is difficult to detect and recover
3. UAV/computer vision opportunity
4. Dataset fragmentation and the project gap
5. Research question and objectives
6. Contributions
7. Report structure

Figures/tables needed:

- project boundary diagram: dataset/perception/tasking in scope, physical pickup out of scope
- one-line full pipeline diagram
- contribution list table

Evidence/data needed:

- vape waste context sources
- public dataset fragmentation summary
- current coded system summary

Placeholders:

- final research question wording
- final contribution numbers

### 2. Context And Literature Review

Purpose:

Prove why the project matters and show how UAVape responds to existing gaps.

Key argument:

Existing litter detection work shows feasibility, but it is fragmented by viewpoint, taxonomy, annotation format, deployment assumptions and metadata depth. Vape-specific hazardous micro-e-waste is underrepresented.

Argument-led subsection flow:

1. Why disposable vape litter matters
   - litter, micro-litter and vape waste
   - disposable vapes as hazardous micro-e-waste
   - small size, visual variation, batteries, plastics, metals and residual e-liquid

2. What a complete cleanup pipeline would require
   - scouting / image capture
   - perception / detection
   - localisation / geotagging
   - tasking / prioritisation
   - retrieval / disposal

3. Why this project focuses on upstream data, perception and tasking readiness
   - physical retrieval is a separate robotics challenge
   - reliable detection depends on structured data and annotation first
   - cleanup usefulness requires evidence, confidence and eventual map/task outputs

4. Why data is the bottleneck
   - existing public litter datasets are fragmented
   - non-UAV datasets differ in viewpoint and taxonomy
   - UAV datasets are useful but generic, not vape-specific
   - public datasets are not automatically mergeable

5. Why annotation and format consistency matter
   - classification, bbox, OBB, polygon and mask formats
   - COCO as an auditable source of truth
   - YOLO as deployable model format
   - foundation-model assistance needs human audit

6. Why detection evaluation must go beyond aggregate mAP
   - small objects, clutter, occlusion, surface, lighting and blur
   - hard negatives and false positives
   - failure-mode metadata as evaluation infrastructure

7. Why detections eventually need to become cleanup intelligence
   - map points
   - heatmaps
   - evidence crops and confidence
   - cleanup task statuses
   - stakeholder workflow

8. Synthesised research gap

Literature review argument chain:

```text
vape waste problem
-> full cleanup pipeline
-> scope narrows to upstream data/perception/tasking readiness
-> dataset fragmentation is the bottleneck
-> annotation and format inconsistency reduce usability
-> UAVVaste/SODA/TACO show partial solutions but not vape-specific micro-e-waste coverage
-> accessible, auditable and detection-ready dataset construction is needed
-> detection outputs should eventually become cleanup-ready spatial intelligence
```

Figures/tables needed:

- full robotic litter cleanup pipeline:
  `scouting -> perception -> localisation/geotagging -> tasking -> retrieval -> disposal`
- public dataset comparison matrix
- annotation format comparison figure/table
- UAVape gap summary diagram

Evidence/data needed:

- `s11042-026-21440-1.pdf`
- `remotesensing-13-00965-v2.pdf`
- `external_datasets/notes/dataset_notes.md`
- `experiments/dataset_inspection/dataset_unification_notes.md`

Placeholders:

- references for vape-specific environmental risk
- any additional policy/waste management sources

End-of-chapter gap wording:

> Existing UAV litter detection work demonstrates the feasibility of aerial detection, but remains fragmented by dataset taxonomy, viewpoint, annotation format and operational integration. Hazardous micro-e-waste such as disposable vapes remains underrepresented, and few systems connect dataset construction, model evaluation and cleanup-ready outputs.

### 3. Design Requirements And System Architecture

Purpose:

Translate the literature gap into design requirements and show the complete UAVape system.

Key argument:

UAVape is deliberately scoped as upstream perception infrastructure: it builds the data, annotation, evaluation and future tasking pipeline needed before automated cleanup can be practical.

Suggested subsections:

1. Scope boundary: not physical pickup
2. Three-workstream project structure
3. System requirements
4. Quantified success benchmarks / validation targets
5. Data architecture
6. React/FastAPI and Python service architecture
7. Metadata/COCO/YOLO architecture
8. Risk, ethics and project management overview
9. Validation plan overview

Figures/tables needed:

- three-workstream diagram:
  A. Dataset construction engine
  B. Detection evaluation
  C. Cleanup mapping / workflow concept
- React/FastAPI architecture diagram
- data architecture diagram: metadata JSONL, images, COCO master, YOLO pool
- design requirements table
- quantified success criteria / validation benchmark table
- risks and mitigations table

Evidence/data needed:

- `PROJECT_STATUS.md`
- `docs/UI_PRODUCT_SPEC.md`
- implementation screenshots
- system file/folder structure
- target thresholds and final measured validation values

Placeholders:

- final architecture screenshots/diagrams
- final risk table
- final benchmark thresholds where supervisor feedback or final dataset scale affects the target

### Suggested Quantified Success Benchmarks

This section should sit inside the Design Requirements and System Architecture chapter because it turns the broad project aim into measurable success criteria. The later Methodology explains how each benchmark is tested, and the Results chapter reports the measured outcome.

Do not invent final values. Use current system values where they are real, and mark future targets clearly where more data or stakeholder testing is still needed.

| Area | Success benchmark to define | Example target / reporting format | Validation evidence |
|---|---|---|---|
| Dataset engine workflow | Can images move through collection, staging, ingest, review, curation, annotation and export without manual file surgery? | Demonstrate one complete documented pipeline pass; report current counts at each stage. | React/FastAPI workflow screenshots, dataset state endpoint, project logs. |
| Data integrity | Are metadata, folders and COCO annotations consistent enough to trust? | COCO audit returns 0 errors / 0 warnings; metadata/folder reconciliation has 0 unresolved critical mismatches or clearly documented warnings. | `audit_annotations.py`, reconciliation report, dataset-state dashboard. |
| Annotation correctness | Are accepted vape annotations stored correctly? | Multiple vapes in one image are represented as multiple COCO annotations with the same `image_id`; `category_id = 1`; backups occur before COCO writes. | COCO records, annotation UI tests, backup files. |
| YOLO export readiness | Can accepted COCO annotations become model-readable YOLO data? | YOLO pool export succeeds; report exported image count, label file count and box count. | `export_coco_to_yolo_pool.py`, output manifest, smoke split. |
| Metadata coverage | Does the dataset support failure-mode evaluation? | Report coverage % and unknown count for surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur; optionally set a target such as `>= X%` for final annotated positives. | Metadata coverage dashboard and exported summary. |
| Duplicate control | Are duplicates found and handled safely? | Duplicate audit is report-only; duplicate review supports visual check and force-ingest with provenance fields. | duplicate audit output, collect tab run summaries, metadata override fields. |
| Public dataset comparison | Is UAVape contextualised against existing litter datasets? | Nine datasets registered and compared; UAVVaste inspected locally; public data not merged blindly. | dataset registry, inspection notes, unification notes. |
| ML pipeline smoke test | Does the training pipeline run end-to-end? | COCO -> YOLO pool -> split -> YOLO smoke train -> prediction completes; report that accuracy is not meaningful at tiny scale. | smoke-test scripts and logged result. |
| Detector performance later | Can a larger UAVape dataset support meaningful detection evaluation? | Future baseline reports precision, recall, F1, mAP@50, mAP@50:95, FP/FN, FPS and model size. | YOLO validation results once dataset scale is sufficient. |
| Cleanup workflow concept | Can detections be understood as cleanup-ready intelligence? | Future mockup/stakeholder feedback reports usefulness, clarity, trust and missing information scores. | map/heatmap/tasking mockups and stakeholder questionnaire results. |
| Project management | Is the project process auditable and adaptive? | Git checkpoints, staged implementation log, backup policy, pivot explanation and risk management are documented. | commits, `PROJECT_STATUS.md`, changelog, dissertation reflection. |

### 4. Methodology

Purpose:

Explain exactly what was built and how it will be validated.

Key argument:

The methodology is a pipeline methodology, not a single model training script. Each stage turns messy input into more structured, auditable data.

#### 4.1 Dataset Engine Methodology

Subsections:

- scraping/search
- staging/batch ingest
- validation and deduplication
- review/curation
- positive, negative and hard-negative categories
- failure-mode metadata schema
- SAM 2 annotation workflow
- COCO master format
- YOLO annotation pool export
- audit and reconciliation

Figures/tables:

- Collect -> Review -> Metadata -> SAM annotation -> COCO -> YOLO diagram
- metadata schema table
- duplicate detection rule table
- SAM 2 annotation workflow: click -> mask -> review -> accept -> COCO

Evidence/data:

- app screenshots
- metadata fields
- COCO example
- YOLO label example

#### 4.2 Detector Methodology

Subsections:

- YOLO pool
- smoke test
- planned split strategy
- YOLO11n/YOLO11s baseline ladder
- metrics
- hard-negative ablation
- UAVVaste/SODA transfer or benchmark plan
- failure-mode evaluation

Figures/tables:

- YOLO experiment pipeline:
  `export -> split -> train -> validate -> evaluate failure modes`
- metric definitions table
- experiment ladder table

Evidence/data:

- `experiments/ml/model_evaluation_research_notes.md`
- smoke-test output
- future baseline configs

#### 4.3 Cleanup Workflow Methodology

Subsections:

- detection outputs as map points
- heatmap concept
- evidence crop and confidence display
- cleanup status workflow
- stakeholder workflow/wireframe
- planned user feedback

Figures/tables:

- future cleanup map/heatmap workflow
- task status lifecycle:
  `uncollected -> assigned -> collected -> verified`
- stakeholder feedback plan table

Evidence/data:

- mockups/wireframes if created
- stakeholder questions

Placeholders:

- stakeholder feedback results
- heatmap/tasking mockup screenshots

### 5. Results

Purpose:

Show evidence from the system without overclaiming.

Key argument:

The current system validates that UAVape can construct, audit and export a vape-specific detection dataset. The YOLO smoke test validates pipeline function, not model accuracy.

Suggested subsections:

#### 5.1 Dataset Engine Results

- current dataset counts
- dataset composition
- metadata coverage
- duplicate audit
- metadata/folder reconciliation
- public dataset inspection
- SAM annotation examples

#### 5.2 YOLO Pipeline Results

- YOLO pool export
- smoke split
- 3-epoch YOLO11n smoke test
- prediction result
- explicit statement that accuracy is not meaningful yet

#### 5.3 Workflow / Mapping Concept Results

- map/heatmap mockups if created
- stakeholder feedback if collected
- task-list concept

Figures/tables:

- dataset composition chart
- metadata coverage chart
- example accepted annotations
- YOLO smoke-test split table
- annotated image examples
- cleanup workflow mockup

Evidence/data:

- final dataset state at write-up time
- audit command outputs
- screenshots
- smoke-test counts

Placeholders:

- final annotation count
- final metadata coverage chart
- stakeholder/user feedback results

### 6. Discussion

Purpose:

Interpret what the results mean and connect back to literature and design objectives.

Key argument:

UAVape's value is not only object-detection accuracy. Its contribution is making dataset construction, annotation, metadata, model export and future cleanup tasking auditable and repeatable for a difficult hazardous micro-litter class.

Suggested subsections:

1. Why dataset construction matters
2. Value and limits of SAM-assisted annotation
3. Public dataset comparison: UAVVaste, SODA, TACO and UAVape
4. Metadata as failure-mode evaluation infrastructure
5. Limits of web/staged data and current dataset size
6. Why the smoke test is not performance evidence
7. Operational implications for cleanup mapping
8. Broader social, environmental, technological and economic implications

Figures/tables:

- strengths/limitations table
- comparison to UAVVaste/SODA/TACO
- failure-mode evaluation concept table

Evidence/data:

- literature review findings
- implementation evidence
- validation outputs

### 7. Project Management And Reflection

Purpose:

Show learning, iteration, scope control and professional project management.

Key argument:

The project became stronger by narrowing from physical robotic cleanup to the upstream dataset/perception/tasking layer, where a Master's design-engineering contribution could be implemented and validated.

Suggested subsections:

1. Initial scope and uncertainty
2. Pivot away from full robot pickup
3. Streamlit to React/FastAPI pivot
4. SAM 3 blocked, SAM 2 practical fallback
5. Git checkpoints, backups and audit trails
6. Public datasets: inspect before merging
7. Personal technical learning
8. What would be improved next

Figures/tables:

- implementation timeline
- pivot/decision log
- risk and mitigation table

Evidence/data:

- `CHANGELOG.md`
- `PROJECT_STATUS.md`
- Git commit history
- audit trails/backups

### 8. Conclusion And Future Work

Purpose:

Close the argument and point to the next realistic steps.

Key argument:

UAVape demonstrates a working dataset construction engine and the basis for a detection-to-tasking pipeline, while real model performance and field deployment remain future work.

Suggested subsections:

1. Summary of what was built
2. Summary of validation
3. Contributions revisited
4. Future dataset scale-up
5. Real YOLO baseline/evaluation
6. UAVVaste/SODA comparisons
7. UAV/field data collection
8. Video/temporal consolidation
9. Geotagged cleanup maps and stakeholder testing
10. Future robotic retrieval integration

Figures/tables:

- final contribution summary table
- future roadmap

## 3. Three-Workstream Framing

### Workstream A: Dataset Construction Engine

Pipeline:

```text
Collect -> Review -> Metadata -> SAM annotation -> COCO -> YOLO export
```

Purpose:

Respond to dataset fragmentation and annotation inconsistency in the litter-detection literature.

Evidence:

- React/FastAPI app
- Python pipeline scripts
- metadata schema
- COCO master
- YOLO export pool
- audit/reconciliation tools

### Workstream B: Detection Evaluation

Pipeline:

```text
YOLO-ready pool -> split -> train -> evaluate -> failure-mode analysis
```

Purpose:

Test whether the dataset can support vape detection and compare with UAV litter detection metrics.

Evidence:

- YOLO smoke-test scaffold
- YOLO11n 3-epoch smoke test
- proposed YOLO11n/s baseline ladder
- metrics plan
- hard-negative and transfer-learning experiment design

### Workstream C: Cleanup Mapping / Workflow Concept

Pipeline:

```text
detections -> map points -> heatmap -> cleanup task list -> stakeholder workflow
```

Purpose:

Connect ML outputs back to real cleanup operations and design-engineering value.

Evidence:

- future detection-to-tasking layer docs
- UAVVaste georeferencing context
- potential stakeholder feedback plan
- map/heatmap/tasking wireframes to be created later

### How To Organise Methodology, Results And Discussion

Use the three workstreams as the organising structure for Methodology and Results, because each workstream has different evidence and different validation methods:

1. Dataset construction engine
2. Detection evaluation
3. Cleanup mapping / workflow concept

That means the Methodology chapter can explain how each workstream was designed and tested, and the Results chapter can report what each workstream produced.

The Discussion chapter should not simply repeat those three sections. It should recombine them into the dissertation argument:

- why dataset construction is the central bottleneck for vape-litter detection
- how the implemented engine improves data accessibility, consistency and auditability
- what SAM-assisted annotation contributes, and what it does not solve
- what the YOLO smoke test proves, and what it does not prove
- why public datasets are useful for comparison but risky to merge blindly
- how detection outputs can become future cleanup-ready spatial intelligence

This gives the report a clear system journey without making it feel like three disconnected mini-projects.

## 4. Literature Review Narrative

Use this chain as the backbone:

1. Disposable vape litter is a growing environmental and waste-management problem.
2. Vapes are hazardous micro-e-waste because they contain plastics, metals, residual e-liquid and lithium-ion batteries.
3. Robotic/UAV cleanup can be understood as a pipeline: scouting, perception, localisation, tasking, retrieval and disposal.
4. This project focuses on data, perception and tasking because physical retrieval is a separate robotics challenge.
5. Existing litter datasets are fragmented:
   - TrashNet is classification-only and controlled.
   - TACO is rich and COCO-like but ground-level and broad taxonomy.
   - MJU-Waste adds RGB-D segmentation but is non-UAV and controlled.
   - PlastOPol is outdoor but generic litter.
   - ZeroWaste is industrial conveyor-belt waste.
   - UAV-BD/BDW is UAV bottle detection with OBBs.
   - UAVVaste is closest generic UAV litter baseline but uses one `rubbish` class.
   - HAIDA is UAV/marine trash but needs inspection.
   - SODA is highly relevant UAV small-object litter but not vape-specific.
6. Annotation formats differ: classification labels, bbox, OBB, polygon, mask and RGB-D/depth.
7. Dataset metadata is shallow in most public datasets; few support failure-mode evaluation.
8. UAVVaste shows that UAV litter detection can connect to georeferencing and embedded inference.
9. UAVape responds by building a vape-specific dataset construction engine that makes litter imagery more accessible, auditable and detection-ready, with SAM-assisted annotation, COCO/YOLO compatibility, failure-mode metadata and a path toward future cleanup-ready outputs as implementation choices.

## 5. Novelty / Contribution List

Use this as the numbered contribution list, with final numbers filled later:

1. A vape-specific hazardous micro-e-waste dataset pipeline, targeting a class underrepresented in existing UAV litter datasets.
2. A COCO-native, SAM-assisted annotation workflow, converting user clicks into human-audited mask and bounding-box annotations.
3. A failure-mode metadata schema, capturing surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur.
4. A React/FastAPI dataset engine, supporting collection, curation, metadata editing, duplicate review, annotation, audit and YOLO export.
5. A public dataset inspection framework, comparing UAVape against TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste, UAV-BD, UAVVaste, HAIDA and SODA.
6. A YOLO-ready export and smoke-test ML scaffold, proving the pipeline can produce model-readable data.
7. A cleanup-mapping design concept, translating detections into heatmaps, evidence points and potential cleanup tasks.

Important:

Do not claim to have invented SAM, YOLO or public litter benchmarking. The novelty is the integration and project-specific application to disposable vape litter as hazardous micro-e-waste.

## 6. Validation Plan

The validation plan should explicitly refer back to the quantified benchmarks in the Design Requirements and System Architecture chapter. In the final report, each row should include either a measured result or a clear explanation that the item remains future work.

| Workstream | What to validate | Benchmark / success criterion | Metrics / evidence | Current status |
|---|---|---|---|---|
| Dataset engine | Can the system make fragmented image data accessible, structured and auditable? | Complete pipeline pass from collection/staging to review, curation, annotation, audit and YOLO pool export. | stage counts, UI screenshots, dataset-state endpoint, implementation changelog | React/FastAPI engine implemented; final counts needed at write-up time |
| Data integrity | Can the system produce trustworthy metadata and annotations? | COCO audit returns 0 errors / 0 warnings; metadata/folder mismatches are reconciled or documented. | annotation audit, reconciliation report, duplicate audit, folder/metadata counts | audit and reconciliation tooling implemented |
| SAM annotation | Does SAM 2 support human-audited annotation without replacing human judgement? | Accept/delete/replace works; multiple annotations per image persist; COCO writes are backed up. | accepted/rejected proposal examples, annotation count checks, COCO validity, optional annotation-time data | SAM 2 workflow implemented; quantitative annotation-time data optional |
| Metadata | Does the dataset support failure-mode evaluation? | Coverage and unknown counts are reported for all key metadata fields; final target coverage can be set once dataset scale is known. | metadata coverage %, distribution by surface/lighting/occlusion/clutter/condition/scale/viewpoint/blur | metadata editing and dashboard implemented |
| YOLO pipeline | Can accepted annotations become model-readable training data? | YOLO pool export succeeds; smoke split/train/predict completes; smoke accuracy is not treated as performance evidence. | exported images, label files, box count, smoke-test logs | smoke test completed; real performance deferred until more data |
| YOLO model later | Can a larger UAVape dataset support meaningful detector evaluation? | Report precision, recall, F1, mAP@50, mAP@50:95, FP/FN, inference time/FPS and model size. | YOLO validation output and confusion/error analysis | future full experiment |
| Public datasets | How does UAVape compare with existing litter datasets? | Nine datasets registered and compared; UAVVaste inspected; no blind merging. | format comparison, class taxonomy, annotation type, UAV/non-UAV, metadata gaps, usefulness bucket | scaffold and UAVVaste inspection complete |
| Cleanup workflow | Can detections be translated into understandable cleanup decision support? | Map/heatmap/tasking concept is represented and optionally tested with stakeholder feedback. | stakeholder feedback, task clarity, perceived usefulness, route/heatmap comprehension, missing information | concept documented; feedback and mockups still future work |

### Stakeholder Feedback Metrics

Potential quantitative measures:

- X/Y users found the heatmap useful.
- X/Y users understood the task list without explanation.
- mean usefulness score out of 5
- mean clarity score out of 5
- mean trust score out of 5
- perceived time saving or prioritisation value

Potential qualitative themes:

- need for precise location
- need for evidence image
- need for cleanup status
- need for prioritisation by hazard
- concern about false positives
- concern about data collection/privacy

## 7. Figure And Table Plan

### Figures

| Figure | Purpose | Chapter |
|---|---|---|
| Full robotic litter cleanup pipeline | Show the broader system: scouting -> perception -> localisation -> tasking -> retrieval -> disposal | Literature Review |
| UAVape project boundary | Show what is in scope and out of scope | Introduction / Architecture |
| UAVape dataset engine pipeline | Show Collect -> Review -> Metadata -> SAM annotation -> COCO -> YOLO | Architecture / Methodology |
| React/FastAPI architecture | Explain frontend, backend, Python services, SAM worker, COCO, metadata | Architecture |
| COCO to YOLO data flow | Show COCO master -> YOLO pool -> split later -> training | Methodology |
| SAM 2 annotation workflow | Show click -> proposal -> review -> accept -> COCO | Methodology |
| Public dataset comparison matrix | Summarise nine datasets by viewpoint, classes, format, annotation type | Literature Review |
| Dataset composition chart | Show positive / hard-negative / negative ratio | Results |
| Metadata coverage chart | Show coverage by surface, lighting, occlusion, etc. | Results |
| Example dataset images | Show vapes on grass, pavement, clutter, occlusion, hard negatives | Methodology / Results |
| YOLO experiment pipeline | Show export -> split -> train -> validate -> evaluate failure modes | Methodology |
| Future cleanup map/heatmap workflow | Show detections -> map points -> heatmap -> tasks -> collected/verified | Discussion / Future Work |
| Wireframe screenshots | Show dataset engine UI and cleanup dashboard concept | Results / Discussion |

### Tables

| Table | Purpose | Chapter |
|---|---|---|
| Research objectives and success criteria | Link question, objectives and validation | Introduction / Architecture |
| Design requirements | Translate literature gap into system requirements | Architecture |
| Public dataset comparison | Compare TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste, UAV-BD, UAVVaste, HAIDA, SODA | Literature Review |
| Annotation format comparison | bbox vs OBB vs polygon vs mask vs classification | Literature Review |
| Metadata schema | Define failure-mode fields | Methodology |
| Duplicate detection rules | Explain source URL, MD5, pHash, filename collision, weak-signal logic | Methodology |
| Validation metrics | Dataset, annotation, metadata, model, public dataset, cleanup workflow | Methodology |
| YOLO smoke-test results | Show pool/split/train/predict plumbing | Results |
| Contribution summary | State final design-engineering contribution | Conclusion |

## 8. Stakeholder / User Feedback Plan

Stakeholders to approach:

- street cleaners
- facilities or estate teams
- council waste/street-cleaning teams
- environmental monitoring organisations
- campus/venue operations teams
- Ellipsis Earth-like organisations
- future robotics or autonomy stakeholders if available

Questions:

1. Would a map of detected vape litter help prioritise cleanup?
2. Would a heatmap be useful for planning routes or interventions?
3. Is an evidence image/crop useful for trusting the detection?
4. What confidence information would you need before acting on a detection?
5. Would cleanup status tracking help: uncollected, assigned, collected, verified?
6. What information is missing from the task list?
7. What risks or barriers would stop adoption?
8. How should false positives be handled?
9. How precise does the location need to be?
10. Would this be more useful for one-off audits, repeated monitoring, or daily operations?

Suggested metrics:

- perceived usefulness: 1-5
- clarity of map/task interface: 1-5
- trust in evidence crop/confidence score: 1-5
- perceived impact on task efficiency: 1-5
- likelihood of adoption: 1-5
- ranked missing information

Expected themes:

- precise location matters
- evidence images improve trust
- status tracking prevents duplicate work
- confidence score needs explanation
- false positives must be manageable
- heatmaps may be more useful for management than individual cleaners

## 9. Writing Guidance

Tone:

- clear
- concise
- design-engineering focused
- technically accurate
- reflective without being apologetic
- careful about claims

Use language such as:

- failure-mode-aware
- COCO-native
- SAM-assisted
- human-audited
- hazardous micro-e-waste
- dataset construction pipeline
- perception-to-tasking
- cleanup-ready decision support

Claims to avoid:

- do not claim robust detection until real results exist
- do not claim SAM automates all labelling
- do not claim public datasets are merged
- do not claim field deployment is complete
- do not claim the project is a physical cleaning robot
- do not present smoke-test accuracy as meaningful

Safe claims:

- UAVape implements a dataset construction engine.
- UAVape creates an auditable path from image collection to COCO and YOLO-ready data.
- The smoke test validates the ML pipeline, not model performance.
- Failure-mode metadata enables more detailed future evaluation than aggregate mAP.
- Public datasets are used for comparison and transfer-learning hypotheses, not blind merging.
- The future cleanup-mapping layer connects detector outputs to operational decision support.

## 10. Rubric Coverage Map

Use this table as a checklist while writing. The goal is not just to mention each criterion, but to put concrete UAVape evidence in the correct chapters.

| Learning outcome | A-grade rubric target | Where it appears in the report | UAVape evidence to include | What "excellent" should look like |
|---|---|---|---|---|
| Contextual Investigation | Define the project in its broader context; critically evaluate state-of-the-art work; synthesise external social, environmental, technological and economic influences into original insight. | Introduction; Context and Literature Review; Discussion | vape litter as hazardous micro-e-waste; UAV litter review; public dataset comparison; UAVVaste/SODA/TACO analysis; annotation-format comparison; cleanup mapping context; Ellipsis Earth-style litter mapping precedent | The report should move beyond "litter detection exists" and explain why disposable vapes require a specific dataset/perception pipeline because of object scale, hazard profile, dataset fragmentation and cleanup decision needs. |
| Project Management | Create a realistic structured work plan, adapt after pivots, break work into incremental goals, manage stakeholders, and manage code/data/logbook resources in an auditable way. | Design Requirements and System Architecture; Methodology; Project Management and Reflection | pivot from full robot to upstream infrastructure; staged implementation plan; Stage 0-2F checkpoints; Git commits; COCO backups; metadata logs; reconciliation reports; project status docs; Streamlit-to-React pivot; SAM 3 blocked/SAM 2 fallback | The report should show active management of uncertainty, not just a timeline. It should explain why scope changed, how risks were mitigated, and how the project remained auditable through logs, backups, docs and staged validation. |
| Design Engineering Process | Produce a highly resolved original response; iterate thoroughly; select suitable tools; discuss limitations and alternatives; apply methods skilfully and correctly. | Design Requirements and System Architecture; Methodology; Results; Discussion | React/FastAPI dataset engine; Python pipeline; SAM 2 annotation workflow; COCO source of truth; YOLO export pool; metadata schema; duplicate review/force ingest; public dataset inspection; ML smoke-test scaffold | The report should justify each tool choice and limitation: why React/FastAPI replaced Streamlit, why SAM 2 assists rather than replaces human judgement, why COCO/YOLO are used, and why public datasets are inspected rather than blindly merged. |
| Validation | Conduct rigorous testing at every stage; evaluate final response against objectives and stakeholder needs; assess broader social, environmental, technological and economic impacts. | Methodology; Results; Discussion | annotation audit; duplicate audit; metadata/folder reconciliation; accept/delete/replace annotation tests; multiple annotations per image; YOLO pool export; smoke test; metadata coverage; public dataset comparison; future stakeholder feedback plan | The report should separate pipeline validation from model-performance validation. It should clearly state that the smoke test proves end-to-end plumbing, while robust detection claims require more annotated data and real baseline evaluation. |
| Reflection | Critically reflect on professional development; compare against relevant benchmarks; identify strengths, weaknesses and improvement plans. | Project Management and Reflection; Discussion; Conclusion and Future Work | initial robot ambition; dataset bottleneck discovery; Streamlit prototype limitation; React/FastAPI rebuild; SAM 3 access limitation; disk/dependency issues during smoke test; public dataset benchmarking; future field/UAV/stakeholder work | Reflection should not be a diary. It should compare UAVape against best practices and prior datasets, explain what was learned, and give specific improvement plans for data collection, modelling, validation and stakeholder engagement. |
| Communication | Document the process thoroughly so it is repeatable and justifiable; structure the report clearly; visualise data, ideas, concepts and testing effectively; prepare for oral exam Q&A. | Entire report; figures/tables; oral presentation | pipeline diagrams; architecture diagrams; public dataset matrix; metadata coverage chart; dataset composition chart; SAM workflow figure; COCO-to-YOLO flow; cleanup heatmap/tasking mockup; validation tables | The report should be easy for an examiner to follow: problem -> gap -> requirements -> system -> validation -> reflection. Figures should carry the argument, not merely decorate the report. |

### Rubric-To-Chapter Checklist

| Chapter | Main rubric coverage | Must include |
|---|---|---|
| Introduction | Contextual Investigation; Communication | problem framing, research question, scope boundary, contribution list |
| Literature Review | Contextual Investigation | vape micro-e-waste, UAV litter detection, public datasets, annotation formats, synthesised gap |
| Design Requirements and System Architecture | Design Engineering Process; Project Management; Communication | requirements table, architecture, project boundary, risk/ethics overview, validation overview |
| Methodology | Design Engineering Process; Validation | dataset engine methods, annotation workflow, metadata schema, detector methodology, cleanup workflow concept |
| Results | Validation; Communication | dataset stats, metadata coverage, audits, annotation examples, smoke test, UI/system evidence |
| Discussion | Contextual Investigation; Validation; Reflection | interpretation, comparison to UAVVaste/SODA/TACO, limitations, broader impacts |
| Project Management and Reflection | Project Management; Reflection | pivots, staged plan, resource management, personal learning, improvements |
| Conclusion and Future Work | Communication; Reflection | concise contribution summary and realistic future roadmap |

### Evidence Checklist For Excellent Criteria

- Broader context: social, environmental, technological and economic influences are discussed, not just technical implementation.
- State of the art: public datasets and UAV litter studies are critically compared, not listed.
- Original insight: UAVape is positioned as a response to dataset fragmentation and vape-specific hazardous micro-e-waste, not as another generic litter detector.
- Project management: pivots, risk management, Git history, audit trails and staged implementation are used as evidence.
- Stakeholders: cleanup teams, councils, facilities teams and environmental monitoring organisations are identified, with a plan for feedback even if not all engagement is completed.
- Validation: dataset, annotation, metadata, model-pipeline, public-dataset and cleanup-workflow validation are separated.
- Communication: the main body includes the most important figures/tables; appendices support but do not carry the argument.

### Oral Examination Preparation

Prepare short answers for these likely questions:

1. Why did you not build the physical cleanup robot?
2. What is actually novel if SAM and YOLO already exist?
3. Why are disposable vapes different from generic litter?
4. Why is the YOLO smoke test not a performance result?
5. How do you know your annotations are valid?
6. Why use COCO as the source of truth?
7. Why inspect public datasets instead of merging them?
8. What would you do with more time?
9. How would this become useful for councils or cleaning teams?
10. What are the main risks or ethical issues?

## 11. Immediate Writing Priorities

Write in this order:

1. Introduction
   - easiest place to set the project story and scope
   - should clearly define "not a robot, upstream infrastructure"

2. Literature Review
   - build the gap around vape micro-e-waste, UAV litter detection and dataset fragmentation
   - use the public dataset tables already prepared

3. System Architecture
   - describe the three-workstream model and the implemented React/FastAPI + Python pipeline
   - include diagrams early

4. Methodology
   - write the dataset engine methodology first
   - then detector methodology
   - then cleanup workflow methodology

5. Results
   - fill final counts and screenshots later
   - be careful not to overstate the smoke test

6. Discussion / Reflection
   - use project pivots as design-engineering evidence
   - connect back to rubric learning outcomes

## 12. Open Placeholders

Fill these later:

- final research question wording
- final dataset size and class balance
- final annotation count
- final metadata coverage
- final screenshots
- final UI/system validation results
- final stakeholder feedback if collected
- final YOLO baseline metrics if enough data exists
- final cleanup map/heatmap mockup
