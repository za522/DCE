#!/usr/bin/env bash
set -e

echo "============================================================"
echo "SAM 3 Hugging Face Transformers Setup (macOS / Apple Silicon)"
echo "============================================================"

OS=$(uname -s)
if [ "$OS" != "Darwin" ]; then
    echo "⚠️ This script is intended for macOS. On Linux/CUDA, please use setup_sam3_env.sh instead."
fi

# Directory setup
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
EXTERNAL_DIR="$PROJECT_ROOT/../external"
SAM3_ENV="$EXTERNAL_DIR/sam3_hf_venv"

mkdir -p "$EXTERNAL_DIR"

# Environment setup
echo "Using python3 -m venv to create environment in $SAM3_ENV..."
python3 -m venv "$SAM3_ENV"
source "$SAM3_ENV/bin/activate"

# Install PyTorch
echo "Installing PyTorch (macOS native)..."
pip install "numpy<2" torch torchvision

# Install Hugging Face Transformers from GitHub
echo "Installing Hugging Face Transformers and dependencies..."
pip install git+https://github.com/huggingface/transformers.git

echo ""
echo "============================================================"
echo "Installation complete!"
echo "Please ensure you have authenticated with Hugging Face to access"
echo "the SAM 3 checkpoints. Run:"
echo "  huggingface-cli login"
echo ""
echo "Then, ensure config/settings.yaml has:"
echo "sam3:"
echo "  enabled: true"
echo "  backend: \"huggingface_transformers\""
echo "  device: \"mps\""
echo "============================================================"
