# UAVape Dissertation Deep-Research Synthesis

This document is a handoff for a future deep-research or writing model. It synthesises the current UAVape dissertation planning documents, the revised structure proposed in chat, and the separate `deep-research-report.md` evidence catalogue.

It should be used as the high-level structure and argument guide. It does not replace:

- `docs/DISSERTATION_WRITING_CONTEXT.md`
- `docs/DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md`
- `docs/literature/PAPER_MEMORY_BANK.md`
- `experiments/ml/model_evaluation_research_notes.md`
- `external_datasets/notes/dataset_notes.md`

Do not use this document to write the full dissertation automatically unless explicitly asked. Use it first to understand the intended argument, structure, claims, evidence gaps and writing priorities.

## 1. Purpose Of This Handoff

The next writing model should use this document to:

- understand UAVape as one coherent design-engineering argument, not three unrelated technical projects;
- keep the dissertation optimised for the Imperial Design Engineering rubric;
- preserve the distinction between implemented work, validated smoke-test work and future conceptual work;
- avoid overclaiming model performance, autonomous cleanup or public dataset merging;
- place research evidence into the right chapter without turning the literature review into a topic dump.

The goal is structure, argument flow, rubric alignment and evidence mapping. Detailed paper-level citation accuracy can be handled later.

## 2. Accepted Dissertation Framing

UAVape should be framed as:

> A dataset construction and perception infrastructure project for hazardous micro-e-waste detection.

The dissertation should not be framed as:

| Weak framing | Why it is weaker |
|---|---|
| "I trained YOLO to detect vapes." | Too narrow. It makes the project depend on model accuracy and underplays the dataset-engineering contribution. |
| "I built a drone or robot vape cleanup system." | Overclaims. Physical pickup, full field deployment and autonomous cleanup are out of scope. |
| "I used SAM to annotate vapes." | Makes one tool sound like the contribution. SAM is one method inside a larger human-audited pipeline. |
| "I compared public litter datasets." | Too literature-heavy. The public dataset work supports the built project rather than replacing it. |

Recommended thesis statement:

> Disposable vape litter is a difficult hazardous micro-e-waste class because it is small, visually varied, easily confused with other litter, and operationally relevant to cleanup teams. UAVape responds by designing and validating an upstream dataset construction pipeline that turns fragmented imagery into human-audited, COCO-native, YOLO-ready data, with failure-mode metadata and a future pathway from detections to cleanup decision support.

One-sentence internal story:

> Before disposable-vape litter can be reliably detected or cleaned up by automated systems, the imagery must first be made accessible, auditable, consistently annotated, failure-mode-labelled and model-ready; UAVape designs and validates that upstream pipeline, then shows how it can lead toward future cleanup-ready spatial intelligence.

## 3. Differences From The Current Plan

The current UAVape planning docs are already strong. The revised plan mainly improves emphasis and ordering.

| Area | Current plan | Revised synthesis |
|---|---|---|
| Research question | Focuses on accessibility, consistency and detection-readiness. | Adds auditability explicitly because reproducibility, backups, COCO audits and metadata reconciliation are central strengths. |
| Workstream balance | Three connected workstreams are listed. | Workstreams are weighted: dataset engine is the core contribution; YOLO validates readiness; cleanup mapping is a future-facing operational concept. |
| Chapter 3 | Contains requirements, architecture and validation overview. | Should become more rubric-heavy: design brief, requirements, quantified success criteria, architecture, quality management and project management. |
| Chapter 5 | Reports results and validation. | Should validate directly against Chapter 3 success criteria. |
| Cleanup mapping | Included as part of the dissertation spine. | Carefully scoped as a concept/future operational layer unless mockups or stakeholder evidence are produced. |
| Project management/reflection | Covered in planning docs. | Should be a visible chapter or substantial section because the rubric explicitly rewards scope pivots, uncertainty management, audit trails and personal development. |

## 4. Final Recommended Research Question

Recommended final research question:

> How can a dataset construction pipeline improve the accessibility, consistency, auditability, and detection-readiness of fragmented litter imagery, using disposable vape litter as a hazardous micro-e-waste case study?

Why this is strongest:

- It covers the whole project without making SAM, YOLO or cleanup mapping carry the entire dissertation.
- It is broad enough for a design-engineering system, but specific enough because disposable vape litter is the case study.
- It supports validation through dataset integrity, metadata coverage, COCO audit, YOLO export, smoke testing, public dataset benchmarking and future cleanup workflow reasoning.
- It avoids claiming robust field detection or a completed autonomous cleanup system.

Recommended sub-questions:

1. Dataset construction: How can disposable vape litter be represented as structured, accessible, detection-ready data while preserving small-object and in-the-wild failure modes?
2. Annotation: How can SAM-assisted annotation support faster mask/bounding-box creation while preserving human audit and COCO compatibility?
3. Detection readiness: Can accepted annotations be exported into a YOLO-ready pool and verified through an end-to-end training smoke test?
4. Failure-mode evaluation: How can metadata such as surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur support more informative evaluation than aggregate mAP alone?
5. Operational tasking: How could future detections become map points, heatmaps, evidence crops and cleanup tasks?

## 5. Workstream Weighting

Do not present the three workstreams as equal.

| Workstream | Dissertation role | Approximate emphasis |
|---|---|---:|
| A. Dataset construction engine | Main design-engineering response and core contribution. | 50-60% |
| B. Detection/evaluation | Validation of detection-readiness, not the whole project. | 25-35% |
| C. Cleanup mapping/workflow concept | Operational value proposition and future-facing design layer. | 10-15% |

Methodology and Results should mirror these workstreams because the evidence differs by workstream. Discussion should recombine them into one argument:

```text
dataset infrastructure is the bottleneck
-> YOLO export/smoke testing validates detection-readiness
-> cleanup mapping explains operational value
```

## 6. Final Recommended Dissertation Structure

### Abstract

Purpose: Summarise the problem, system, validation and future pathway.

Must include:

- disposable vapes as hazardous micro-e-waste;
- fragmented litter datasets and weak vape-specific coverage;
- React/FastAPI + Python dataset engine;
- curation, metadata, SAM-assisted COCO annotation, YOLO export and smoke test;
- cautious conclusion: pipeline validated; robust detector and field cleanup deferred unless evidence exists.

Placeholders:

- final dataset count;
- final annotation count;
- metadata coverage;
- YOLO export count;
- smoke-test or baseline result.

### Chapter 1 - Introduction: Problem, Scope, Question, Contribution

Purpose: Hook the reader and define what UAVape is and is not.

Key argument: Disposable vape litter is not ordinary litter. It is a small, hazardous, visually variable micro-e-waste class. UAVape focuses on upstream dataset/perception infrastructure rather than physical pickup.

Suggested subsections:

1. Disposable vape litter as hazardous micro-e-waste
2. Why disposable vapes are difficult to detect and recover
3. From cleanup ambition to upstream perception infrastructure
4. Dataset fragmentation and the project gap
5. Research question and sub-questions
6. Contributions
7. Report structure

Essential figures/tables:

- project boundary diagram: in scope vs out of scope;
- one-line pipeline from image collection to future cleanup tasking;
- research question, objectives and contribution summary.

Rubric focus: Contextual Investigation, Communication.

### Chapter 2 - Contextual Investigation And Benchmarking

Purpose: Prove that UAVape responds to a real design-engineering gap.

Key argument: Existing litter detection work shows feasibility, but public datasets are fragmented by viewpoint, taxonomy, annotation format and metadata depth. Disposable vapes remain underrepresented.

Argument-led flow:

1. Disposable vapes as hazardous micro-e-waste
2. The complete cleanup pipeline: scouting, perception, localisation, tasking, retrieval, disposal
3. Why UAVape focuses on data, perception and tasking readiness
4. Dataset fragmentation as the bottleneck
5. Public litter dataset landscape
6. Annotation formats and COCO/YOLO conversion
7. Small-object and UAV/aerial detection challenges
8. Why aggregate mAP is not enough
9. Operational mapping and cleanup decision support
10. Synthesised research gap

Essential figures/tables:

- full cleanup pipeline diagram;
- public dataset comparison matrix;
- annotation format comparison table;
- synthesised gap diagram.

Rubric focus: Contextual Investigation, Communication.

### Chapter 3 - Design Brief, Requirements, Architecture, And Project Management

Purpose: Translate the contextual gap into design requirements, measurable success criteria, system architecture and project-management evidence.

Key argument: UAVape is deliberately scoped as upstream perception infrastructure. It builds the dataset, annotation, audit, export and future tasking pipeline needed before automated cleanup can be practical.

Suggested subsections:

1. Scope boundary: why physical pickup is out of scope
2. Stakeholders and use context
3. Three-workstream system model
4. Design requirements
5. Quantified success criteria and validation benchmarks
6. System architecture
7. Data architecture: metadata, COCO master, YOLO pool
8. Risk, ethics and quality-management plan
9. Project-management timeline and pivots

Essential figures/tables:

- three-workstream diagram;
- React/FastAPI + Python service architecture;
- data architecture diagram;
- design requirements table;
- success criteria / validation benchmark matrix;
- risk and mitigation table;
- project pivot and staged implementation timeline.

Rubric focus: Project Management, Design Engineering Process, Validation, Communication.

### Chapter 4 - Design Engineering Process And Methodology

Purpose: Explain exactly what was built and how each part was tested.

Key argument: UAVape is a pipeline methodology, not a single model script.

#### 4.1 Workstream A - Dataset Construction Engine

Use this pipeline:

```text
Collect -> Stage/Ingest -> Review/Curate -> Metadata -> SAM-assisted annotation -> COCO master -> Audit -> YOLO export
```

Include:

- image collection and scraping/search;
- staging and batch ingest;
- duplicate detection and force-ingest override;
- review and curation;
- positive, negative and hard-negative categories;
- failure-mode metadata schema;
- SAM-assisted annotation workflow;
- COCO master annotations;
- audit and reconciliation;
- YOLO annotation pool export.

#### 4.2 Workstream B - Detection/Evaluation Methodology

Use this pipeline:

```text
COCO master -> YOLO pool -> split -> smoke test / baseline -> metrics -> error analysis -> failure-mode breakdown
```

Include:

- YOLO-ready pool;
- smoke-test purpose;
- future fixed split strategy;
- YOLO11n/YOLO11s baseline ladder;
- metrics: precision, recall, F1, mAP@50, mAP@50:95, FP/FN, FPS and model size;
- hard-negative ablation;
- UAVVaste/SODA transfer or benchmark plan;
- failure-mode evaluation.

#### 4.3 Workstream C - Cleanup Mapping/Workflow Concept

Use this pipeline:

```text
detections -> map points -> heatmap -> cleanup task list -> evidence crop/confidence -> assigned/collected/verified status
```

Include:

- detection outputs as evidence points;
- map point and heatmap concept;
- evidence crop, confidence and model version;
- cleanup status lifecycle;
- stakeholder workflow;
- planned or completed feedback method.

Rubric focus: Design Engineering Process, Validation, Communication.

### Chapter 5 - Results And Validation

Purpose: Report evidence against the success criteria defined in Chapter 3.

Key argument: UAVape validates the dataset construction and export pipeline now. Model performance and cleanup deployment should only be claimed if evidence exists.

Suggested sections:

1. Dataset engine validation:
   - dataset counts;
   - positive/negative/hard-negative balance;
   - annotation counts;
   - metadata coverage;
   - duplicate audit;
   - COCO audit;
   - metadata/folder reconciliation;
   - accepted annotation examples;
   - public dataset inspection outcome.

2. Detection-readiness validation:
   - YOLO export count;
   - label file count;
   - box count;
   - smoke split;
   - smoke training completion;
   - prediction output;
   - explicit statement that smoke-test accuracy is not meaningful.

3. Cleanup workflow validation:
   - include only if evidenced;
   - map/heatmap mockup;
   - task list mockup;
   - stakeholder feedback scores or themes.

Rubric focus: Validation, Communication.

### Chapter 6 - Discussion

Purpose: Recombine the three workstreams into one argument.

Key argument: UAVape's value is not only model accuracy. Its contribution is making disposable-vape litter data more accessible, consistent, auditable and detection-ready, while creating a route from perception to cleanup decision support.

Suggested subsections:

1. Answering the research question
2. Why dataset construction is the central bottleneck
3. What SAM-assisted annotation contributes, and what it does not solve
4. What the YOLO smoke test proves, and what it does not prove
5. Comparison with UAVVaste, SODA, TACO and other public datasets
6. Impact of failure-mode metadata
7. Operational implications for cleanup teams
8. Limitations
9. Future work

Rubric focus: Contextual Investigation, Validation, Reflection, Communication.

### Chapter 7 - Project Management And Reflection

Purpose: Explicitly satisfy the Project Management and Reflection criteria.

Key argument: The project matured through scope control, technical pivots and learning: from an over-broad cleanup robot ambition to a stronger, auditable dataset-engineering contribution.

Suggested subsections:

1. Original ambition and scope pivot
2. Project-management strategy and staged implementation
3. Quality management: logs, backups, audits, Git and documentation
4. Stakeholder and risk management
5. Personal skills development
6. Benchmarks and growth opportunities
7. Future professional development plan

Rubric focus: Project Management, Reflection, Communication.

### Chapter 8 - Conclusion And Future Work

Purpose: Close without overclaiming.

Suggested subsections:

1. Final answer to research question
2. Contributions
3. What has been validated
4. What remains unvalidated
5. Future work roadmap

Rubric focus: Communication, Reflection, Validation.

## 7. Rubric Alignment

| Chapter | Contextual Investigation | Project Management | Design Engineering Process | Validation | Reflection | Communication |
|---|---|---|---|---|---|---|
| Abstract | Light | - | Light | Light | - | Strong |
| 1. Introduction | Strong | Light | Light | Light | - | Strong |
| 2. Contextual Investigation | Strongest | - | Light | Light | - | Strong |
| 3. Brief, Requirements, Architecture and PM | Medium | Strongest | Strong | Strong | Light | Strong |
| 4. Methodology | Medium | Medium | Strongest | Strong | - | Strong |
| 5. Results and Validation | Light | Light | Medium | Strongest | - | Strong |
| 6. Discussion | Strong | Medium | Medium | Strong | Medium | Strong |
| 7. Project Management and Reflection | Light | Strong | Medium | Medium | Strongest | Medium |
| 8. Conclusion | Medium | - | Medium | Medium | Medium | Strong |

All six learning outcomes must be visible. Project Management and Reflection should not be left as small afterthoughts because the rubric explicitly rewards uncertainty management, adaptation, benchmarks and personal development.

## 8. Quantified Success Criteria

Success criteria should appear in Chapter 3 before methodology and results. Chapter 5 should then report against them.

| Objective | Success criterion | Evidence | Results placeholder |
|---|---|---|---|
| Build complete dataset workflow | Images can move from collection/staging to review, metadata, annotation, audit and YOLO export without manual file surgery. | UI screenshots, pipeline logs, dataset state endpoint. | `[pipeline pass evidence]` |
| Ensure data integrity | COCO audit has 0 critical errors; metadata/folder mismatches are resolved or documented. | Audit script, reconciliation report. | `[audit result]` |
| Support correct annotation | Multiple vapes per image become multiple COCO annotations; accepted annotations use correct category IDs and are backed up. | COCO records, UI tests, backup files. | `[annotation correctness result]` |
| Enable failure-mode evaluation | Metadata coverage is reported for surface, lighting, occlusion, clutter, condition, scale, viewpoint and blur. | Metadata dashboard/export. | `[coverage % by field]` |
| Prove YOLO export readiness | COCO annotations export to YOLO image/label pool; smoke split/train/predict completes. | Export manifest, smoke-test logs. | `[YOLO pool count]`, `[smoke result]` |
| Avoid overclaiming model performance | Smoke test is labelled as pipeline validation, not accuracy. | Results wording. | `[noted explicitly]` |
| Benchmark public datasets | Public datasets are compared by viewpoint, taxonomy, format and metadata gaps; no blind merging. | Dataset comparison table. | `[dataset inspection coverage]` |
| Show cleanup relevance | Detections are represented as possible map/tasking outputs. | Workflow diagram, mockup, stakeholder feedback if available. | `[mockup/feedback result]` |

## 9. Evidence From `deep-research-report.md`

The attached deep-research report is useful as an evidence catalogue, not as final verified citation text. Its source markers are compact and need checking against the original sources before final writing.

Useful evidence areas:

| Evidence area | Use in dissertation | Verification note |
|---|---|---|
| UK litter scale and cost | Introduction and Contextual Investigation. Shows that litter has public cost and operational burden. | Verify the exact source and year before citing figures such as GBP699m or GBP1bn. |
| Social inequality and public perception | Contextual Investigation. Supports broader social/environmental context. | Verify Keep Britain Tidy figures and wording. |
| Vape waste scale | Introduction. Establishes disposable vapes as a growing waste stream. | Verify Material Focus figures, dates and post-ban wording. |
| Incorrect disposal and awareness gaps | Introduction/Discussion. Supports need for better detection, recovery and public systems. | Verify exact survey dates and sample context. |
| Battery fire risk | Introduction. Supports hazardous micro-e-waste framing. | Verify claims about battery fires and whether they refer to all hidden batteries or vapes specifically. |
| Policy context | Contextual Investigation. Shows relevance of the UK single-use vape ban and WEEE obligations. | Verify legislation dates and scope. |
| Cleanup workflow evidence | Literature Review. Connects detection to real street-cleaning responsibility. | Verify EPA 1990 section and local authority duty framing. |
| Ellipsis Earth / litter mapping precedent | Contextual Investigation and Discussion. Shows value of ML/image-based litter mapping. | Treat as precedent/case study, not proof UAVape achieves equivalent impact. |
| Dataset fragmentation evidence | Literature Review. Supports public dataset comparison. | Cross-check with `dataset_notes.md` and original dataset sources. |
| UAVVaste details | Literature Review, Methodology and Discussion. Supports UAV benchmark comparison and georeferencing context. | Cross-check with `docs/literature/PAPER_MEMORY_BANK.md`, `model_evaluation_research_notes.md` and the UAVVaste paper. |

Do not paste these statistics into the final dissertation without verifying the original source, date and wording.

## 10. Additional Source Context For The Writing Model

For high-level writing and structure, give the writing model these documents:

1. `docs/DISSERTATION_DEEP_RESEARCH_SYNTHESIS.md`
2. `docs/DISSERTATION_WRITING_CONTEXT.md`
3. `docs/DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md`
4. `docs/literature/PAPER_MEMORY_BANK.md`
5. `experiments/ml/model_evaluation_research_notes.md`
6. `external_datasets/notes/dataset_notes.md`

For detailed literature-writing and citation checks, also provide:

- `s11042-026-21440-1.pdf`
- `remotesensing-13-00965-v2.pdf`
- original source links for any figures in `deep-research-report.md`

The PDFs are not essential for high-level structure, but they are important once exact claims, metrics and references are being written.

## 11. Claims To Use And Avoid

Use:

- "dataset construction as a design-engineering problem"
- "accessible, auditable, detection-ready data"
- "human-audited SAM-assisted annotation"
- "COCO-native source of truth"
- "YOLO smoke test validates pipeline readiness, not accuracy"
- "public datasets are inspected for comparison and possible transfer-learning hypotheses"
- "cleanup mapping is a future decision-support pathway"

Avoid:

- "UAVape robustly detects vapes" unless real validation supports it
- "SAM automates labelling"
- "public datasets are merged"
- "cleanup mapping is deployed"
- "UAVape is a physical robot"
- "UAVape is a field UAV deployment system"
- "the smoke test proves model accuracy"

## 12. Instructions For The Writing Model

Use this synthesis as the main structure guide.

Priorities:

1. Optimise the dissertation for structure, argument flow, rubric alignment and communication.
2. Keep the literature review argument-led rather than source-by-source.
3. Keep the main body lean because the report has a 35-page limit.
4. Use the revised plan as the main structure.
5. Use deep-research facts as candidate evidence, but flag any fact requiring verification.
6. Make implemented work, smoke-test validation and future work visibly distinct.
7. Avoid overclaiming detector performance, field deployment or automated cleanup.
8. Make figures and tables carry the argument instead of hiding essential evidence in appendices.

Suggested writing sequence:

1. Chapter 1: Introduction
2. Chapter 3: Requirements, Architecture and Project Management
3. Chapter 4: Methodology
4. Chapter 2: Contextual Investigation
5. Chapter 5: Results and Validation
6. Chapter 6: Discussion
7. Chapter 7: Project Management and Reflection
8. Abstract and Conclusion last

## 13. Remaining Gaps To Fill Before Final Writing

- Final dataset counts, annotation counts and metadata coverage.
- Final COCO audit result.
- Final YOLO pool export count.
- Whether any meaningful YOLO baseline exists beyond smoke testing.
- Whether cleanup mapping has mockups or stakeholder feedback.
- Verified source details for all statistics in `deep-research-report.md`.
- Final figure/table selection for the 35-page main body.
