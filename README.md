# UAVape Dataset Construction Engine

A React/FastAPI application and Python data pipeline I built for my MEng dissertation on detecting disposable vape litter. The engine supported the construction of a **1,204-image real dataset with 2,040 bounding boxes**, followed by detector benchmarking, training-data ablations and a held-out evaluation.

The work spans dataset engineering, human-reviewed annotation, computer vision experiments and a cleaner-facing workflow prototype. This repository contains the dataset-engine source and early experiment utilities. The completed research evidence and the cleanup application have their own repositories:

| Repository | What to inspect |
|---|---|
| **This repository** | Collection, curation, annotation, metadata, audit and export code |
| [UAVape research and model evidence](https://github.com/za522/UAVape) | Dissertation sources, recovered notebook, selected model artifacts and final results |
| [Cleaner Workflow UI](https://github.com/za522/Cleaner-Workflow-UI) | Supervisor and cleaner tasking prototype |

## What I built

- **Image intake and curation:** manual imports and web collection, image validation, source tracking, exact/perceptual duplicate checks, and positive/negative/hard-negative review queues.
- **Annotation tooling:** React canvas and FastAPI services for manual and SAM2-assisted annotation, plus GroundingDINO/SAM2 draft proposals. Proposals remain separate from accepted COCO annotations until human review.
- **Metadata workflows:** single-image and batch editing, coverage checks and optional vision-language-model suggestions for failure-mode context.
- **Synthetic-data workflow:** foreground/background composition, review and promotion, with synthetic provenance kept separate from the real COCO source of truth.
- **Dataset integrity and export:** COCO annotations, audits, manifests and YOLO-compatible exports, with experiment assembly separated from the annotation interface.
- **Detector research:** a 16-configuration benchmark across YOLOv8, YOLO11 and YOLO26, then eight training-source recipes using real, scraped and synthetic data. Final results are linked below; the scripts in this source snapshot include earlier single-class experiments and are not a complete reproduction of the final two-class study.

## Completed research results

The final real-data freeze contains **1,328 vape boxes and 712 lighter boxes**. Lighters serve as a confuser class. Train/validation/test contain **837 / 183 / 184 images**, respectively. The split audit found no shared recorded group keys; this does not establish independence across every device, location or near-duplicate.

A **2,905-image scraped source pool** was collected. The source ablation used a curated 355-image scraped subset and 355 promoted synthetic images from 400 generated candidates, added to training only. These source-pool counts are separate from the 1,204 real images.

The selected configuration was **YOLO26s at 1280 pixels**, full-frame. Its combined recipe used 837 real training images + 355 scraped + 355 synthetic images.

| Evaluation | Images | Vape AP50 | Vape AP50–95 |
|---|---:|---:|---:|
| Validation, used for selection | 183 | 0.922 | 0.737 |
| Held-out test | 184 | **0.882** | **0.685** |

AP is an object-detection metric, not classification accuracy. Adding scraped or synthetic data individually produced mixed results; the combined recipe improved validation vape AP50–95 from 0.707 to 0.737 relative to the real-only baseline. These are results from one study, not a claim of statistical significance or general UAV performance.

Sources: [dataset audit and split tables](https://github.com/za522/UAVape/blob/main/research_notes/UAVAPE_CURRENT_DATASET_AUDIT.md), [source recipes and final evaluation](https://github.com/za522/UAVape/blob/main/research_notes/UAVAPE_V4_DATA_ABLATION_RESULTS.md), and [dissertation results](https://github.com/za522/UAVape/blob/main/report/overleaf_draft_review/Sections/6_evaluation_results.tex).

## Workflow and architecture

```text
Collect / import → validate and deduplicate → review and curate
  → annotate and review metadata → COCO audit → YOLO export
  → freeze real-data splits → detector benchmark → source ablations
  → held-out evaluation → cleanup workflow prototype
```

| Location | Responsibility |
|---|---|
| `frontend/` | React interface for collection, review, annotation and audit/export |
| `backend/` | FastAPI routes and dataset/model-assistant services |
| `src/`, `scripts/` | Python ingestion, processing, annotation, audit and export utilities |
| `config/` | Collection queries, metadata schema and model-assistant settings |
| `experiments/ml/` | Earlier assembly, split, training and evaluation utilities |
| `docs/` | Methodology, design decisions and implementation records |

## Run the dataset engine locally

```bash
git clone https://github.com/za522/uavape-dataset-engine.git
cd uavape-dataset-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd uavape-dataset-engine/frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/`. Model-assisted features require separately installed model environments/checkpoints; see [AI proposal setup](docs/AI_DRAFT_PROPOSALS.md). Optional VLM metadata suggestions use `OPENAI_API_KEY`; manual workflows remain available without it. Dataset files are shared separately: see [DATASET_ACCESS.md](DATASET_ACCESS.md).

This is a research source snapshot, not a self-contained training bundle. A clone alone does not restore the final data freeze, every experiment output or the selected combined-model checkpoint. [ML experiment notes](experiments/ml/README.md) explain the boundary between retained utilities and completed research.

## Scope and limitations

Real images were collected with an iPhone as a controlled low-altitude proxy. The study did not demonstrate drone-flight collection, edge-device deployment or field generalisation across new cameras/sites. The separate cleanup UI implements a clickable evidence/map/task/status workflow with example data; it is not a live UAV-to-municipal dispatch system. It was evaluated through stakeholder walkthroughs, not measured cleanup-efficiency gains.

[START_HERE.md](START_HERE.md) provides the documentation map. [PROJECT_STATUS.md](PROJECT_STATUS.md) distinguishes the completed study from the preserved earlier implementation log. [CHANGELOG.md](CHANGELOG.md) records development stages.

## Research and media rights

MEng dissertation project. Image copyright remains with the original sources. This repository does not grant rights to redistribute third-party images; check source permissions before reuse.
