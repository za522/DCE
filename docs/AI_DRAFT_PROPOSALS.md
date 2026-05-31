# GroundingDINO + SAM2 Draft Proposals

This document records the current AI-assisted proposal workflow in UAVape Dataset Engine. It is an annotation accelerator, not an automatic labelling system.

## Purpose

The draft proposal workflow helps a human annotator find possible disposable vape regions faster:

`curated positive image -> GroundingDINO text-prompt boxes -> SAM2 box-prompt masks -> human review -> manual accept -> COCO annotation`

GroundingDINO proposes candidate boxes from text prompts. SAM2 converts selected boxes into mask/polygon-style draft proposals. The UI displays these drafts for review, but the COCO master file changes only after a user accepts a draft.

## Safety Rules

- DINO and SAM2 outputs are drafts until accepted.
- Proposal generation must not write to `data/annotations/coco_master.json`.
- Accepting a draft on a positive image appends the annotation to COCO.
- Rejecting or clearing drafts changes only proposal state/logs, not COCO.
- Hard negatives and clean negatives stay unannotated for YOLO false-positive learning and evaluation.
- DINO can miss vapes and can propose false positives; its output is a review aid, not ground truth.

## Current Configuration

Configuration lives in `config/settings.yaml` under `ai_proposals`.

Current working settings:

```yaml
ai_proposals:
  enabled: true
  grounding_backend: "transformers"
  dino_python: "/Users/zainahmad/Documents/Codex/tools/groundingdino_hf_venv/bin/python"
  model: "IDEA-Research/grounding-dino-tiny"
  device: "cpu"
  box_threshold: 0.10
  text_threshold: 0.10
  min_score: 0.15
  max_boxes_per_image: 0
  positive_prompts:
    - "vape"
```

`max_boxes_per_image: 0` means no limit: every DINO box that passes `min_score` is sent to SAM2.

## Environments

GroundingDINO runs in an isolated Hugging Face Transformers environment:

```text
/Users/zainahmad/Documents/Codex/tools/groundingdino_hf_venv
```

Known stable package stack:

```text
numpy 1.26.4
torch 2.5.1
torchvision 0.20.1
transformers 4.47.1
```

SAM2 runs through the existing isolated worker environment:

```text
/Users/zainahmad/.gemini/antigravity/scratch/external/sam2_venv/bin/python
```

## UI Behaviour

In the Annotate tab:

- The AI Draft Proposals panel generates proposals for the selected curated positive image.
- Raw DINO boxes can be toggled on the image.
- Pink/grey boxes are raw GroundingDINO proposals.
- Blue masks/boxes are SAM2 draft proposals.
- The DINO details panel shows raw candidates, score thresholds, and which candidates became SAM2 drafts.
- Clear all drafts rejects current draft proposals for that image without changing COCO.
- Accept writes the selected positive-image draft into COCO.

Raw DINO boxes are intentionally displayed separately from SAM2 masks so debugging is easier. If DINO sees a box but no blue draft appears, check whether the score passed `min_score`, whether `max_boxes_per_image` limited it, whether SAM2 failed, or whether the backend is still running with stale settings.

## Backend Flow

Important files:

- `backend/services/ai_proposal_service.py`
- `scripts/run_groundingdino_boxes.py`
- `backend/main.py`
- `frontend/src/components/AiProposalPanel.jsx`
- `frontend/src/components/ImageCanvas.jsx`

The backend flow is:

1. The frontend calls `/api/ai-proposals/generate`.
2. FastAPI checks proposal config and selected image metadata.
3. `scripts/run_groundingdino_boxes.py` runs DINO once for the requested batch.
4. DINO returns raw candidates plus candidates passing `min_score`.
5. Each selected candidate is sent to SAM2 as a box prompt.
6. SAM2 draft proposal records are written to `data/annotations/grounded_sam2_proposals.jsonl`.
7. COCO remains unchanged until `/api/ai-proposals/{proposal_id}/accept`.

## Troubleshooting

After changing `config/settings.yaml`, restart the FastAPI backend. The live API should then report the current threshold values at:

```text
http://127.0.0.1:8000/api/ai-proposals/config
```

If an expected DINO box does not become a draft:

- Clear old drafts for the image.
- Regenerate proposals.
- Check the raw DINO details in the UI.
- Confirm `min_score` is currently `0.15`.
- Confirm `max_boxes_per_image` is `0` if all above-threshold boxes should be sent to SAM2.
- Restart FastAPI if the API is still reporting old settings.

## Validation Commands

Python compile:

```bash
PYTHONPYCACHEPREFIX=/private/tmp/uavape_pycache .venv/bin/python -m py_compile backend/services/ai_proposal_service.py scripts/run_groundingdino_boxes.py
```

Frontend build:

```bash
cd frontend
PATH=/Users/zainahmad/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$PATH npm run build
```
