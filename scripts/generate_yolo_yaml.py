#!/usr/bin/env python3
"""CLI: Generate YOLO dataset.yaml and empty label files."""

import argparse
import logging
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.yolo_utils import generate_yolo_yaml, create_empty_labels, write_yolo_labels_from_coco


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Generate YOLO dataset configuration")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    yolo_cfg = settings.get("yolo", {})

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # Generate dataset.yaml
    yaml_path = generate_yolo_yaml(
        project_root=project_root,
        train_dir=paths.get("train_dir", "data/images/train"),
        val_dir=paths.get("val_dir", "data/images/val"),
        test_dir=paths.get("test_dir", "data/images/test"),
        num_classes=yolo_cfg.get("num_classes", 1),
        class_names=yolo_cfg.get("class_names", ["vape"]),
        output_path=yolo_cfg.get("output_yaml", "dataset.yaml"),
    )
    print(f"Generated: {yaml_path}")

    # Create empty labels for each split
    log_path = paths.get("download_log", "data/metadata/download_log.jsonl")
    train_dir = paths.get("train_dir", "data/images/train")
    val_dir = paths.get("val_dir", "data/images/val")
    test_dir = paths.get("test_dir", "data/images/test")
    coco_master = settings.get("paths", {}).get("coco_master", "data/annotations/coco_master.json")
    
    if os.path.exists(coco_master):
        print(f"Detected COCO master file at {coco_master}. Generating YOLO labels from COCO...")
        total_created = 0
        total_objects = 0
        for split_dir in [train_dir, val_dir, test_dir]:
            images_dir = os.path.join(project_root, split_dir)
            labels_dir = images_dir.replace("images", "labels")
            files, objs = write_yolo_labels_from_coco(images_dir, labels_dir, coco_master, log_path)
            total_created += files
            total_objects += objs
        print(f"Generated {total_created} label files with {total_objects} objects from COCO.")
    else:
        print("\n⚠ WARNING: No COCO master file found. Generating FALLBACK empty labels for negatives only.")
        print("Positive images will NOT have bounding box labels created.")
        print("Please run scripts/export_for_annotation.py, annotate, and run scripts/import_annotations.py\n")
        total_created = 0
        for split_dir in [train_dir, val_dir, test_dir]:
            images_dir = os.path.join(project_root, split_dir)
            labels_dir = images_dir.replace("images", "labels")
            created = create_empty_labels(images_dir, labels_dir, log_path)
            total_created += created
        print(f"Created {total_created} fallback label files.")


if __name__ == "__main__":
    main()
