# SAM 2 — Visual-Prompt Annotation Assistant

## Overview

SAM 3 was originally planned as a text-prompt open-vocabulary auto-labelling assistant for the UAVape dataset. However, access to the SAM 3 model checkpoints is currently gated on Hugging Face and requires explicit approval from Meta.

**SAM 2** was therefore adopted as a practical visual-prompt segmentation assistant. Unlike SAM 3, SAM 2 does not autonomously detect vapes from text. Instead, it reduces annotation effort by converting a user click (point) or rough bounding box into a clean segmentation mask.

### How SAM 2 fits into the UAVape pipeline

```
curated positive image
→ user clicks on vape OR draws rough box
→ SAM 2 generates mask
→ mask converts to polygon/segmentation + COCO bbox
→ user reviews overlay
→ Accept / Reject / Needs Edit
→ accepted annotation merges into coco_master.json
→ COCO converts bbox to YOLO
```

SAM 2 outputs are stored as **proposals** until explicitly approved.

## Setup (macOS / Apple Silicon)

### Prerequisites
- Python 3.11+ (arm64, not Rosetta)
- macOS with Apple Silicon (M1/M2/M3/M4)
- ~2GB disk space for model checkpoints

### Install

```bash
# From the project root:
bash scripts/setup_sam2_mac.sh
```

This creates an isolated venv at `../external/sam2_venv` using `python3 -m venv` (not conda, to avoid Rosetta/x86_64 issues). It installs:
- PyTorch (Apple Silicon native, with MPS support)
- `sam2` from `https://github.com/facebookresearch/sam2`
- OpenCV, Pillow

### Verify

```bash
../external/sam2_venv/bin/python scripts/check_sam2_setup.py
```

### Smoke Test

```bash
../external/sam2_venv/bin/python scripts/smoke_test_sam2.py --prompt-type point
../external/sam2_venv/bin/python scripts/smoke_test_sam2.py --prompt-type box
```

## Configuration

In `config/settings.yaml`:

```yaml
sam_assist:
  enabled: true
  backend: "sam2"
  device: "mps"
  model_size: "tiny"
  checkpoint_path: "facebook/sam2.1-hiera-tiny"
  output_dir: "data/annotations/sam_assist_proposals"
  prompt_modes:
    - point
    - box
  score_threshold: 0.5
  max_detections_per_image: 5
```

## Model

We use `facebook/sam2.1-hiera-tiny` — the smallest SAM 2.1 checkpoint:
- Apache 2.0 license (not gated)
- ~38M parameters
- Works well on Apple Silicon with MPS

Available sizes (for upgrading later):
| Model | HF ID | Parameters |
|-------|--------|------------|
| Tiny | `facebook/sam2.1-hiera-tiny` | ~38M |
| Small | `facebook/sam2.1-hiera-small` | ~46M |
| Base+ | `facebook/sam2.1-hiera-base-plus` | ~80M |
| Large | `facebook/sam2.1-hiera-large` | ~224M |

## Streamlit UI

The "🎯 SAM 2 Annotate" tab in the Curation Studio provides:
1. **Image selection** — picks from curated positive images
2. **Click prompt** — uses `streamlit-image-coordinates` for direct clicking
3. **Box prompt** — manual x1/y1/x2/y2 input
4. **SAM 2 execution** — runs via subprocess in the isolated venv
5. **Overlay preview** — mask (green) + bbox (red) overlay
6. **Accept/Reject/Edit** — accepted proposals merge into `coco_master.json`

## Architecture

SAM 2 runs in a completely isolated environment to avoid dependency conflicts:

```
Main UAVape .venv (Streamlit, scraper, COCO, YOLO)
    ↓ subprocess call
../external/sam2_venv (PyTorch, SAM 2, torchvision)
    ↓ JSON output
Main UAVape .venv reads proposals
```

Key files:
- `src/sam_assist.py` — wrapper module with subprocess bridge
- `scripts/_sam2_worker.py` — subprocess entry point
- `scripts/setup_sam2_mac.sh` — environment setup
- `scripts/check_sam2_setup.py` — diagnostic check
- `scripts/smoke_test_sam2.py` — smoke test

## SAM 3 Status

SAM 3 remains integrated but disabled (`sam3.enabled: false`). Once Hugging Face access is approved, SAM 3 can be enabled for text-prompt concept detection alongside SAM 2's visual-prompt annotation.

## TODO — Video Support

SAM 2 supports video prediction via `SAM2VideoPredictor`:
- Video frame prompt
- Propagate mask through video
- Produce `object_id` across frames
- Use for temporal consolidation dataset

This is planned for a future iteration. Image annotation is the current priority.
