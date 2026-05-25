#!/usr/bin/env python3
import os
import sys
import json
import yaml
import argparse

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.sam3_assist import check_sam3_available, run_sam3_image, proposal_to_coco_annotation

def main():
    parser = argparse.ArgumentParser(description="SAM 3 Smoke Test")
    parser.add_argument("--backend", type=str, help="Override backend (meta_official, huggingface_transformers)")
    parser.add_argument("--device", type=str, help="Override device (cuda, mps, cpu)")
    parser.add_argument("--limit", type=int, default=1, help="Number of proposals to process limit")
    args = parser.parse_args()

    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = yaml.safe_load(f)
    except Exception as e:
        print(f"Error loading settings: {e}")
        return
        
    if args.backend:
        if "sam3" not in settings: settings["sam3"] = {}
        settings["sam3"]["backend"] = args.backend
    if args.device:
        if "sam3" not in settings: settings["sam3"] = {}
        settings["sam3"]["device"] = args.device
        
    # Force enabled to true for the test
    if "sam3" not in settings: settings["sam3"] = {}
    settings["sam3"]["enabled"] = True

    is_avail, msg = check_sam3_available(settings)
    if not is_avail:
        print("SAM 3 is not available. Please run scripts/check_sam3_setup.py for details.")
        print(f"Reason: {msg}")
        sys.exit(0)
        
    curated_dir = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("curated_dir", "data/images/curated"))
    if not os.path.exists(curated_dir):
        print(f"Curated directory not found: {curated_dir}")
        sys.exit(1)
        
    test_image = None
    for f in os.listdir(curated_dir):
        if f.lower().endswith((".jpg", ".png", ".jpeg", ".webp")):
            test_image = os.path.join(curated_dir, f)
            break
            
    if not test_image:
        print("No images found in the curated directory for the smoke test.")
        sys.exit(0)
        
    print(f"Running SAM 3 Smoke Test on: {os.path.basename(test_image)}")
    print(f"Using backend: {settings['sam3'].get('backend')}")
    print(f"Using device: {settings['sam3'].get('device')}")
    
    prompts = ["vape"]
    print(f"Prompt: {prompts[0]}")
    
    try:
        proposals = run_sam3_image(test_image, prompts, settings)
    except Exception as e:
        print(f"\nSmoke Test FAILED during inference: {e}")
        sys.exit(0)
        
    print(f"\nSuccess! SAM 3 returned {len(proposals)} proposals over the score threshold.")
    
    output_dir = os.path.join(PROJECT_ROOT, "data", "annotations", "sam3_proposals")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "test_sam3_proposals.json")
    
    coco_data = {
        "info": {"description": "SAM 3 Smoke Test", "version": "1.0"},
        "images": [{"id": 1, "file_name": os.path.basename(test_image)}],
        "annotations": [],
        "categories": [{"id": 0, "name": "vape", "supercategory": "object"}]
    }
    
    for i, p in enumerate(proposals[:args.limit]):
        ann = proposal_to_coco_annotation(p, 1, 0)
        coco_data["annotations"].append(ann)
        print(f"  Proposal {i+1}: Score={p['score']:.3f}, Box={p['box']}")
        
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(coco_data, f, indent=2)
        
    print(f"\nSaved {min(len(proposals), args.limit)} proposals to: {output_path}")
    print("These are isolated proposals and have NOT been merged into coco_master.json.")

if __name__ == "__main__":
    main()
