#!/usr/bin/env bash
set -e

echo "============================================================"
echo "SAM 3 Official External Setup Script"
echo "============================================================"

# 1. OS & Hardware Detection
OS=$(uname -s)
echo "Operating System: $OS"

if [ "$OS" = "Darwin" ]; then
    echo "⚠️ macOS detected."
    echo "The official SAM 3 README strictly requires PyTorch with CUDA 12.6+."
    echo "macOS does not support CUDA (it uses Apple Silicon MPS or Intel CPU)."
    echo "To avoid faking success and breaking the UAVape pipeline, this installation"
    echo "is ABORTED."
    echo ""
    echo "Please run SAM 3 on a dedicated Linux/CUDA machine or cloud GPU (e.g. Colab),"
    echo "generate the proposals there, and copy the sam3_proposals.json to this machine."
    exit 0
fi

# Check for nvidia-smi
if ! command -v nvidia-smi &> /dev/null; then
    echo "⚠️ No NVIDIA GPU / nvidia-smi detected."
    echo "SAM 3 requires a CUDA-compatible GPU."
    echo "Installation ABORTED."
    exit 0
fi

echo "NVIDIA GPU detected. Proceeding with SAM 3 environment setup..."

# Directory setup
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
EXTERNAL_DIR="$PROJECT_ROOT/../external"
SAM3_REPO="$EXTERNAL_DIR/sam3"
SAM3_ENV="$EXTERNAL_DIR/sam3_env"

mkdir -p "$EXTERNAL_DIR"

# Clone if not exists
if [ ! -d "$SAM3_REPO" ]; then
    echo "Cloning official SAM 3 repo..."
    git clone https://github.com/facebookresearch/sam3.git "$SAM3_REPO"
else
    echo "SAM 3 repo already exists at $SAM3_REPO"
fi

# Environment setup
if command -v conda &> /dev/null; then
    echo "Using Conda to create environment in $SAM3_ENV (Python 3.12)..."
    conda create -y --prefix "$SAM3_ENV" python=3.12
    # Conda activation inside script requires special handling
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$SAM3_ENV"
else
    echo "Conda not found. Using python3 -m venv to create environment in $SAM3_ENV..."
    python3 -m venv "$SAM3_ENV"
    source "$SAM3_ENV/bin/activate"
fi

# Install PyTorch
echo "Installing PyTorch 2.10.0+ cu128 as per SAM 3 README..."
pip install torch==2.10.0 torchvision --index-url https://download.pytorch.org/whl/cu128

# Install SAM 3
echo "Installing SAM 3 in editable mode..."
cd "$SAM3_REPO"
pip install -e .

# Hugging Face Check
echo ""
echo "============================================================"
echo "Installation complete!"
echo "Please ensure you have authenticated with Hugging Face to access"
echo "the SAM 3 checkpoints. Run:"
echo "  huggingface-cli login"
echo ""
echo "Then, set repo_path: \"../external/sam3\" and enabled: true in settings.yaml."
echo "============================================================"
