#!/usr/bin/env python3
"""SAM 2 environment diagnostic check script.

Run with the SAM 2 isolated venv:
    ../external/sam2_venv/bin/python scripts/check_sam2_setup.py
"""
import os
import sys
import platform


def main():
    print("=" * 60)
    print("SAM 2 Environment Diagnostic Check")
    print("=" * 60)

    # 1. Python info
    print(f"\nPython executable : {sys.executable}")
    print(f"Python version    : {sys.version}")
    print(f"Platform          : {platform.platform()}")
    print(f"Architecture      : {platform.machine()}")

    errors = []

    # 2. Check architecture
    if platform.machine() != "arm64":
        errors.append(f"⚠️  Expected arm64, got {platform.machine()} (may be Rosetta)")

    # 3. Check torch
    try:
        import torch
        print(f"\nPyTorch version   : {torch.__version__}")
        mps_available = getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available()
        cuda_available = torch.cuda.is_available()
        print(f"CUDA available    : {cuda_available}")
        print(f"MPS available     : {mps_available}")

        if not mps_available and not cuda_available:
            errors.append("⚠️  Neither MPS nor CUDA is available. SAM 2 will run on CPU (slow).")
    except ImportError as e:
        errors.append(f"❌ PyTorch not installed: {e}")

    # 4. Check torchvision
    try:
        import torchvision
        print(f"TorchVision       : {torchvision.__version__}")
    except ImportError as e:
        errors.append(f"❌ TorchVision not installed: {e}")

    # 5. Check SAM 2
    try:
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        print(f"\nSAM2ImagePredictor: ✅ importable")
    except ImportError as e:
        errors.append(f"❌ Cannot import SAM2ImagePredictor: {e}")

    # 6. Check config
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    settings_path = os.path.join(project_root, "config", "settings.yaml")
    try:
        import yaml
        with open(settings_path, "r") as f:
            settings = yaml.safe_load(f)
        sam_assist = settings.get("sam_assist", {})
        print(f"\nConfig loaded     : ✅")
        print(f"  enabled         : {sam_assist.get('enabled', False)}")
        print(f"  backend         : {sam_assist.get('backend', 'N/A')}")
        print(f"  device          : {sam_assist.get('device', 'N/A')}")
        print(f"  model_size      : {sam_assist.get('model_size', 'N/A')}")
        print(f"  checkpoint_path : {sam_assist.get('checkpoint_path', 'N/A')}")
    except Exception as e:
        errors.append(f"⚠️  Could not load settings.yaml: {e}")

    # 7. Try loading the model (dry run)
    try:
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        checkpoint = sam_assist.get("checkpoint_path", "facebook/sam2.1-hiera-tiny")
        device = sam_assist.get("device", "mps")
        if device == "mps" and not mps_available:
            device = "cpu"
        elif device == "cuda" and not cuda_available:
            device = "cpu"
        print(f"\nAttempting to load model: {checkpoint} on {device}")
        predictor = SAM2ImagePredictor.from_pretrained(checkpoint, device=device)
        print("Model loaded      : ✅")
    except Exception as e:
        errors.append(f"⚠️  Model load failed (may need first download): {e}")

    # Summary
    print("\n" + "=" * 60)
    if errors:
        print("Issues found:")
        for err in errors:
            print(f"  {err}")
    else:
        print("✅ All checks passed! SAM 2 is ready.")
    print("=" * 60)


if __name__ == "__main__":
    main()
