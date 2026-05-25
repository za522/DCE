#!/usr/bin/env python3
import sys
import os
import yaml
import platform

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.sam3_assist import check_sam3_available

def main():
    print("============================================================")
    print("SAM 3 Environment Readiness Report")
    print("============================================================")
    
    os_name = platform.system()
    print(f"OS: {os_name}")
    print(f"Python Executable: {sys.executable}")
    print(f"Python Version: {sys.version.split()[0]}")
    
    has_nvidia = False
    if os_name in ["Linux", "Windows"]:
        if os.system("command -v nvidia-smi > /dev/null 2>&1") == 0 or os.path.exists("C:\\Windows\\System32\\nvidia-smi.exe"):
            has_nvidia = True
            
    print(f"NVIDIA GPU / CUDA Driver Detected: {has_nvidia}")
    
    try:
        import torch
        print(f"PyTorch Import: SUCCESS")
        print(f"PyTorch Version: {torch.__version__}")
        print(f"CUDA Available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA Device: {torch.cuda.get_device_name(0)}")
        if getattr(torch.backends, 'mps', None):
            print(f"MPS Available (Mac): {torch.backends.mps.is_available()}")
    except ImportError:
        print("PyTorch Import: FAILED (Not installed in this environment)")
        
    try:
        import transformers
        print(f"Transformers Import: SUCCESS (Version: {transformers.__version__})")
    except ImportError:
        print("Transformers Import: FAILED")

    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = yaml.safe_load(f)
    except Exception as e:
        print(f"Error loading settings: {e}")
        return
        
    sam3_enabled = settings.get("sam3", {}).get("enabled", False)
    backend = settings.get("sam3", {}).get("backend", "meta_official")
    repo_path = settings.get("sam3", {}).get("repo_path")
    
    print(f"\nSAM 3 enabled in settings: {sam3_enabled}")
    print(f"Configured Backend: {backend}")
    print(f"SAM 3 repo_path: {repo_path}")
    
    if backend == "meta_official" and repo_path:
        abs_repo = os.path.abspath(os.path.join(PROJECT_ROOT, repo_path))
        print(f"Repo path exists: {os.path.exists(abs_repo)}")
        
    print("\nAttempting SAM 3 specific imports...")
    is_available, msg = check_sam3_available(settings)
    print(f"SAM 3 Imports: {'SUCCESS' if is_available else 'FAILED'}")
    print(f"Import Details: {msg}")
    
    if is_available:
        try:
            from src.sam3_assist import load_sam3_model
            print("Attempting to load SAM 3 model architecture...")
            load_sam3_model(settings)
            print("Model Load: SUCCESS")
        except Exception as e:
            print(f"Model Load: FAILED ({e})")
    
    hf_token = os.environ.get("HF_TOKEN")
    hf_cache = os.path.expanduser("~/.cache/huggingface/token")
    if hf_token:
        print("\nHugging Face Token: Found in environment (HF_TOKEN)")
    elif os.path.exists(hf_cache):
        print("\nHugging Face Token: Found in ~/.cache/huggingface/token")
    else:
        print("\nHugging Face Token: NOT FOUND")
        print("You may need to run `huggingface-cli login` to download checkpoints.")

    print("\n" + "-" * 50)
    print("STATUS SUMMARY:")
    if not is_available:
        print("SAM 3 unavailable (Imports failed or dependencies missing).")
        if os_name == "Darwin" and backend == "meta_official":
            print("Tip: The 'meta_official' backend does not support macOS. Try 'huggingface_transformers'.")
    else:
        print("SAM 3 appears ready for testing. Try running smoke_test_sam3.py")
    print("============================================================")

if __name__ == "__main__":
    main()
