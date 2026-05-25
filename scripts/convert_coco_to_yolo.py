#!/usr/bin/env python3
"""
CLI: Convert COCO annotations to YOLO format.

Generates dataset.yaml and .txt label files for train, val, and test splits.
Maps COCO category_id 1 -> YOLO class_id 0.
"""

import argparse
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.yolo_utils import generate_yolo_yaml, write_yolo_labels_from_coco


def main():
    parser = argparse.ArgumentParser(description="Convert COCO annotations to YOLO format")
    parser.add_argument("--master-json", default="data/annotations/coco_master.json", help="Path to master COCO JSON")
    parser.add_argument("--log-path", default="data/metadata/download_log.jsonl", help="Path to metadata log")
    parser.add_argument("--images-base-dir", default="data/images", help="Base directory containing train/val/test images")
    parser.add_argument("--labels-base-dir", default="data/labels", help="Base directory to output train/val/test labels")
    parser.add_argument("--output-yaml", default="dataset.yaml", help="Path to output dataset.yaml")
    args = parser.parse_args()

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    if not os.path.exists(args.master_json):
        print(f"Error: COCO master file not found at {args.master_json}")
        print("Please import annotations first using scripts/import_annotations.py")
        sys.exit(1)

    print("Generating YOLO labels from COCO master...")
    total_files = 0
    total_objects = 0
    
    for split in ["train", "val", "test"]:
        images_dir = os.path.join(args.images_base_dir, split)
        labels_dir = os.path.join(args.labels_base_dir, split)
        
        if not os.path.exists(images_dir):
            continue
            
        print(f"Processing {split} split...")
        files, objs = write_yolo_labels_from_coco(
            images_dir=images_dir,
            labels_dir=labels_dir,
            coco_master_path=args.master_json,
            log_path=args.log_path
        )
        total_files += files
        total_objects += objs

    print("\nGenerating dataset.yaml...")
    yaml_path = generate_yolo_yaml(
        project_root=project_root,
        train_dir=os.path.join(args.images_base_dir, "train"),
        val_dir=os.path.join(args.images_base_dir, "val"),
        test_dir=os.path.join(args.images_base_dir, "test"),
        num_classes=1,
        class_names=["vape"],
        output_path=args.output_yaml
    )
    
    print("\nConversion complete!")
    print(f"Generated {total_files} label files containing {total_objects} bounding boxes.")
    print(f"YOLO config ready at: {yaml_path}")

if __name__ == "__main__":
    main()
