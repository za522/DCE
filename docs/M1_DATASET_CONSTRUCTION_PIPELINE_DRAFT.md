# M.1 Dataset Construction Pipeline Draft

This file is a polished working draft for the dissertation methodology section. It is written from the user's rough structure, but reorganised so the research method leads and the UAVape application is introduced as the implementation mechanism.

## Recommended Section Logic

Do **not** make the dataset engine the first conceptual object. Make the **dataset construction method** the first conceptual object.

Clean order:

1. State the dataset-construction problem.
2. State the methodological response: a multi-source, curated, metadata-rich, COCO-native, YOLO-exportable pipeline.
3. Introduce UAVape as the system that operationalises this method.
4. Explain each method stage: acquisition, synthetic augmentation, curation, metadata, annotation, audit/export.

In other words:

```text
Problem -> Method pipeline -> UAVape implementation -> stage-by-stage method
```

This avoids mixing two stories. The app is not the method by itself; it is the infrastructure used to execute the method reproducibly.

## Proposed M.1 Structure

```text
M.1 Dataset Construction Pipeline
  M.1.1 Pipeline Rationale And System Overview
  M.1.2 Data Acquisition And Source Strategy
  M.1.3 Synthetic Copy-Paste Augmentation
  M.1.4 Curation And Hard-Negative Construction
  M.1.5 Metadata Labelling
  M.1.6 COCO Annotation
  M.1.7 Audit And YOLO Export
```

## M.1 Dataset Construction Pipeline

The literature review identified dataset construction as a primary bottleneck in UAV-assisted litter detection. Existing datasets vary in viewpoint, taxonomy, annotation format and metadata depth, while disposable vapes are absent as a dedicated hazardous micro-e-waste class. Creating detection-ready vape data therefore required more than image collection alone: it required a structured process for acquiring, filtering, describing, annotating and exporting data in a consistent and auditable form.

To address this, UAVape used a multi-source dataset construction pipeline. The pipeline combines real vape imagery, hard-negative distractors, synthetic UAV-style composites, failure-mode metadata, COCO annotations and YOLO export. UAVape, a React/FastAPI dataset engine backed by Python data-processing scripts, was developed to operationalise this pipeline in a single workflow rather than relying on disconnected tools for scraping, metadata labelling, annotation, synthetic generation and export.

**Figure M.1. UAVape Dataset Construction Pipeline**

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

This structure separates candidate imagery from accepted training data. COCO is treated as the human-reviewed source of truth, while YOLO labels are generated later as export artifacts for model training.

## M.1.1 Pipeline Rationale And System Overview

Disposable vape detection creates a data-engineering problem before it creates a model problem. Vapes are small, visually diverse and easily confused with elongated distractors such as pens, highlighters, batteries, lighters and cigarette litter. These issues are amplified in UAV-style imagery, where objects may occupy a small image area, appear at top-down viewpoints, or be partially occluded by outdoor clutter.

The proposed solution is a source-aware dataset construction pipeline. Real images provide target-domain evidence, external vape data expands object diversity, synthetic composites provide controlled UAV-style augmentation, and hard negatives explicitly represent likely false positives. This follows the broader object-detection practice of combining curated positives, negative examples, augmentation and format-consistent labels, while keeping generated data separate from real human-reviewed annotations.

UAVape implements this method as a dataset engine. The frontend supports image review, synthetic data creation, metadata editing, SAM2-assisted annotation, annotated-image inspection and audit/export actions. The backend manages image state, metadata records, COCO annotations, synthetic review decisions, and conversion into YOLO-ready folders. This makes the dataset construction process repeatable, inspectable and easier to validate.

## M.1.2 Data Acquisition And Source Strategy

The first dataset requirement was visual coverage. A single source was unlikely to capture the variation in vape colour, brand, shape, condition, background and scale needed for a robust detector. UAVape therefore used a multi-source acquisition strategy: web-scraped images, manually captured field photographs, staged ground scenes, external vape datasets and video-derived frames where available.

This strategy responds to the dataset gap identified in the literature: public litter datasets are often useful but not vape-specific, while vape datasets are rarely UAV-oriented. Real and staged images were therefore used to anchor the dataset in the target object class, while external datasets were treated as auxiliary sources for broader vape appearance diversity.

**Figure M.2. Vape Data Sources**

Suggested figure layout:

| Source type | Example figure content | Purpose |
| --- | --- | --- |
| Web-scraped vape images | Browser/query collection examples | Broad object and background diversity. |
| Field photographs | Real discarded vape examples | Target-domain evidence. |
| Staged ground scenes | Vapes placed on pavement/grass/curb | Controlled viewpoint and surface coverage. |
| External vape datasets | Imported COCO/YOLO examples | Additional vape shape and colour diversity. |
| Hard negatives | Pens, highlighters, batteries, lighters | False-positive suppression. |

Attempts were made to collect drone imagery directly, but practical and legal constraints limited UAV capture in urban locations. This limitation motivated the use of UAV-style synthetic augmentation and is discussed again in the limitations section.

## M.1.3 Synthetic Copy-Paste Augmentation

Real UAV-like vape imagery was difficult to collect at sufficient scale. Synthetic data was therefore used as offline copy-paste augmentation, not as a replacement for real data. This approach creates additional labelled training samples by compositing vape foregrounds onto realistic backgrounds, while retaining explicit source labels so synthetic data can be tested through ablation rather than silently merged into the real dataset.

The implemented pipeline used transparent vape cutouts and real empty background images. Cutouts were cleaned, transformed by scale, rotation, blur, noise, colour jitter, hue shift, shadow and perspective warp, then pasted onto uploaded or UAVVaste-derived background frames. YOLO labels were generated automatically from the pasted object location. Generated samples entered a review queue and only promoted samples were allowed into the synthetic YOLO training pool.

**Figure M.3. Synthetic Copy-Paste Augmentation Pipeline**

```mermaid
flowchart LR
  A["Vape cutouts"] --> C["Clean and trim foregrounds"]
  B["Real empty backgrounds"] --> D["Select background source"]
  C --> E["Apply controlled transforms"]
  D --> F["Paste object onto background"]
  E --> F
  F --> G["Auto-generate YOLO label"]
  G --> H["Review synthetic image"]
  H --> I["Promote to synthetic YOLO pool"]
  H --> J["Reject and log"]
```

**Figure M.4. Synthetic Generation Controls And Outputs**

Suggested figure content:

- screenshot of cutout library;
- screenshot of generation controls;
- side-by-side examples of generated images at close, medium and UAV-style scale;
- one example showing the corresponding YOLO box.

Synthetic data remained secondary to real and controlled imagery. Its value is evaluated later through model ablation, comparing training with and without promoted synthetic samples on a real held-out test set.

## M.1.4 Curation And Hard-Negative Construction

Raw collection produces noisy candidate data. Images may be irrelevant, duplicated, too low quality, or visually unsuitable for the target task. UAVape therefore separates image acquisition from curation: images first enter staging/review, then are explicitly approved as positive, negative, hard negative or rejected.

Hard negatives were included because vape detection is vulnerable to visually similar non-vape objects. Pens, highlighters, batteries, lighters, cables, cigarette litter and small plastic objects can share shape, colour or scale with disposable vapes. Including these examples as negative or empty-label YOLO images provides a mechanism for reducing false positives during training.

**Figure M.5. Curation And Hard-Negative Examples**

Suggested figure layout:

| Category | Example | Training role |
| --- | --- | --- |
| Positive | discarded vape on pavement | Learns target object. |
| Negative | clean background with no object | Learns absence of target. |
| Hard negative | highlighter, pen, battery, lighter | Learns not to over-detect vape-like distractors. |
| Rejected | irrelevant/poor-quality image | Excluded from dataset. |

## M.1.5 Metadata Labelling

Object-detection metrics alone do not explain why a model fails. A single recall value cannot show whether errors are caused by surface, lighting, scale, occlusion, blur or background clutter. UAVape therefore adds a failure-mode metadata layer so later evaluation can be stratified by image condition.

Metadata was recorded for each curated image using controlled option lists. OpenAI `gpt-4o-mini` vision was used to suggest draft values, but suggestions were treated as human-reviewed metadata rather than ground truth. Low-confidence fields were set to `unknown`, and final human metadata was logged against the AI suggestion for later analysis.

**Table M.1. UAVape Metadata Schema**

| Field | Options | Purpose |
| --- | --- | --- |
| `surface` | grass, pavement, gravel, leaves, soil, curb, indoor, unknown | Tests whether surface affects detection. |
| `lighting` | configured metadata option list | Tests low-light, daylight and shadow effects. |
| `background_clutter` | low, medium, high, unknown | Tests clutter-driven false positives and misses. |
| `condition` | intact, crushed, dirty, wet, partial, unknown | Tests damaged or degraded vape appearance. |
| `viewpoint` | configured metadata option list | Tests top-down, oblique and close-view variation. |
| `occlusion` | configured metadata option list | Tests partial visibility. |
| `motion_blur` | none, low, medium, high, unknown | Tests blur from camera/object motion. |
| `scale_band` | small, medium, large, unknown | Tests small-object failure modes. |

**Figure M.6. Metadata Examples Across Image Conditions**

Suggested figure content:

- pavement/daylight/low clutter;
- grass/partial occlusion;
- small-scale UAV-style object;
- hard-negative distractor with similar metadata context.

## M.1.6 COCO Annotation

The second labelling layer is object annotation. UAVape uses COCO as the master annotation format because it can store bounding boxes and segmentation polygons while remaining compatible with downstream conversion. YOLO labels are not edited directly; they are generated from accepted COCO annotations during export.

SAM2 was used as an annotation assistant. A user click generates a mask proposal, which can be accepted, rejected, refined with additional clicks, or manually adjusted through polygon control points. GroundingDINO plus SAM2 can also generate draft proposals, but these remain suggestions until manually accepted. This keeps foundation-model assistance human-in-the-loop and prevents automatic writes to the COCO source of truth.

**Figure M.7. Annotation Workflow**

```mermaid
flowchart LR
  A["Curated positive image"] --> B["SAM2 / DINO+SAM2 proposal"]
  B --> C["Human review"]
  C --> D["Reject or clear proposal"]
  C --> E["Refine polygon / bbox"]
  E --> F["Accept annotation"]
  F --> G["COCO master"]
  G --> H["YOLO export"]
```

This annotation design balances efficiency with auditability. SAM2 reduces manual mask drawing time, while human acceptance ensures that only reviewed annotations enter the dataset.

## M.1.7 Audit And YOLO Export

The final dataset-construction stage converts human-reviewed data into model-ready files. Before export, UAVape runs annotation and duplicate checks to identify invalid boxes, category errors, missing labels and duplicated images. These checks are report-only where appropriate, so potentially risky dataset changes are not made silently.

Accepted COCO annotations are then exported into YOLO format. The real YOLO export contains only human-reviewed real annotations, while the optional mixed YOLO pool adds promoted synthetic samples in a separate export path. Manifest and dataset report generation provide traceability for source type, label status, metadata and export state.

**Figure M.8. COCO-To-YOLO Export Path**

```mermaid
flowchart LR
  A["COCO master"] --> B["Annotation audit"]
  B --> C["Duplicate audit"]
  C --> D["Real YOLO export"]
  E["Promoted synthetic labels"] --> F["Mixed YOLO pool"]
  D --> F
  D --> G["Manifest and dataset report"]
  F --> G
```

This export structure preserves a clean distinction between real human-reviewed annotations and synthetic augmentation. It also supports later model experiments comparing real-only, external, synthetic and hard-negative training variants without changing the underlying COCO source of truth.

## Figure Checklist

| Figure/table | Purpose | Source material |
| --- | --- | --- |
| Figure M.1 Dataset construction pipeline | Show complete method architecture. | Mermaid flowchart above. |
| Figure M.2 Vape data sources | Show multi-source acquisition. | Web, field, staged, external, hard-negative examples. |
| Figure M.3 Synthetic pipeline | Explain copy-paste augmentation. | Mermaid flowchart above. |
| Figure M.4 Synthetic controls and outputs | Show implementation evidence. | UAVape Synthetic tab screenshots. |
| Figure M.5 Curation categories | Show positives/negatives/hard negatives/rejected. | Review tab screenshots. |
| Table M.1 Metadata schema | Define failure-mode labels. | `config/settings.yaml` and metadata UI. |
| Figure M.6 Metadata examples | Show labelled conditions. | Annotated metadata examples. |
| Figure M.7 Annotation workflow | Explain SAM2/human-in-loop annotation. | Mermaid flowchart above. |
| Figure M.8 COCO-to-YOLO export path | Explain export/audit logic. | Mermaid flowchart above and Audit/Export UI. |

## Notes For Later Tightening

- Replace "configured metadata option list" with the exact option lists once the final metadata schema is frozen.
- Insert final dataset counts after annotation is complete.
- Mention drone legal constraints briefly here, then discuss fully in limitations.
- Keep synthetic data framed as train-time augmentation and evaluate its value later through ablation.
- Do not claim UAV deployment. Claim UAV-oriented or UAV-style dataset construction unless real drone validation is completed.
