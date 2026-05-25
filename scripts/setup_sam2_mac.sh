#!/usr/bin/env bash
set -e

echo "============================================================"
echo "SAM 2 Environment Setup (macOS / Apple Silicon)"
echo "============================================================"

OS=$(uname -s)
ARCH=$(uname -m)
if [ "$OS" != "Darwin" ]; then
    echo "⚠️  This script is intended for macOS."
fi
if [ "$ARCH" != "arm64" ]; then
    echo "⚠️  Expected arm64 architecture, got $ARCH. Proceeding anyway."
fi

# Directory setup
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
EXTERNAL_DIR="$PROJECT_ROOT/../external"
SAM2_ENV="$EXTERNAL_DIR/sam2_venv"

mkdir -p "$EXTERNAL_DIR"

# Check Python 3.12
PYTHON_CMD=""
if command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
elif command -v python3 &> /dev/null; then
    PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    PY_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
    PY_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")
    if [ "$PY_MAJOR" -ge 3 ] && [ "$PY_MINOR" -ge 11 ]; then
        PYTHON_CMD="python3"
    else
        echo "❌ Python 3.11+ is required. Found Python $PY_VER."
        exit 1
    fi
else
    echo "❌ Python 3 not found."
    exit 1
fi

echo "Using Python: $PYTHON_CMD ($(${PYTHON_CMD} --version))"
echo "Architecture: $ARCH"

# Create venv (NOT conda — avoids Rosetta/x86_64 issue)
if [ -d "$SAM2_ENV" ]; then
    echo "Environment already exists at $SAM2_ENV"
    echo "To recreate, delete it first: rm -rf $SAM2_ENV"
else
    echo "Creating arm64 venv at $SAM2_ENV ..."
    $PYTHON_CMD -m venv "$SAM2_ENV"
fi

# Activate
source "$SAM2_ENV/bin/activate"

# Upgrade pip
echo "Upgrading pip/setuptools/wheel..."
pip install -U pip setuptools wheel

# Install PyTorch (Apple Silicon native)
echo "Installing PyTorch for Apple Silicon..."
pip install --no-cache-dir torch torchvision torchaudio

# Verify torch version
TORCH_VER=$(python -c "import torch; print(torch.__version__)")
MPS_AVAIL=$(python -c "import torch; print(torch.backends.mps.is_available())")
echo "Torch version: $TORCH_VER"
echo "MPS available: $MPS_AVAIL"

# Install SAM 2 from official repo
echo "Installing SAM 2 from facebookresearch/sam2..."
pip install git+https://github.com/facebookresearch/sam2.git

# Install additional dependencies for the wrapper
pip install Pillow opencv-python-headless

echo ""
echo "============================================================"
echo "SAM 2 Installation complete!"
echo ""
echo "Environment: $SAM2_ENV"
echo "Torch:       $TORCH_VER"
echo "MPS:         $MPS_AVAIL"
echo ""
echo "Verify with:"
echo "  $SAM2_ENV/bin/python scripts/check_sam2_setup.py"
echo ""
echo "Smoke test:"
echo "  $SAM2_ENV/bin/python scripts/smoke_test_sam2.py"
echo "============================================================"
