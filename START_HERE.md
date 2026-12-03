# Start Here: UAVape

UAVape is a React/FastAPI dataset engine and ML experiment workspace for disposable vape litter detection. It supports real-image collection, review, metadata enrichment, SAM2/GroundingDINO-assisted annotation, synthetic data generation, YOLO export, and detector evaluation.

This repository is meant to share the **code, methodology, configuration, and documentation**. Most image datasets, generated samples, model weights, and experiment outputs are local artifacts and should not be pushed to GitHub by default.

The completed study used 1,204 real images and two classes (vape/lighter), followed by model selection, source ablations and held-out evaluation. [UAVape](https://github.com/za522/UAVape) holds the final research evidence; [Cleaner-Workflow-UI](https://github.com/za522/Cleaner-Workflow-UI) holds the separate workflow prototype. Earlier planning documents in this snapshot are historical and should not override the final results linked from the README.

## Recommended Reading Order

For a new collaborator or a coding assistant, read these first:

1. `README.md` - project purpose, current app workflow, setup.
2. `DATASET_ACCESS.md` - dataset bundle link and restore instructions.
3. `PROJECT_STATUS.md` - current implementation state and active caveats.
4. `docs/DOC_INDEX.md` - map of the documentation.
5. `docs/UI_PRODUCT_SPEC.md` - app workflow and intended UX.
6. `docs/AI_DRAFT_PROPOSALS.md` - GroundingDINO + SAM2 draft annotation workflow.
7. `docs/SYNTHETIC_DATA_METHOD_AND_VALIDATION.md` - synthetic data method, risks, and rationale.
8. `docs/DETECTION_METHODOLOGY_FLOW.md` - ML detection methodology and experiment plan.
9. `experiments/ml/README.md` - training/evaluation scripts and experiment layout.

## Current App Entrypoints

Backend:

```bash
source .venv/bin/activate
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open the app at:

```text
http://127.0.0.1:5173/
```

Optional AI metadata enrichment uses `OPENAI_API_KEY`. If it is not set, annotation and dataset workflows still work; only OpenAI vision metadata suggestions are disabled.

## Main Workflows

```text
Collect
  -> scrape/import/review real images
  -> generate/review/promote synthetic images

Annotate
  -> manual boxes/masks
  -> SAM2 click-assist mode
  -> AI mode: GroundingDINO boxes + SAM2 draft masks
  -> COCO is updated only after human accept/save

Audit / Export
  -> validate COCO annotations
  -> export real YOLO pool
  -> optionally build real + promoted synthetic YOLO pool

Experiments
  -> assemble datasets (retained single-class utilities predate the final two-class study)
  -> train YOLO variants
  -> evaluate precision, recall, mAP, and failure modes
```

## Code Map

- `backend/` - FastAPI API, annotation services, metadata suggestions, synthetic service, model session services.
- `frontend/` - React UI for collect/review/annotate/audit/export.
- `scripts/` - dataset utilities, annotation helpers, DINO/SAM2 worker scripts, export tools.
- `config/settings.yaml` - dataset options, paths, DINO/SAM2 settings.
- `docs/` - project, dissertation, synthetic data, AI annotation, and detection methodology docs.
- `experiments/ml/` - YOLO conversion, assembly, training, evaluation, notebooks, and ignored results.
- `external_datasets/` - local external dataset notes and ignored dataset folders.
- `data/` - local working data. Most contents are intentionally ignored.

## What To Push To GitHub

Push:

- app code: `backend/`, `frontend/`, `scripts/`, `src/`
- configs: `config/`
- docs: `README.md`, `START_HERE.md`, `DATASET_ACCESS.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `docs/`
- ML methodology code: `experiments/ml/scripts/`, `experiments/ml/configs/`, `experiments/ml/notebooks/`
- lightweight schema/state files only when appropriate, such as `data/annotations/coco_master.json`

Avoid pushing by default:

- scraped/downloaded images
- synthetic generated images and promoted pools
- external datasets
- model weights/checkpoints
- experiment result folders
- API keys or `.env` files
- OpenAI metadata suggestion logs if sharing publicly

For a private collaborator, data can be shared separately with a drive link or archive. For a public repository, keep the repo as code + documentation + reproducible scripts.

## Good First Prompt For A Coding Assistant

```text
Read START_HERE.md, PROJECT_STATUS.md, docs/DOC_INDEX.md, docs/DETECTION_METHODOLOGY_FLOW.md, and experiments/ml/README.md. Then summarize the current UAVape app workflow, what data is expected locally, and what the next safe implementation step should be.
```
