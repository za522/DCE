#!/usr/bin/env python3
"""Inspect a downloaded public litter dataset structure.

The script is format-detection only. It does not convert, modify, or delete
dataset files.
"""

from __future__ import annotations

import argparse
import csv
import json
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_JSON = PROJECT_ROOT / "external_datasets" / "manifests" / "dataset_registry.json"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MASK_HINTS = {"mask", "masks", "segmentation", "segmentations", "labels_png", "label_png"}


def find_files(path: Path, suffixes: set[str]) -> list[Path]:
    return [p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in suffixes]


def inspect_coco_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict) or "images" not in data or "annotations" not in data:
        return None
    annotations = data.get("annotations") or []
    categories = data.get("categories") or []
    has_bbox = any(bool(ann.get("bbox")) for ann in annotations if isinstance(ann, dict))
    has_segmentation = any(bool(ann.get("segmentation")) for ann in annotations if isinstance(ann, dict))
    return {
        "path": str(path),
        "image_count": len(data.get("images") or []),
        "annotation_count": len(annotations),
        "class_names": [cat.get("name") for cat in categories if isinstance(cat, dict) and cat.get("name")],
        "has_bbox": has_bbox,
        "has_segmentation": has_segmentation,
    }


def inspect_voc_xml(path: Path) -> tuple[int, list[str]]:
    try:
        root = ET.parse(path).getroot()
    except Exception:
        return 0, []
    names = []
    for obj in root.findall(".//object"):
        name = obj.findtext("name")
        if name:
            names.append(name)
    return len(names), names


def likely_class_folders(root: Path) -> list[str]:
    non_class_dirs = {"images", "image", "imgs", "annotations", "annotation", "labels", "masks", "mask", "tools"}
    classes = []
    for child in sorted(root.iterdir()) if root.exists() else []:
        if not child.is_dir() or child.name.startswith("."):
            continue
        if child.name.lower() in non_class_dirs:
            continue
        image_count = sum(1 for p in child.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
        annotation_count = sum(1 for p in child.rglob("*") if p.is_file() and p.suffix.lower() in {".json", ".xml", ".txt"})
        if image_count > 0 and annotation_count == 0:
            classes.append(child.name)
    return classes


def inspect_dataset(dataset_name: str, path: Path) -> dict[str, Any]:
    path = path.resolve()
    images = find_files(path, IMAGE_EXTS) if path.exists() else []
    json_files = find_files(path, {".json"}) if path.exists() else []
    txt_files = find_files(path, {".txt"}) if path.exists() else []
    xml_files = find_files(path, {".xml"}) if path.exists() else []
    mask_like_files = [
        p for p in find_files(path, {".png", ".tif", ".tiff"})
        if any(part.lower() in MASK_HINTS for part in p.parts)
    ] if path.exists() else []

    coco_summaries = [summary for file in json_files if (summary := inspect_coco_json(file))]
    coco_image_count = sum(summary["image_count"] for summary in coco_summaries)
    voc_annotation_count = 0
    voc_classes: list[str] = []
    for xml in xml_files[:20000]:
        count, names = inspect_voc_xml(xml)
        voc_annotation_count += count
        voc_classes.extend(names)

    yolo_label_files = [
        p for p in txt_files
        if p.parent.name.lower() in {"labels", "label", "annotations"} or "labels" in [part.lower() for part in p.parts]
    ]
    yolo_rows = 0
    yolo_class_ids = Counter()
    for txt in yolo_label_files[:20000]:
        try:
            for line in txt.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.strip().split()
                if len(parts) >= 5 and parts[0].replace("-", "").isdigit():
                    yolo_rows += 1
                    yolo_class_ids[parts[0]] += 1
        except OSError:
            continue

    class_folders = likely_class_folders(path)
    class_names = Counter()
    for summary in coco_summaries:
        class_names.update(summary["class_names"])
    class_names.update(voc_classes)
    class_names.update(class_folders)

    annotation_formats = []
    if coco_summaries:
        annotation_formats.append("COCO")
    if yolo_label_files:
        annotation_formats.append("YOLO")
    if xml_files:
        annotation_formats.append("Pascal VOC")
    if class_folders:
        annotation_formats.append("classification_folders")
    if mask_like_files:
        annotation_formats.append("mask_files")

    annotation_count = (
        sum(summary["annotation_count"] for summary in coco_summaries)
        + voc_annotation_count
        + yolo_rows
    )
    has_bbox = any(summary["has_bbox"] for summary in coco_summaries) or voc_annotation_count > 0 or yolo_rows > 0
    has_segmentation = any(summary["has_segmentation"] for summary in coco_summaries) or bool(mask_like_files)

    return {
        "dataset_name": dataset_name,
        "path": str(path),
        "exists": path.exists(),
        "inspected_at": datetime.now(timezone.utc).isoformat(),
        "image_count": len(images),
        "image_file_count": len(images),
        "coco_image_count": coco_image_count,
        "referenced_image_count": max(len(images), coco_image_count),
        "annotation_count": annotation_count,
        "annotation_formats": annotation_formats,
        "class_names": sorted(class_names),
        "coco_files": coco_summaries,
        "yolo_label_file_count": len(yolo_label_files),
        "yolo_annotation_rows": yolo_rows,
        "yolo_class_ids": dict(yolo_class_ids),
        "voc_xml_file_count": len(xml_files),
        "mask_like_file_count": len(mask_like_files),
        "class_folders": class_folders,
        "has_bbox": has_bbox,
        "has_segmentation": has_segmentation,
        "classification_only": bool(class_folders) and not has_bbox and not has_segmentation,
        "notes": "Automatic structure inspection; review manually before conversion or training use.",
    }


def update_registry(summary: dict[str, Any]) -> None:
    if not REGISTRY_JSON.exists():
        return
    registry = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    for entry in registry:
        if entry.get("dataset_name") == summary["dataset_name"] or entry.get("short_name") == summary["dataset_name"]:
            entry["download_status"] = "inspected" if summary["exists"] else entry.get("download_status", "not_downloaded")
            entry["image_count_inspected"] = summary["referenced_image_count"]
            entry["annotation_count_inspected"] = summary["annotation_count"]
            entry["class_names_inspected"] = summary["class_names"]
            entry["annotation_format_inspected"] = "; ".join(summary["annotation_formats"])
            inspected_types = []
            if summary["has_bbox"]:
                inspected_types.append("bbox")
            if summary["has_segmentation"]:
                inspected_types.append("segmentation")
            if summary["classification_only"]:
                inspected_types.append("classification")
            entry["annotation_type_inspected"] = inspected_types
            entry["bbox_available"] = summary["has_bbox"]
            entry["segmentation_available"] = summary["has_segmentation"]
            entry["classification_only"] = summary["classification_only"]
            entry["last_inspected_at"] = summary["inspected_at"]
            break
    REGISTRY_JSON.write_text(json.dumps(registry, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--output")
    parser.add_argument("--update-registry", action="store_true")
    args = parser.parse_args()

    summary = inspect_dataset(args.dataset_name, PROJECT_ROOT / args.path)
    output = json.dumps(summary, indent=2)
    print(output)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
    if args.update_registry:
        update_registry(summary)


if __name__ == "__main__":
    main()
