# SAM 3 External Setup Guide

Because SAM 3 requires heavy dependencies and model checkpoints from Hugging Face, it is kept fully separated from the main UAVape Python environment. This ensures the dataset pipeline remains lightweight and stable.

We support two backends:
1. **Official Meta Backend**: Requires Linux and NVIDIA CUDA 12.6+.
2. **Hugging Face Transformers Backend**: Experimental support for macOS Apple Silicon (MPS).

## Prerequisites
- Hugging Face account with access granted to the SAM 3 repository.
- `huggingface-cli login` authenticated on your machine.

---

## Route A: Official Meta Backend (Linux / CUDA)

Use this route if you have an NVIDIA GPU.

### Installation
Run the automated setup script to create an isolated environment in `../external/sam3_env` and clone the official repo into `../external/sam3`.
```bash
bash scripts/setup_sam3_env.sh
```

### Configuration
Open `config/settings.yaml` and update the `sam3` section:
```yaml
sam3:
  enabled: true
  backend: "meta_official"
  repo_path: "../external/sam3"
  device: "cuda"
```

---

## Route B: Hugging Face Transformers Backend (macOS / MPS)

Use this route if you are on a Mac with Apple Silicon.

### Installation
Run the macOS-specific setup script. It will create an isolated environment at `../external/sam3_hf_venv` using `python3 -m venv`.
```bash
bash scripts/setup_sam3_mac.sh
```

### Configuration
Open `config/settings.yaml` and update the `sam3` section:
```yaml
sam3:
  enabled: true
  backend: "huggingface_transformers"
  repo_path: null
  device: "mps"
```

---

## Testing and Verification

Run the readiness checker from the main UAVape environment to ensure the backend is available:
```bash
../external/sam3_hf_venv/bin/python scripts/check_sam3_setup.py
```

If it reports success, run a minimal smoke test on a single image:
```bash
# For Route A:
python scripts/smoke_test_sam3.py

# For Route B:
../external/sam3_hf_venv/bin/python scripts/smoke_test_sam3.py --backend huggingface_transformers --device mps --limit 1
```

## Reviewing and Merging
Proposals are saved to `data/annotations/sam3_proposals/sam3_proposals.json`. Review them in the Streamlit UI and click "Accept" to manually merge them into `coco_master.json`.
