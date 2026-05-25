#!/usr/bin/env python3
import argparse
import os
import sys
import json
import yaml
from pathlib import Path

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.sam3_assist import check_sam3_available, run_sam3_image, proposal_to_coco_annotation
from src.metadata import load_all

def main():
    parser = argparse.ArgumentParser(description="Generate SAM 3 proposals for images.")
    parser.add_argument("--images-dir", type=str, default="data/images/curated", help="Directory of images to process.")
    parser.add_argument("--output", type=str, default="data/annotations/sam3_proposals/sam3_proposals.json", help="Output COCO JSON file.")
    parser.add_argument("--prompts", nargs="+", default=["vape"], help="Text prompts for SAM 3.")
    parser.add_argument("--score-threshold", type=float, default=None, help="Override SAM 3 score threshold.")
    parser.add_argument("--limit", type=int, default=0, help="Max images to process.")
    
    args = parser.parse_args()
    
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)
        
    if args.score_threshold is not None:
        if "sam3" not in settings:
            settings["sam3"] = {}
        settings["sam3"]["score_threshold"] = args.score_threshold
        
    # Check availability
    is_avail, msg = check_sam3_available(settings)
    if not is_avail:
        print(f"Error: SAM 3 is not available. {msg}")
        sys.exit(1)
        
    images_dir = os.path.join(PROJECT_ROOT, args.images_dir)
    if not os.path.exists(images_dir):
        print(f"Images directory not found: {images_dir}")
        sys.exit(1)
        
    output_path = os.path.join(PROJECT_ROOT, args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Minimal COCO structure
    coco_data = {
        "info": {"description": "SAM 3 Proposals", "version": "1.0"},
        "images": [],
        "annotations": [],
        "categories": [{"id": 0, "name": "vape", "supercategory": "object"}]
    }
    
    # Load existing log to get metadata if possible
    log_path = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("download_log", "data/metadata/download_log.jsonl"))
    existing_records = load_all(log_path) if os.path.exists(log_path) else []
    record_map = {r.get("filename"): r for r in existing_records}
    
    image_files = [f for f in Path(images_dir).iterdir() if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    
    if args.limit > 0:
        image_files = image_files[:args.limit]
        
    print(f"Starting SAM 3 generation on {len(image_files)} images...")
    
    stats = {
        "processed": 0,
        "proposals_generated": 0,
        "images_with_zero": 0,
        "errors": 0
    }
    
    for idx, img_path in enumerate(image_files):
        print(f"[{idx+1}/{len(image_files)}] Processing {img_path.name}...")
        
        # Determine image dimensions from record if available
        rec = record_map.get(img_path.name, {})
        width = rec.get("width")
        height = rec.get("height")
        
        # Run SAM 3
        try:
            proposals = run_sam3_image(str(img_path.resolve()), args.prompts, settings)
            stats["processed"] += 1
            
            image_id = idx + 1
            
            # If width/height missing, fallback to PIL
            if width is None or height is None:
                try:
                    from PIL import Image
                    with Image.open(str(img_path.resolve())) as im:
                        width, height = im.size
                except Exception:
                    width, height = 0, 0
            
            coco_data["images"].append({
                "id": image_id,
                "file_name": img_path.name,
                "width": width,
                "height": height
            })
            
            if not proposals:
                stats["images_with_zero"] += 1
            else:
                for p in proposals:
                    ann = proposal_to_coco_annotation(p, image_id, category_id=0)
                    coco_data["annotations"].append(ann)
                    stats["proposals_generated"] += 1
                    
        except Exception as e:
            print(f"  Error on {img_path.name}: {e}")
            stats["errors"] += 1
            
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(coco_data, f, indent=2)
        
    print("\n" + "="*40)
    print("SAM 3 Proposals Summary")
    print("="*40)
    print(f"Images processed:      {stats['processed']}")
    print(f"Proposals generated:   {stats['proposals_generated']}")
    print(f"Images with zero props:{stats['images_with_zero']}")
    print(f"Errors:                {stats['errors']}")
    print(f"Saved proposals to:    {output_path}")

if __name__ == "__main__":
    main()
