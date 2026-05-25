"""
yolo_utils.py — YOLO dataset configuration generation.

Generates dataset.yaml for Ultralytics YOLO training.
Creates label .txt files from COCO JSON, or empty files for negative/hard-negative images.
"""

import logging
import os
from pathlib import Path
from typing import Any

import yaml

from src.metadata import load_all
from src.coco import coco_to_yolo, load_coco

logger = logging.getLogger(__name__)


def generate_yolo_yaml(
    project_root: str,
    train_dir: str = "data/images/train",
    val_dir: str = "data/images/val",
    test_dir: str = "data/images/test",
    num_classes: int = 1,
    class_names: list[str] | None = None,
    output_path: str = "dataset.yaml",
) -> str:
    """
    Generate a YOLO dataset.yaml file.

    Returns the absolute path to the generated file.
    """
    if class_names is None:
        class_names = ["vape"]

    abs_root = os.path.abspath(project_root)

    config = {
        "path": abs_root,
        "train": train_dir,
        "val": val_dir,
        "test": test_dir,
        "nc": num_classes,
        "names": class_names,
    }

    output_abs = os.path.join(abs_root, output_path)
    with open(output_abs, "w", encoding="utf-8") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    logger.info(f"Generated YOLO config: {output_abs}")
    return output_abs


def write_yolo_labels_from_coco(
    images_dir: str,
    labels_dir: str,
    coco_master_path: str,
    log_path: str | None = None,
) -> tuple[int, int]:
    """
    Write YOLO label files based on COCO annotations.
    - Positive annotated images get bbox lines.
    - Negative / hard_negative images get empty files.
    - Positive unannotated images get nothing (and optionally trigger a warning outside).
    
    Returns (num_files_created, num_labels_written)
    """
    os.makedirs(labels_dir, exist_ok=True)
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    images_path = Path(images_dir)
    
    # Load COCO mapping
    if not os.path.exists(coco_master_path):
        logger.error(f"COCO master not found: {coco_master_path}")
        return 0, 0
        
    coco_dict = load_coco(coco_master_path)
    yolo_labels_map = coco_to_yolo(coco_dict)  # dict: filename -> list of YOLO strings
    
    # Load metadata
    records_by_filename = {}
    if log_path and os.path.exists(log_path):
        for record in load_all(log_path):
            records_by_filename[record.get("filename", "")] = record
            
    files_created = 0
    labels_written = 0
    
    for filepath in sorted(images_path.iterdir()):
        if not filepath.is_file() or filepath.suffix.lower() not in image_extensions:
            continue
            
        filename = filepath.name
        label_name = filepath.stem + ".txt"
        label_path = os.path.join(labels_dir, label_name)
        
        record = records_by_filename.get(filename, {})
        # Prefer new image_category, fallback to category, default to positive
        category = record.get("image_category", record.get("category", "positive"))
        
        if category in ("negative", "hard_negative"):
            # Empty label file for negatives
            with open(label_path, "w") as f:
                pass
            files_created += 1
        else:
            # Positive category
            if filename in yolo_labels_map and yolo_labels_map[filename]:
                # Has annotations
                with open(label_path, "w") as f:
                    for line in yolo_labels_map[filename]:
                        f.write(line + "\n")
                files_created += 1
                labels_written += len(yolo_labels_map[filename])
            else:
                # Positive but no annotations
                pass # Intentionally skip creating a file to trigger missing label errors in YOLO, or handled by caller

    logger.info(f"Created {files_created} label files with {labels_written} objects in {labels_dir}")
    return files_created, labels_written


def create_empty_labels(
    images_dir: str,
    labels_dir: str,
    log_path: str | None = None,
) -> int:
    """
    Fallback: Create empty .txt label files for negative and hard-negative images only.
    For positive images, does nothing.
    """
    os.makedirs(labels_dir, exist_ok=True)

    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    images_path = Path(images_dir)

    # Load metadata to check categories
    records_by_filename = {}
    if log_path and os.path.exists(log_path):
        for record in load_all(log_path):
            records_by_filename[record.get("filename", "")] = record

    created = 0
    for filepath in sorted(images_path.iterdir()):
        if not filepath.is_file() or filepath.suffix.lower() not in image_extensions:
            continue

        label_name = filepath.stem + ".txt"
        label_path = os.path.join(labels_dir, label_name)

        record = records_by_filename.get(filepath.name, {})
        category = record.get("image_category", record.get("category", "positive"))

        if category in ("negative", "hard_negative"):
            # Always write empty label
            with open(label_path, "w") as f:
                pass
            created += 1
        elif not os.path.exists(label_path):
            # Legacy placeholder behavior
            with open(label_path, "w") as f:
                pass
            created += 1

    logger.info(f"Created {created} fallback label files in {labels_dir}")
    return created
