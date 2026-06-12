# UAVape Engine Metrics And Design Specification

This note summarises the metrics, design features, discussion points, and future work for UAVape as a dataset construction engine. It is written for dissertation use: clear, user-facing, and focused on what the system enables rather than implementation detail.

## 1. System Purpose

UAVape is a human-in-the-loop dataset construction engine for disposable vape litter detection. It supports the full path from image acquisition to reviewed metadata, SAM2-assisted annotation, batch audit, and YOLO-ready export.

The engine is designed around one core principle: AI assistance can accelerate dataset creation, but human review remains the source of truth.

## 2. Dataset Construction Metrics

| Metric | What It Shows | Why It Matters |
|---|---|---|
| Review queue count | Images waiting for human curation | Measures acquisition workload. |
| Curated positives | Images confirmed to contain vape litter | Measures positive dataset growth. |
| Hard negatives | Lookalike/non-vape images retained for training | Supports false-positive reduction. |
| Rejected images | Images removed from the dataset flow | Shows quality-control filtering. |
| Annotated positives | Positive images with accepted COCO annotations | Measures annotation completion. |
| Unannotated positives | Positive images still needing annotation | Shows remaining annotation work. |
| COCO images | Images registered in the real source-of-truth annotation file | Confirms real dataset state. |
| COCO annotations | Accepted object annotations | Measures labelled object count. |
| YOLO-ready files | Images/labels exported for training | Confirms training readiness. |
| Empty hard-negative labels | Hard negatives exported with no vape boxes | Ensures false-positive examples enter YOLO correctly. |

## 3. Metadata Metrics

Metadata is used for failure-mode analysis rather than YOLO training itself. Human-reviewed metadata is treated as the reference value.

| Metric | What It Shows | Discussion Use |
|---|---|---|
| Metadata done / total | Images with AI-suggested or reviewed metadata | Shows metadata coverage. |
| Missing / failed metadata | Images without usable metadata | Shows VLM coverage gaps. |
| Average AI confidence | Mean confidence across suggested fields | Helps assess reliability of VLM metadata. |
| Per-field confidence | Confidence by surface, lighting, clutter, viewpoint, etc. | Reveals weak metadata categories. |
| Human edited count | Images where user changed AI metadata | Measures AI-human disagreement. |
| Changed-field ranking | Which fields were corrected most often | Useful discussion point for prompt refinement. |
| Correction examples | AI value vs human final value | Gives qualitative evidence of metadata ambiguity. |
| Metadata value distribution | Counts for each field value across a batch | Supports stratified dataset analysis. |

Tracked metadata fields:

| Field | Purpose |
|---|---|
| `surface` | Ground or support surface, e.g. pavement, soil, grass. |
| `lighting` | Daylight, shadow, artificial light, overcast, etc. |
| `background_clutter` | Competing objects/litter/lookalikes, not natural texture alone. |
| `condition` | Object condition, e.g. intact, dirty, wet, crushed. |
| `viewpoint` | Top-down, oblique, or unknown. |
| `occlusion` | Whether the object is partly hidden. |
| `motion_blur` | Blur level. |
| `scale_band` | Approximate object scale, derived from annotation when available. |

## 4. SAM2 Annotation Metrics

| Metric | What It Shows | Why It Matters |
|---|---|---|
| SAM2 proposals created | Number of click-to-mask attempts | Measures use of SAM2 assistance. |
| SAM2 proposals accepted | Number converted into final COCO annotations | Measures useful proposals. |
| Proposal accept rate | Accepted / created proposals | Quick estimate of proposal usefulness. |
| First-Click Accuracy (FCA) | Accepted annotations needing no correction after first click | Measures first-attempt SAM2 quality. |
| Interaction efficiency | Accepted annotations / accepted plus corrections | Measures total correction burden. |
| Correction events | Re-clicks, shift-clicks, clears, deletes, polygon edits | Captures user friction. |
| Correction breakdown | Type of correction events | Shows where SAM2 fails in practice. |
| Mean time to accept | Time from first SAM2 interaction to accepted annotation | Measures annotation speed. |
| Batch session time | Total logged annotation session duration | Supports annotation-efficiency discussion. |
| Mean time per annotation | Session time / accepted annotations | Useful for comparison with manual baseline. |

Important interpretation:

- FCA is not model accuracy.
- FCA measures whether the first SAM2 proposal was usable enough for human acceptance.
- Final annotation correctness still depends on human review.

## 5. Audit And Export Metrics

| Metric | What It Shows | Why It Matters |
|---|---|---|
| Annotation audit status | Whether COCO annotations pass structural checks | Protects against broken training labels. |
| Duplicate audit status | Whether duplicate/near-duplicate checks have been run | Supports dataset quality control. |
| YOLO export status | Whether COCO was converted into YOLO labels | Confirms training pool generation. |
| YOLO label files | Number of exported label files | Confirms export completeness. |
| YOLO boxes | Number of exported bounding boxes | Confirms annotation conversion. |
| Mixed real + synthetic pool status | Whether synthetic-promoted data was combined with real export | Supports ablation experiments. |
| Manifest generation | Dataset inventory with metadata and source fields | Supports dissertation reporting and reproducibility. |

## 6. Batch-Level Metrics View

Each batch has a compact validation strip:

| Section | Shows |
|---|---|
| Intake | Total, positive, hard negative, rejected. |
| Metadata | Done/total, human edited, missing/failed. |
| Annotation | Annotated positives, positive count, COCO annotation count, session time. |
| SAM2 | FCA, interaction efficiency, correction count, mean time. |
| YOLO ready | Exported files vs training candidates, hard-negative empty labels. |

The detailed view adds graphs and counts for:

- metadata confidence by field;
- metadata value distribution by field;
- changed metadata fields;
- correction examples;
- SAM2 correction breakdown;
- batch session time and mean time per annotation.

## 7. Implemented Engine Features

| Feature | User-Facing Purpose |
|---|---|
| Data Acquisition tabs | Separates scraping, upload, and synthetic data workflows. |
| Photo upload | Adds field/staged photos into Review. |
| HEIC/HEIF support | Enables iPhone photo upload through conversion to JPEG. |
| Chunked large uploads | Allows large batches without browser string-length failures. |
| Video upload and frame extraction | Creates reviewable frames from video clips. |
| Optional near-duplicate video frame skipping | Reduces repeated frames when desired. |
| Review queue | Human decides positive, hard negative, negative, or reject. |
| Review hotkeys | `U/I/O/P` for fast classification. |
| Auto VLM metadata in Review | Metadata starts before classification when images are selected. |
| Auto VLM metadata in Annotate | Metadata starts when annotation image is selected. |
| Metadata auto-save | Dropdown changes save immediately and log AI-human differences. |
| SAM2 mode | Click-to-mask annotation workflow. |
| AI mode | DINO + SAM2 draft proposal workflow. |
| Manual accept before COCO update | Prevents automatic AI labels entering ground truth. |
| Hard-negative lane | Lets user inspect hard negatives separately. |
| Batch metrics dashboard | Shows batch-level readiness and quality. |
| LLM batch summary | Generates a readable batch summary from audited metrics. |
| YOLO export | Converts accepted real COCO annotations into YOLO labels. |
| Mixed real + synthetic export | Builds a separate combined training pool. |
| Synthetic generation workflow | Creates controlled synthetic samples without modifying real COCO. |

## 8. Design Specifications

| Area | Design Decision |
|---|---|
| Human source of truth | COCO annotations and final metadata values only change after human action. |
| AI metadata | VLM suggestions are draft-only and reviewed by the user. |
| AI annotation | DINO/SAM2 proposals are draft-only and accepted manually. |
| Hard negatives | Kept unannotated for YOLO false-positive learning. |
| Clean negatives | Lower priority for metadata unless needed later. |
| Synthetic data | Separate from real COCO; promoted synthetic data enters YOLO pools only. |
| Batch accounting | Metrics are grouped by upload/scrape/source batch. |
| Audit-first export | Export is regenerated from source-of-truth data. |
| Large-batch support | Uploads are chunked while preserving one batch ID. |
| Keyboard workflow | Hotkeys and arrow navigation reduce repeated clicking. |
| Dissertation traceability | Logs support method validation, prompt refinement, and failure analysis. |

## 9. Discussion Points From Iteration

These are useful points for the dissertation discussion section.

| Iteration | What Changed | Why It Matters |
|---|---|---|
| VLM before annotation | Metadata now queues in Review and Annotate | Supports faster workflow and allows metadata to inform later AI prompt choices. |
| Metadata auto-save | Dropdown changes are logged immediately | Reduces user friction and captures human corrections more reliably. |
| Background clutter definition | Prompt refined so clutter means competing objects/litter, not natural texture alone | Shows that metadata categories require domain-specific definitions. |
| Viewpoint vocabulary refinement | Removed `ground_level`; kept top-down/oblique/unknown | Simplifies labels for UAV-style analysis. |
| Lower VLM confidence threshold | VLM now gives best-effort suggestions rather than overusing unknown | Improves batch distributions while retaining confidence as uncertainty evidence. |
| Chunked upload | Large photo batches are uploaded in smaller chunks with one batch ID | Makes real field-scale use practical. |
| Session metric protection | Empty SAM2 sessions are not logged | Prevents accidental start/stop actions from polluting timing metrics. |
| Thin annotation overlays | UI mask/bbox styling was reduced | Improves visual inspection during annotation. |
| Audit metrics expansion | Added metadata distributions, correction examples, session timing | Makes the engine evaluable, not just usable. |
| LLM batch summaries | Summaries are generated from audited metrics, not raw images | Creates dissertation-ready narrative while preserving traceability. |

Key discussion framing:

- The system became more useful through iterative prompt and workflow refinement.
- Metadata categories are not neutral; they need definitions aligned with the research question.
- Human corrections are not failures of the system; they are measurable evidence of ambiguity and model limits.
- Batch-level accounting is essential because dataset construction quality is uneven across sources.
- UAV-style detection needs metadata because aggregate mAP alone cannot explain failures caused by scale, viewpoint, clutter, blur, or occlusion.

## 10. Current Limitations

| Limitation | Impact |
|---|---|
| Full-resolution annotation mapping is not complete | Current annotation uses resized/preview image coordinates. |
| Manual polygon baseline still needed | Time reduction cannot be formally claimed without baseline comparison. |
| Batch AI labelling reliability still needs hardening | Long batch AI runs need better progress, cancellation, and resume behaviour. |
| VLM metadata is approximate | Human-reviewed values remain necessary. |
| Synthetic data needs careful ablation | It should support training, not dominate final test evidence. |
| External data is useful but heterogeneous | Requires careful separation from real target-domain evaluation. |
| UAV deployment gap remains | True UAV imagery and small-object tiling may be needed later. |

## 11. Future Work

| Future Work | Purpose |
|---|---|
| Full-resolution annotation refactor | Preserve original resolution while displaying fast previews. |
| Manual baseline annotation study | Compare manual polygon time against SAM2-assisted time. |
| Robust batch AI labelling | Add cancellable/resumable progress and failure-tolerant proposal queues. |
| Export grouping for ablations | Build controlled pools: real only, real + hard negatives, real + external, real + synthetic. |
| Stratified YOLO evaluation | Report performance by metadata field and source type. |
| UAV-specific testing | Evaluate on real UAV-like frames with small objects and oblique/top-down views. |
| Tiling experiments | Improve small-object detection in high-resolution UAV scenes. |
| Active review suggestions | Prioritise images with low metadata confidence or high annotation friction. |
| Better hard-negative taxonomy | Separate pens, batteries, wrappers, cigarette waste, cables, and other lookalikes. |
| Batch-level dissertation exports | Export concise tables/figures from batch metrics for the final report. |

## 12. Suggested Dissertation Use

Use this engine as evidence for three claims:

1. UAVape operationalises a reproducible dataset construction method for disposable vape litter.
2. Human-in-the-loop AI assistance reduces friction while preserving annotation and metadata quality control.
3. Batch-level metrics make dataset construction auditable, allowing discussion of failure modes rather than relying only on final detector scores.

