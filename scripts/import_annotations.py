#!/usr/bin/env python3
"""
CLI: Import completed COCO annotations into the master dataset.

Validates the incoming COCO JSON, merges it with the master COCO file,
and updates the metadata log with the label status and counts.
"""

import argparse
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.coco import load_coco, validate_coco, merge_coco, save_coco, create_coco_skeleton
from src.metadata import update_records_batch


def main():
    parser = argparse.ArgumentParser(description="Import COCO annotations")
    parser.add_argument("input_json", help="Path to the COCO JSON file exported from the annotation tool")
    parser.add_argument("--master-json", default="data/annotations/coco_master.json", help="Path to master COCO JSON")
    parser.add_argument("--log-path", default="data/metadata/download_log.jsonl", help="Path to metadata log")
    args = parser.parse_args()

    if not os.path.exists(args.input_json):
        print(f"Error: Input file not found: {args.input_json}")
        sys.exit(1)

    print(f"Loading incoming annotations from {args.input_json}...")
    new_coco = load_coco(args.input_json)
    
    # Validate incoming
    warnings = validate_coco(new_coco)
    if warnings:
        print("\nWarnings in incoming COCO file:")
        for w in warnings:
            print(f"  - {w}")
        print("\nPlease fix these issues in your annotation tool and re-export. Aborting import.")
        sys.exit(1)

    # Load or create master
    if os.path.exists(args.master_json):
        print(f"Loading master annotations from {args.master_json}...")
        master_coco = load_coco(args.master_json)
    else:
        print(f"Master file not found. Creating new master at {args.master_json}...")
        master_coco = create_coco_skeleton()
        
    # Merge
    print("Merging annotations...")
    merged_coco = merge_coco(master_coco, new_coco)
    
    # Count annotations per image to update metadata
    ann_counts = {}
    for img in merged_coco.get("images", []):
        ann_counts[img["id"]] = 0
        
    for ann in merged_coco.get("annotations", []):
        img_id = ann["image_id"]
        if img_id in ann_counts:
            ann_counts[img_id] += 1
            
    # Prepare metadata batch updates
    updates_by_id = {}
    for img_id, count in ann_counts.items():
        updates_by_id[img_id] = {
            "label_status": "labelled",
            "annotation_type": "bbox",
            "has_vape": (count > 0),
            "num_vapes": count
        }
        
    # Apply updates
    print("Updating metadata log...")
    update_records_batch(args.log_path, updates_by_id)
    
    # Save master
    print("Saving master COCO file...")
    save_coco(merged_coco, args.master_json)
    
    print("\nImport complete!")
    print(f"Master COCO file now contains {len(merged_coco['images'])} images and {len(merged_coco['annotations'])} annotations.")

if __name__ == "__main__":
    main()
