#!/usr/bin/env python3
"""
CLI: Export curated positive images for annotation.

Copies images to an export directory and generates a baseline COCO JSON skeleton.
Updates label_status to 'needs_label'.
"""

import argparse
import os
import shutil
import sys
from PIL import Image

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.metadata import load_all, update_records_batch
from src.coco import create_coco_skeleton, save_coco


def main():
    parser = argparse.ArgumentParser(description="Export positive curated images for annotation")
    parser.add_argument(
        "--output-dir", default="data/annotations/export",
        help="Directory to output exported images and COCO JSON"
    )
    parser.add_argument(
        "--log-path", default="data/metadata/download_log.jsonl",
        help="Path to metadata log"
    )
    args = parser.parse_args()

    records = load_all(args.log_path)
    
    # Filter for curated positive images that need labels
    export_records = []
    for r in records:
        if r.get("curation_stage") == "curated" and r.get("image_category") == "positive":
            if r.get("label_status") in ("unlabelled", "needs_label"):
                export_records.append(r)
                
    if not export_records:
        print("No unlabelled positive curated images found. Nothing to export.")
        return
        
    print(f"Found {len(export_records)} positive images ready for annotation.")
    
    # Setup export directories
    images_dir = os.path.join(args.output_dir, "images")
    os.makedirs(images_dir, exist_ok=True)
    
    coco_skeleton = create_coco_skeleton()
    updates_by_id = {}
    exported_count = 0
    
    for r in export_records:
        src_path = r["local_path"]
        if not os.path.exists(src_path):
            print(f"  [WARN] Image not found, skipping: {src_path}")
            continue
            
        # Copy image
        dst_path = os.path.join(images_dir, r["filename"])
        shutil.copy2(src_path, dst_path)
        
        # Get dimensions for COCO
        try:
            with Image.open(src_path) as img:
                w, h = img.size
        except Exception as e:
            print(f"  [WARN] Could not read dimensions for {src_path}: {e}")
            continue
            
        # Add to COCO skeleton
        coco_skeleton["images"].append({
            "id": r["image_id"],
            "file_name": r["filename"],
            "width": w,
            "height": h,
            "date_captured": r["timestamp"],
            "license": 0
        })
        
        # Queue metadata update
        updates_by_id[r["image_id"]] = {"label_status": "needs_label"}
        exported_count += 1
        
    # Save COCO
    coco_path = os.path.join(args.output_dir, "coco_skeleton.json")
    save_coco(coco_skeleton, coco_path)
    
    # Update metadata batch
    if updates_by_id:
        update_records_batch(args.log_path, updates_by_id)
        
    print(f"\nSuccessfully exported {exported_count} images to {images_dir}")
    print(f"COCO skeleton generated at {coco_path}")
    print("You can now import this folder into your annotation tool (e.g. CVAT, Label Studio, Roboflow).")

if __name__ == "__main__":
    main()
