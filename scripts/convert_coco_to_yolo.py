#!/usr/bin/env python3
"""
CLI: Convert COCO annotations to YOLO format.

Generates dataset.yaml and .txt label files for train, val, and test splits.
Maps COCO category_id 1 -> YOLO class_id 0 and category_id 2 -> YOLO class_id 1.
"""

import argparse
import json
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.yolo_utils import generate_yolo_yaml, write_yolo_labels_from_coco


def load_settings():
    settings_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")
    if not os.path.exists(settings_path):
        return {}
    try:
        import yaml
    except ImportError:
        return {}
    with open(settings_path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def configured_path(key, default):
    return load_settings().get("paths", {}).get(key, default)


def main():
    parser = argparse.ArgumentParser(description="Convert COCO annotations to YOLO format")
    parser.add_argument("--master-json", default=configured_path("coco_master", "data/annotations/coco_master.json"), help="Path to master COCO JSON")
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
    with open(args.master_json, "r", encoding="utf-8") as handle:
        coco_master = json.load(handle)
    categories = sorted(coco_master.get("categories", []), key=lambda item: int(item.get("id", 0)))
    class_names = [str(category.get("name") or f"class_{index}") for index, category in enumerate(categories)] or ["vape"]
    yaml_path = generate_yolo_yaml(
        project_root=project_root,
        train_dir=os.path.join(args.images_base_dir, "train"),
        val_dir=os.path.join(args.images_base_dir, "val"),
        test_dir=os.path.join(args.images_base_dir, "test"),
        num_classes=len(class_names),
        class_names=class_names,
        output_path=args.output_yaml
    )
    
    print("\nConversion complete!")
    print(f"Generated {total_files} label files containing {total_objects} bounding boxes.")
    print(f"YOLO config ready at: {yaml_path}")

if __name__ == "__main__":
    main()
