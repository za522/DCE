# UAVape Dataset Engine Features And Validation Plan

This document is a dissertation-writing synthesis note. It gathers the clearest current framing for the UAVape Dataset Engine's features, results evidence and validation metrics in one place, so the dissertation can use a clean structure rather than scattering the same ideas across many markdown files.

It does not change the app, dataset, model training, or project scope.

## 0. UAVape In-Field Data Sourcing Method

This section should sit near the start of the dissertation methodology because it explains why the dataset split is a design decision, not just a training detail.

### Purpose

UAVape's in-field data sourcing method was designed to create a UAV-oriented ground dataset while controlling the factors most likely to affect disposable-vape detection:

| Controlled factor | Why it matters |
|---|---|
| Object scale | Vapes become small targets in aerial or high-angle imagery. |
| Viewpoint | Downward and oblique views produce different object shapes and visible features. |
| Background | Ground texture can become a shortcut if not varied. |
| Object density | Real litter can be isolated, clustered, overlapping, or partially occluded. |
| Hard negatives | Lighters and similar objects test false-positive behaviour. |
| Spatial leakage | Repeated frames from the same location can inflate validation/test results if split incorrectly. |

The dataset therefore used a controlled station-scene-frame protocol rather than treating every captured image as an independent sample.

### Positive And Hard-Negative Inventories

The positive inventory contained 25 disposable vape products. These were selected to cover a range of colours, brands, form factors and material finishes within the project budget. The aim was not to purchase every possible vape variant, but to represent the main visual modes of the class so that the model would not overfit to a single colour, brand, shape or finish.

The hard-negative inventory contained 18 lighters. These were selected because they can resemble disposable vapes from an aerial viewpoint. The inventory included different sizes, colours, plastic finishes and metallic finishes, giving a controlled way to test whether the detector incorrectly classifies visually similar non-vape objects as vapes.

Suggested figure:

| Figure | Content |
|---|---|
| Positive and hard-negative inventory | Left: vape inventory. Right: lighter inventory. |

### Station, Scene And Frame Structure

Data collection used three units:

| Unit | Meaning |
|---|---|
| Station | One physical ground patch or capture location. |
| Scene | One object arrangement at that station. |
| Frame | One captured image, either a still photo or a decimated video frame. |

At each station, three scene types were captured:

| Scene | Setup | Purpose |
|---|---|---|
| Scene A | One isolated vape | Positive example with low clutter. |
| Scene B | One isolated lighter | Hard-negative example with low clutter. |
| Scene C | Three vapes and one lighter in a cluster | Clutter, occlusion and inter-class confusion. |

Each scene produced multiple frames with varied height and angle. This created scale and viewpoint variation without changing the scene identity. If using the current stated protocol of `50 stations x 3 scenes x 5 frames`, the arithmetic produces `750` images. If the final dataset contains `2,490` real-world images, the dissertation should clarify whether that higher count includes additional stills, decimated video frames, repeated captures, extra stations, or extra frames per scene.

### Sensor Proxy And Capture Conditions

An iPhone was used as a controlled low-altitude sensor proxy because practical constraints prevented UAV deployment during collection. This should be framed carefully: the method does not claim to mechanically reproduce a drone platform. It reproduces the visual conditions that matter for the detection task, especially small target scale, downward viewpoint, oblique viewpoint and cluttered outdoor ground surfaces.

Capture height was controlled at approximately `1.0 m` and `1.7 m`, producing different target pixel scales and bounding-box-to-frame ratios. Camera angle varied between top-down and oblique views of roughly `45-60` degrees. Top-down views capture the object footprint, while oblique views capture more of the object's three-dimensional profile and reflect the fact that UAV cameras are not always perfectly perpendicular to the ground.

Stations were selected across outdoor surfaces such as grass, pavement, gravel, leaves, soil and curb edges where available. This reduces the risk of background shortcut learning. If the dataset used only one ground texture, the detector could learn the background context rather than the vape itself.

Inventory rotation was used to reduce intra-class bias. The same vape or lighter was not repeatedly used across many scenes in sequence. Items were rotated across stations so that different colours, brands and shapes appeared across different surfaces and viewpoints.

Clustered scenes were included to represent realistic litter conditions. Real litter is often not cleanly isolated: vapes may sit near lighters, wrappers, leaves, twigs or other debris. The cluster setup forces the detector to handle occlusion and boundary ambiguity. However, clusters should be balanced with isolated scenes, because overusing clusters could teach the model that vapes usually appear in groups.

### Failure-Mode Metadata

Standard detection metrics show whether a model performs well overall, but they do not explain where the model fails. UAV-style litter imagery is affected by surface texture, lighting, clutter, occlusion, motion blur, viewpoint and object scale. UAVape therefore includes environmental metadata for failure-mode analysis.

The metadata schema is:

| Metadata field | Options |
|---|---|
| Surface | grass, pavement, gravel, leaves, soil, curb, indoor, unknown |
| Lighting | daylight, overcast, dusk, shadow, artificial, unknown |
| Background clutter | low, medium, high, unknown |
| Condition | intact, crushed, dirty, wet, partial, unknown |
| Viewpoint | top down, oblique, ground level, unknown |
| Occlusion | none, partial, heavy, unknown |
| Motion blur | none, low, medium, high, unknown |
| Scale band | small, medium, large, unknown |

These fields make the dataset observable. They allow evaluation to be broken down by condition, for example checking whether recall drops on wet pavement, under shadow, under heavy occlusion, at small scale or from oblique viewpoints.

Metadata is important for both positive and hard-negative scenes. Positive scenes support false-negative analysis. Hard-negative scenes support false-positive analysis. This matters because a detector may confuse lighters with vapes only under particular conditions, such as glare, clutter or small scale.

Metadata is most meaningful for real-world validation and test images. Scraped images may show vapes in hands, product photography or non-ground contexts, where ground-surface metadata does not represent the UAV deployment context. For this reason, metadata should be treated as essential for the real-world evaluation set, while scraped and synthetic images are used mainly as training sources and ablation variables.

Scale band should be derived from annotation geometry where possible. A simple method is to compare bounding-box area with full image area. This gives a more consistent scale measure than subjective visual judgement.

### Station-Level Dataset Splitting

The dataset split is a core part of the methodology. Multiple frames from the same scene are useful because they teach scale and viewpoint variation, but they are highly correlated. If images from the same ground patch appear in both training and validation/test sets, the model can memorise background pixels. This creates spatial data leakage and can inflate performance.

To avoid this, UAVape should use station-level partitioning. All frames from the same station are assigned to one split only:

| Split rule | Meaning |
|---|---|
| Train station | Every scene and frame from that station remains in training. |
| Validation station | Every scene and frame from that station remains in validation. |
| Test station | Every scene and frame from that station remains in testing. |

This protects evaluation validity. The validation and test sets contain unseen ground patches, unseen background textures and unseen object arrangements. The model is therefore tested on object generalisation rather than background memorisation.

The final test set should be kept as a pure real-world evaluation set. It should contain real ground images and real hard negatives, and exclude synthetic composites and out-of-context scraped images. Scraped and synthetic images still have value, but their value should be tested through training ablations rather than allowed to make the test set easier or less realistic.

Practical implication for the dissertation and experiments:

| Data source | Train | Validation | Test |
|---|---:|---:|---:|
| Real in-field positives | Yes | Yes, station-separated | Yes, station-separated |
| Real in-field hard negatives | Yes, especially for false-positive learning | Yes, station-separated | Yes, station-separated |
| Scraped positives | Yes, if curated/licensed appropriately | Optional, but not for final deployment-style validation | No for final real-world test |
| Synthetic positives | Yes, as an ablation condition | Optional, but not for final deployment-style validation | No for final real-world test |
| Clean negatives | Yes, if part of background/false-positive training | Yes, if station/source-separated | Yes, if real-world and source-separated |

## 1. What Has Been Covered So Far

The UAVape work has been discussed and documented across several layers:

| Area | Current state |
|---|---|
| Dissertation framing | UAVape is best framed as a dataset construction and perception pipeline, not just a YOLO model, not a physical robot, and not just a SAM demo. |
| Research question | The strongest current direction is: how can a dataset construction pipeline improve the accessibility, consistency, auditability and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study? |
| Dataset engine method | The implemented app supports collection, staging, ingest, duplicate filtering, review, metadata, SAM/DINO-assisted annotation, COCO storage, audit, and YOLO export. |
| Detection method | The ML workflow treats the YOLO pool as the model input, then uses train/validation/test splits, YOLO baselines, ablations, and failure-mode evaluation. |
| Synthetic data method | Synthetic images are generated, reviewed, promoted or rejected, and kept separate from the real COCO source of truth. |
| Cleanup workflow concept | Wireframes/prototypes explore how future detections could become map points, heatmaps and cleanup tasks, but this is a future decision-support layer rather than the current coded dataset engine. |
| Public dataset comparison | Public litter datasets have been inspected as context for dataset fragmentation and transfer/benchmark possibilities. |

The important report move is to keep these as one design-engineering argument:

```text
Fragmented vape/litter imagery
-> dataset construction engine
-> auditable COCO-native annotations
-> YOLO-ready data
-> detector evaluation
-> future cleanup decision support
```

## 2. How To Use This In The Dissertation

This document should feed mainly into three report areas:

| Dissertation section | What to use from this document |
|---|---|
| Design Requirements / System Architecture | Use the design requirements table. This defines what success means in relation to the research question before presenting methods and results. |
| Methodology | Use the method-to-validation mapping. This explains how the engine was implemented and how each requirement was tested. |
| Results / Validation | Use the findings tables and feature inventory. These report what the system achieved and what evidence supports each claim. |

The clean structure is:

1. **Design Requirements**: define what the engine must achieve in relation to the research question.
2. **Methodology**: explain how the engine was implemented and how each requirement was validated.
3. **Results / Findings**: report whether the requirements were met, then show the final implemented feature inventory.
4. **Discussion**: interpret what this proves, what remains limited, and how this prepares later model/cleanup work.

Important distinction:

- **Design requirements** are not the feature list. They are the criteria the project must satisfy to answer the research question.
- **Methodology** explains what was built and what tests/evidence were used.
- **Findings** report the measured outcomes against the design requirements.
- **Core dataset engine features** are the final implemented system inventory and should appear later in the Results chapter.

## 3. Dataset Engine Design Requirements

These requirements should appear in the Design Requirements / System Architecture chapter. They are deliberately tied to the research question:

> How can a dataset construction pipeline improve the accessibility, consistency, auditability, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

| ID | Requirement / claim | Relation to research question | How to validate | Evidence / metric |
|---|---|---|---|---|
| DR1 | The system improves dataset accessibility. | Tests whether fragmented image sources can become usable dataset inputs. | Check whether images can move from collection/upload to Review, curation, annotation and YOLO export without manual file surgery. | Pipeline screenshots, stage counts, exported files, dataset state dashboard. |
| DR2 | The system improves dataset consistency. | Tests whether data remains coherent across metadata, folders and annotation formats. | Run integrity checks across metadata records, image folders, COCO and YOLO exports. | COCO audit, metadata/folder diagnostics, duplicate audit, reconciliation report. |
| DR3 | The system supports curation. | Tests whether candidate images are actively triaged rather than treated as automatically valid. | Count reviewed, approved and rejected images; inspect category assignment. | Review queue count, curated count, rejected count, positive/negative/hard-negative counts. |
| DR4 | The system supports dataset balance. | Tests whether the training-candidate dataset can be shaped deliberately rather than collected accidentally. | Compare current positive / hard-negative / clean-negative ratio against a target composition. | Current ratio, target ratio, needed-to-target counts. |
| DR5 | The system supports failure-mode-aware evaluation. | Tests whether the dataset carries information needed for more than aggregate mAP. | Measure metadata coverage across the failure-mode fields. | Coverage and distributions for surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur. |
| DR6 | AI assistance reduces annotation burden while preserving human audit. | Tests whether SAM2/DINO accelerate annotation without becoming automatic ground truth. | Count generated, accepted, rejected and corrected proposals; compare annotation time if available. | DINO/SAM proposals created, accepted, rejected, correction rate, time per accepted annotation if logged. |
| DR7 | Synthetic generation adds controlled candidate data. | Tests whether the engine can expand training candidates without contaminating real annotations. | Count generated/promoted/rejected synthetic samples and inspect diversity. | Generated count, promoted count, promotion rate, visual diversity screenshot, later model ablation. |
| DR8 | YOLO readiness is achieved. | Tests whether accepted COCO annotations become model-readable object-detection data. | Export YOLO labels and verify image/label/box consistency; run smoke split/training. | YOLO label files, YOLO box count, `dataset.yaml`, export manifest, smoke split/train run. |
| DR9 | The app is auditable and reproducible. | Tests whether the pipeline can be inspected, repeated and defended as a dataset-construction process. | Check that decisions, audits, backups and source-of-truth records are preserved. | JSONL logs, COCO backups, audit reports, reconciliation reports, no auto-accept from AI drafts. |

Optional later requirement if stakeholder workflow evidence is included:

| ID | Requirement / claim | Relation to research question | How to validate | Evidence / metric |
|---|---|---|---|---|
| DR10 | The system prepares future cleanup decision support. | Tests whether detection outputs can be conceptually translated into action. | Show how detections could become map points, evidence crops, heatmaps and task statuses. | Cleanup mapping wireframes, stakeholder feedback, task-status concept. |

## 4. Dataset Engine Method: Implementation And Validation

This section is the bridge between the design requirements and the results. The Methodology chapter should not only say "I built an app." It should explain how each part of the app was implemented to satisfy a requirement, and how the requirement was tested.

| Requirement | Implementation method | Validation method |
|---|---|---|
| DR1 Accessibility | Built a React/FastAPI pipeline with tabs for Collect, Review, Annotate and Audit/Export; supported scrape/upload-style ingestion into staging and Review. | Demonstrate end-to-end movement through stages; record counts at each stage; export YOLO pool. |
| DR2 Consistency | Centralised dataset-state metrics in the backend; reconciled metadata/folder state; preserved COCO as annotation source of truth. | Run COCO audit, duplicate audit and metadata/folder diagnostics; check warnings are zero or documented. |
| DR3 Curation | Added Review workflow for approve positive, approve negative, approve hard_negative or reject. | Report review, curated and rejected counts; show category distribution. |
| DR4 Dataset balance | Added dataset composition dashboard using curated positives, curated hard negatives and curated clean negatives only. | Report current ratio versus target ratio; exclude rejected and pending Review images. |
| DR5 Failure-mode evaluation | Added metadata fields and single/batch editing for surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur. | Report metadata coverage and field distributions; track unknown/missing values. |
| DR6 AI-assisted annotation | Integrated SAM2 point/box proposals and GroundingDINO + SAM2 draft proposals, with manual accept/reject. | Report proposal creation, draft count, accept/reject count, correction/rework count and annotation timing if available. |
| DR7 Synthetic data | Built copy-paste synthetic generation with foregrounds, backgrounds, transformations, review and promotion. | Report generated/promoted/rejected counts, promotion rate and visual diversity examples; keep real COCO untouched. |
| DR8 YOLO readiness | Implemented unsplit COCO-to-YOLO annotation pool export and ML smoke-test scaffold. | Verify label files and box counts match accepted annotations; run smoke split/train only as pipeline validation. |
| DR9 Auditability | Stored decisions in JSONL logs, preserved backups/reports, kept AI proposals as drafts, and exposed diagnostics. | Show audit reports, logs, backup paths, reconciliation output and source-of-truth file structure. |

Methodology wording:

> The dataset engine was evaluated using a requirement-led validation approach. Each requirement was linked to a concrete implementation feature and a measurable evidence source. This allowed the project to validate the dataset-construction workflow independently from later detector accuracy: the engine first had to prove that it could collect, curate, annotate, audit and export data in a controlled and human-audited way.

## 5. Dataset Engine Findings Against Design Requirements

This table is best suited for the Results / Validation chapter. It should eventually be filled with final numbers from the app dashboard, export logs and audit reports.

| Requirement | Finding to report | Result value / placeholder |
|---|---|---|
| DR1 Accessibility | The engine moved images through collection/staging, Review, curation, annotation and YOLO export. | `[final stage counts + screenshot references]` |
| DR2 Consistency | Metadata, folders, COCO and YOLO state were audited and discrepancies were either fixed or documented. | `[COCO audit result]`, `[duplicate audit result]`, `[metadata diagnostic result]` |
| DR3 Curation | Candidate images were separated into positive, negative, hard_negative and rejected categories. | `[review count]`, `[curated count]`, `[rejected count]`, `[category counts]` |
| DR4 Dataset balance | The active curated dataset composition was visible and compared with the target ratio. | `[positive %]`, `[hard-negative %]`, `[negative %]` |
| DR5 Failure-mode evaluation | Metadata fields were available for failure-mode analysis and coverage was measurable. | `[coverage % by field]`, `[unknown counts]` |
| DR6 AI-assisted annotation | SAM2 and DINO/SAM2 generated draft proposals while COCO remained human-accepted only. | `[proposal count]`, `[accepted count]`, `[rejected count]`, `[accept rate]`, `[time if available]` |
| DR7 Synthetic data | Synthetic candidates were generated, reviewed and promoted/rejected before entering training pools. | `[generated]`, `[promoted]`, `[rejected]`, `[promotion rate]` |
| DR8 YOLO readiness | Accepted COCO annotations exported into YOLO-compatible labels and dataset files. | `[YOLO images]`, `[YOLO labels]`, `[YOLO boxes]`, `[smoke test status]` |
| DR9 Auditability | Logs, backups, audit reports and source-of-truth files preserved the decision trail. | `[log/report list]`, `[backup evidence]`, `[no auto-accept statement]` |

Good Results wording:

> The results are reported against the design requirements rather than as a disconnected list of interface features. This makes the validation traceable: the requirements define success, the methodology explains how the system was built and tested, and the findings show whether the system met those criteria.

## 6. Core Dataset Engine Features

This table is also best suited for the Results chapter, but it serves a different purpose from the design-requirement findings. It is the final implemented feature inventory: what the completed dataset construction engine actually contains.

| Feature | What it does | Result / evidence to report | Relevant requirement(s) |
|---|---|---|---|
| Collection / scraping | Finds web image candidates and brings them into the pipeline. | URLs found, images downloaded, failures, duplicates skipped, weak-signal warnings, accepted into Review. | DR1, DR3 |
| Staging / batch ingest | Holds new scrape/upload batches temporarily before they enter Review. | Batch size, accepted count, rejected/skipped count, corrupt or low-resolution count, staging explanation screenshot. | DR1, DR2 |
| Duplicate detection | Prevents repeated images from silently entering the dataset. | MD5 duplicates, pHash near-duplicates, filename collisions, source URL duplicates, duplicate audit report, force-ingest override count. | DR2, DR9 |
| Review / curation | Lets the user classify images as positive, negative, hard_negative or rejected. | Review queue count, curated count, rejected count, positive count, negative count, hard-negative count. | DR3, DR4 |
| Dataset composition dashboard | Shows the current active curated training-candidate dataset. | Positive / hard-negative / clean-negative ratio, current ratio versus target ratio, dataset-total count. | DR4 |
| Metadata editing | Adds image-level failure-mode fields. | Metadata coverage percentage, unknown count, field distributions for surface, lighting, occlusion, clutter, condition, viewpoint, scale and blur. | DR5 |
| Batch metadata editing | Applies metadata updates to selected or filtered image groups. | Number of images updated, confirmation modal screenshot, before/after metadata coverage. | DR5, DR9 |
| AI metadata suggestions | Suggests metadata fields for human review. | Suggestions reviewed, agreement rate, correction rate, low-confidence suggestions, per-field reliability. | DR5, DR9 |
| SAM2 point/box annotation | Converts human prompts into draft masks/boxes for positive images. | Proposal count, accepted count, rejected/cleared count, correction/rework count, annotation time if logged. | DR6, DR9 |
| GroundingDINO + SAM2 drafts | Uses text-prompt DINO boxes and SAM2 masks as human-reviewed annotation drafts. | Raw DINO proposal count, above-threshold boxes, SAM2 draft masks, accepted draft rate, rejected draft rate, screenshot of raw DINO boxes versus blue SAM2 draft masks. | DR6, DR9 |
| COCO master annotations | Stores accepted vape annotations as the real source of truth. | COCO image count, COCO annotation count, annotations per image, category ID check, backup/audit evidence. | DR2, DR8, DR9 |
| YOLO export pool | Converts accepted COCO annotations into YOLO-compatible images/labels. | Exported images, YOLO label files, YOLO box count, `dataset.yaml`, export manifest. | DR8 |
| Synthetic generation and review | Generates controlled synthetic vape samples and requires promotion before training use. | Generated count, promoted count, rejected count, promotion rate, diversity screenshot, synthetic manifest. | DR7, DR9 |
| Audit / export panel | Runs report-only quality checks and export scripts. | Annotation audit status, duplicate audit status, dataset report, manifest generation, YOLO export status. | DR2, DR8, DR9 |
| Dataset consistency diagnostics | Compares metadata, folders and COCO records. | Metadata/folder mismatch count, orphan files, duplicate metadata filenames, stage mismatches, reconciliation report. | DR2, DR9 |
| Public dataset inspection scaffold | Compares UAVape with public litter datasets before any transfer or merging. | Dataset registry, UAVVaste inspection, comparison table, notes on viewpoint/taxonomy/annotation fragmentation. | Contextual investigation, later detection benchmarking |
| ML smoke-test scaffold | Verifies that exported YOLO data can enter a training pipeline. | COCO to YOLO pool export, split creation, tiny YOLO smoke training run, prediction output, explicit warning that this is not accuracy validation. | DR8 |

## 7. Synthetic Data Validation

Synthetic generation should not be validated only by whether the images look nice. It should be validated as a controlled dataset-construction feature.

| Validation layer | Question | Metric / evidence |
|---|---|---|
| Capability evidence | Does the engine provide synthetic generation/review controls? | Screenshot of synthetic panel, foreground/background controls, transform options. |
| Output quantity | How much synthetic data was produced? | Generated image count, generated label count, synthetic metadata rows. |
| Human quality control | How much generated data was considered usable? | Promoted count, rejected count, promotion rate. |
| Visual diversity | Does synthetic generation vary the conditions relevant to UAVape? | Examples by scale, rotation, background, blur, colour, lighting, occlusion. |
| Dataset integrity | Are synthetic samples kept separate from the real COCO source of truth? | Separate synthetic folders/manifests, promoted synthetic pool, no direct write to real COCO. |
| Model value | Does reviewed synthetic data improve detection on real held-out images? | Later ablation: real-only versus real + promoted synthetic; compare recall, F1, mAP and false positives. |

Good dissertation wording:

> The synthetic workflow was evaluated first as a dataset-engine feature: whether it could generate, review, promote and export labelled samples without contaminating the human-reviewed COCO source of truth. Its model value should then be tested separately through a controlled ablation on a real held-out test set.

## 8. Dataset Engine Results Narrative

The Results chapter should not only list dashboard numbers. It should make a sequence of claims:

1. **The pipeline exists and is connected.**
   - Evidence: Collect -> Review -> Annotate -> Audit/Export screenshots and live counts.

2. **Raw candidates are separated from accepted data.**
   - Evidence: staging, review queue, curated/rejected states, synthetic generated/promoted states.

3. **The dataset composition is visible.**
   - Evidence: positive, hard-negative and clean-negative counts and ratios.

4. **Annotations are human-audited.**
   - Evidence: SAM2/DINO proposals are draft-only; COCO changes only after Accept.

5. **Data quality is auditable.**
   - Evidence: annotation audit, duplicate audit, metadata/folder diagnostics, reconciliation reports.

6. **The dataset is model-ready.**
   - Evidence: COCO master, YOLO export pool, label/box counts, smoke training scaffold.

7. **The pipeline supports later evaluation and refinement.**
   - Evidence: metadata fields, source tracking, synthetic/external/hard-negative ablation plan.

## 9. Where Existing Markdown Files Fit

The project already has many useful markdown files. The problem is not lack of content; it is overlap. The recommendation is to keep a small number of authoritative dissertation-planning files and demote the rest to supporting notes.

### Keep As Authoritative

| File | Recommended role |
|---|---|
| `docs/DISSERTATION_WRITING_CONTEXT.md` | Master project framing, rubric alignment, report structure and writing guidance. |
| `docs/DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md` | High-level dissertation chapter plan and rubric-led validation strategy. |
| `docs/DISSERTATION_DATASET_ENGINE_FEATURES_AND_VALIDATION_PLAN.md` | Dataset-engine feature/result/validation synthesis. This file. |
| `docs/DETECTION_METHODOLOGY_FLOW.md` | Detection/YOLO methodology details and experiment protocol. |
| `docs/SYNTHETIC_DATA_METHOD_AND_VALIDATION.md` | Detailed synthetic data method and validation rationale. |

### Keep As Supporting Evidence

| File | Recommended role |
|---|---|
| `docs/ENGINE_VALIDATION_METRICS.md` | Detailed metric definitions and equations. Can be referenced by this file rather than duplicated in the main dissertation plan. |
| `docs/AI_DRAFT_PROPOSALS.md` | Operational detail for GroundingDINO + SAM2 draft proposals. |
| `docs/UI_PRODUCT_SPEC.md` | Product/UI structure of the dataset engine. Useful for screenshots and system description. |
| `docs/ML_RESULTS_SECTION_SKELETON_AND_FIGURE_PLAN.md` | Results-section detail for ML ablations and figures. |
| `experiments/ml/model_evaluation_research_notes.md` | Literature/method context for model metrics and experiment ladder. |
| `external_datasets/notes/dataset_notes.md` | Public dataset comparison evidence. |
| `experiments/dataset_inspection/dataset_unification_notes.md` | Public dataset fragmentation and unification argument. |

### Merge Later Or Reference Only

| File | Suggested handling |
|---|---|
| `docs/DISSERTATION_DEEP_RESEARCH_SYNTHESIS.md` | Useful handoff document; keep for writing-model context, but do not treat as the final dissertation outline if it conflicts with the newer structure. |
| Literature bank files under `docs/literature/` | Keep as source notes. Pull facts into the dissertation selectively rather than merging all content into main planning docs. |
| Cleanup intelligence prototype docs | Keep as evidence for the future workflow concept and stakeholder-facing UI, not as a core dataset-engine validation source. |

## 10. Proposed Merge Strategy

To avoid making the documentation messier, do not immediately merge everything. Use this sequence:

1. **Use this file as the working bridge.**
   - It is the clean place for dataset-engine features, design requirement metrics and results evidence.

2. **Later update `DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md`.**
   - Add a short pointer to this file in the Chapter 3 and Chapter 5 sections.
   - Do not paste all tables there unless that document becomes the final master plan.

3. **Keep `ENGINE_VALIDATION_METRICS.md` as the detailed metric appendix.**
   - It contains formulas such as first-click accuracy, interaction efficiency and annotation time reduction.
   - This current file should use simpler dissertation-facing tables.

4. **Use `SYNTHETIC_DATA_METHOD_AND_VALIDATION.md` for detailed synthetic method text.**
   - Do not duplicate all parameter explanations in the main dissertation plan.
   - Pull only the validation table and key rationale into the report.

5. **Use `DETECTION_METHODOLOGY_FLOW.md` for the model chapter.**
   - This dataset-engine file should stop at "YOLO-ready data" and only briefly mention downstream detector validation.

6. **If writing with another model, give it five files first.**
   - `docs/DISSERTATION_WRITING_CONTEXT.md`
   - `docs/DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md`
   - `docs/DISSERTATION_DATASET_ENGINE_FEATURES_AND_VALIDATION_PLAN.md`
   - `docs/DETECTION_METHODOLOGY_FLOW.md`
   - `docs/SYNTHETIC_DATA_METHOD_AND_VALIDATION.md`

Only add public-dataset notes, literature notes or ML result skeletons when the writing task specifically needs them.

## 11. Recommended Report Placement

| Material | Best report location |
|---|---|
| Core Dataset Engine Features table | Results chapter, as an implemented-feature/evidence table. |
| Validation Metrics For Design Requirements table | Design Requirements chapter, before Methodology. |
| Synthetic Data Validation table | Methodology or Results, depending on whether final synthetic counts/results are available. |
| Detailed equations for SAM2/time/metadata agreement | Methods or appendix, supported by `ENGINE_VALIDATION_METRICS.md`. |
| Detection ablation tables | Model Training/Evaluation chapter or Results chapter, supported by `DETECTION_METHODOLOGY_FLOW.md` and `ML_RESULTS_SECTION_SKELETON_AND_FIGURE_PLAN.md`. |
| Cleanup workflow metrics | Future work / stakeholder validation section unless user feedback is collected. |

## 12. Short Answer For The Dissertation

If this needs to be compressed into one paragraph:

> UAVape was evaluated as a dataset construction engine rather than only as a detector. The validation therefore measured whether candidate images could be collected, staged, deduplicated, curated, metadata-labelled, annotated, audited and exported into YOLO format while preserving a human-audited source of truth. Feature-level evidence included collection and acceptance counts, review/curation counts, dataset composition ratios, metadata coverage, SAM2 and DINO/SAM2 proposal review outcomes, COCO audit results, duplicate and consistency diagnostics, YOLO export counts and synthetic generated/promoted/rejected counts. These metrics show whether the system improves data accessibility, consistency, auditability and detection-readiness before downstream model accuracy is assessed.
