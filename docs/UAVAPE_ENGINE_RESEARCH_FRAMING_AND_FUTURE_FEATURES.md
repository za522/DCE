# UAVape Engine: Research Framing and Future Features

This note captures the wider framing of UAVape as a dataset construction engine, not only as a web application. It records how the system enables richer machine-learning experiments for disposable vape litter detection and how future features could extend the workflow.

## Core Framing

UAVape is a dataset construction engine for disposable vape litter detection. Its contribution is not only that it produces images and labels, but that it operationalises a full dataset-building workflow: acquiring candidate data, curating positives and hard negatives, enriching metadata, accelerating annotation, generating synthetic samples, exporting controlled YOLO pools and supporting downstream ablation studies.

This matters because disposable vape detection is not simply a standard object-detection task. The target object is small, visually diverse and easily confused with other litter or elongated objects. UAV-style detection adds further difficulty through top-down or oblique views, small object scale, motion blur, clutter and varied surfaces. A dataset engine is therefore useful because it lets the researcher deliberately construct and test these conditions rather than training on an opaque image folder.

## What The Engine Enables In Image Detection

| Capability | What it enables scientifically |
|---|---|
| Real image upload and review | Construction of target-domain data from staged or field-like captures. |
| Web scraping | Broader appearance diversity across vape brands, colours, shapes and form factors. |
| Hard-negative curation | Direct testing of false-positive resistance against visually similar non-vape objects. |
| SAM2-assisted annotation | Faster creation of accepted segmentation/box labels for small objects. |
| AI-assisted metadata | Structured failure-mode analysis by surface, lighting, clutter, viewpoint, occlusion, blur and scale. |
| Synthetic data generation | Controlled augmentation for UAV-like viewpoint, background and scale variation. |
| Audit/export tooling | Conversion from COCO source of truth into controlled YOLO training pools. |
| Batch-level accounting | Reproducible experiment construction with clear train/validation/test composition. |

The engine therefore enables more than model training. It enables controlled dataset construction, dataset accounting, ablation design, failure-mode evaluation and practical iteration between data quality and model behaviour.

## Ablation Studies As A Research Contribution

Ablation studies are research-grade methodology. They are not automatically state of the art, but they are a standard way to make machine-learning claims defensible. Instead of only reporting that a model performed well, an ablation asks what changed and why.

In this project, ablations test whether each dataset-construction feature matters:

| Dataset intervention | Research question |
|---|---|
| Real positives | Can the detector localise disposable vapes in target-domain imagery? |
| Hard negatives | Does exposing the model to confusing non-vapes reduce false positives? |
| Scraped positives | Does broader vape appearance diversity improve generalisation despite domain mismatch? |
| Synthetic positives | Does UAVape-generated augmentation improve scale/viewpoint robustness? |
| Combined pool | Does progressive dataset enrichment produce the strongest detector? |

This makes the machine-learning component a test of the dataset engine itself. If hard negatives reduce false positives, metadata reveals failure modes, or synthetic samples improve small-object recall, then UAVape has supported more nuanced model development than a simple annotation tool.

## Test Set Framing

The held-out test set contains both positive images and hard-negative images.

| Test subset | Purpose |
|---|---|
| Positive test images | Measures whether the model detects real vapes. |
| Hard-negative test images | Measures whether the model falsely predicts vapes on visually similar non-vape objects. |

This mirrors real deployment more closely than a positive-only test. In real UAV or low-altitude litter imagery, most objects in the scene are not vapes, and many may resemble vapes. Hard-negative test images therefore provide a direct measure of false-positive resistance.

The first positive-only baseline is useful as a pipeline and localisation baseline, but the richer final evaluation uses the fixed mixed real test set. This allows the study to ask both: can the model find vapes, and can it avoid hallucinating vapes on similar litter?

## Report-Writing Style

The report should explain each design choice using a what-why-how structure.

| Layer | Example |
|---|---|
| What | The held-out test set contains positive and hard-negative images. |
| Why | Real-world litter detection requires both finding vapes and rejecting visually similar non-vapes. |
| How | Positive test images measure localisation; hard-negative test images measure false-positive resistance using the same fixed evaluation set across ablations. |

This explanatory framing is stronger than only stating the experimental setup. It makes the method defensible to readers who may not already understand object-detection evaluation.

## Future Feature Ideas

### Voice-Assisted Metadata Editing

A future version of UAVape could support press-and-hold voice metadata editing. The user would hold a hotkey, speak a correction such as "surface pavement, clutter low, viewpoint top down", release the key, and the system would transcribe the command and update the metadata fields.

This could reduce manual clicking during review and annotation, especially when reviewing large batches. An open-source speech-to-text system such as Whisper could support this without relying entirely on a proprietary service.

### Google Drive / Colab Export Integration

UAVape could export YOLO pools directly into a Google Drive-compatible experiment folder. This would reduce the manual step of zipping local folders, uploading them to Drive and mapping paths in Colab.

Potential workflow:

1. User selects export pools in UAVape.
2. UAVape creates `positive_train`, `hard_negative_train`, `test`, `scraped`, and `synthetic` packages.
3. The system writes a manifest and experiment config.
4. The user opens a Colab notebook that reads the exported Drive folder directly.

This would make the transition from dataset construction to model training more reproducible.

### Experiment Builder

A future experiment builder could allow the user to define ablations inside the app:

| Control | Example |
|---|---|
| Training sources | real, hard negatives, scraped, synthetic |
| Test set | fixed real held-out test |
| Model | YOLOv10n, YOLOv10s, YOLO11n |
| Image size | 640, 960 |
| Outputs | metrics table, PR curves, failure-mode heatmap |

The output would be a Colab-ready or local-training-ready experiment package.

## Wider Project Claim

The wider claim is that UAVape enables controlled dataset construction for a difficult and underrepresented hazardous micro-e-waste class. The system turns dataset decisions into testable machine-learning experiments: hard negatives can be measured through false-positive reduction, scraped data through appearance generalisation, synthetic data through scale/viewpoint robustness and metadata through structured failure-mode analysis.

