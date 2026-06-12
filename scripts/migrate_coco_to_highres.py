#!/usr/bin/env python3
"""Create a high-resolution COCO master from legacy resized annotations.

The legacy UAVape annotation layer was created against resized curated images.
This script keeps that file intact and writes a new COCO file whose image
dimensions, boxes, polygons, and areas are scaled to the preserved originals
when an original image is available.
"""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def image_size(path: Path) -> tuple[int, int] | None:
    if not path.exists() or path.suffix.lower() not in IMAGE_EXTS:
        return None
    with Image.open(path) as image:
        return image.size


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(value, upper))


def scale_bbox(bbox: list[Any], sx: float, sy: float, target_w: int, target_h: int) -> list[float]:
    x, y, w, h = [float(value) for value in bbox[:4]]
    x1 = clamp(x * sx, 0.0, float(target_w))
    y1 = clamp(y * sy, 0.0, float(target_h))
    x2 = clamp((x + w) * sx, 0.0, float(target_w))
    y2 = clamp((y + h) * sy, 0.0, float(target_h))
    return [
        round(x1, 3),
        round(y1, 3),
        round(max(0.0, x2 - x1), 3),
        round(max(0.0, y2 - y1), 3),
    ]


def scale_polygon(points: list[Any], sx: float, sy: float, target_w: int, target_h: int) -> list[float]:
    scaled: list[float] = []
    for index, value in enumerate(points):
        scale = sx if index % 2 == 0 else sy
        upper = target_w if index % 2 == 0 else target_h
        scaled.append(round(clamp(float(value) * scale, 0.0, float(upper)), 3))
    return scaled


def scale_segmentation(segmentation: Any, sx: float, sy: float, target_w: int, target_h: int) -> Any:
    if not isinstance(segmentation, list):
        return segmentation
    if not segmentation:
        return segmentation
    if all(isinstance(value, (int, float)) for value in segmentation):
        return scale_polygon(segmentation, sx, sy, target_w, target_h)
    scaled = []
    for polygon in segmentation:
        if isinstance(polygon, list):
            scaled.append(scale_polygon(polygon, sx, sy, target_w, target_h))
        else:
            scaled.append(polygon)
    return scaled


def migrate(
    source_coco: Path,
    output_coco: Path,
    curated_dir: Path,
    originals_dir: Path,
) -> dict[str, Any]:
    coco = json.loads(source_coco.read_text(encoding="utf-8"))
    migrated = deepcopy(coco)

    images_by_id = {image.get("id"): image for image in migrated.get("images", [])}
    scale_by_id: dict[Any, tuple[float, float, int, int, str]] = {}
    report: dict[str, Any] = {
        "source_coco": source_coco.relative_to(PROJECT_ROOT).as_posix() if source_coco.is_relative_to(PROJECT_ROOT) else str(source_coco),
        "output_coco": output_coco.relative_to(PROJECT_ROOT).as_posix() if output_coco.is_relative_to(PROJECT_ROOT) else str(output_coco),
        "images_total": len(migrated.get("images", [])),
        "annotations_total": len(migrated.get("annotations", [])),
        "images_scaled_to_originals": 0,
        "images_left_at_curated_resolution": 0,
        "images_missing_source_dimensions": 0,
        "annotations_scaled": 0,
        "annotations_without_image": 0,
        "fallback_images": [],
    }

    for image in migrated.get("images", []):
        filename = image.get("file_name")
        image_id = image.get("id")
        if not filename:
            report["images_missing_source_dimensions"] += 1
            continue

        curated_path = curated_dir / filename
        original_path = originals_dir / filename
        source_size = None
        if image.get("width") and image.get("height"):
            source_size = (int(image["width"]), int(image["height"]))
        else:
            source_size = image_size(curated_path)

        target_size = image_size(original_path)
        target_space = "highres_original"
        if target_size is None:
            target_size = source_size
            target_space = "curated_resized_fallback"
            report["images_left_at_curated_resolution"] += 1
            report["fallback_images"].append(filename)
        else:
            report["images_scaled_to_originals"] += 1

        if not source_size or not target_size:
            report["images_missing_source_dimensions"] += 1
            continue

        source_w, source_h = source_size
        target_w, target_h = target_size
        sx = target_w / source_w if source_w else 1.0
        sy = target_h / source_h if source_h else 1.0
        image["width"] = int(target_w)
        image["height"] = int(target_h)
        image["annotation_coordinate_space"] = target_space
        image["migrated_from_width"] = int(source_w)
        image["migrated_from_height"] = int(source_h)
        image["migration_scale_x"] = round(sx, 8)
        image["migration_scale_y"] = round(sy, 8)
        scale_by_id[image_id] = (sx, sy, int(target_w), int(target_h), target_space)

    for ann in migrated.get("annotations", []):
        image_id = ann.get("image_id")
        image = images_by_id.get(image_id)
        scale = scale_by_id.get(image_id)
        if image is None or scale is None:
            report["annotations_without_image"] += 1
            continue
        sx, sy, target_w, target_h, target_space = scale
        if ann.get("bbox"):
            ann["bbox"] = scale_bbox(ann["bbox"], sx, sy, target_w, target_h)
        if ann.get("segmentation"):
            ann["segmentation"] = scale_segmentation(ann["segmentation"], sx, sy, target_w, target_h)
        if ann.get("area") is not None:
            try:
                ann["area"] = round(float(ann["area"]) * sx * sy, 3)
            except (TypeError, ValueError):
                pass
        elif ann.get("bbox"):
            ann["area"] = round(float(ann["bbox"][2]) * float(ann["bbox"][3]), 3)
        ann["coordinate_space"] = target_space
        ann["migrated_from_coco"] = source_coco.relative_to(PROJECT_ROOT).as_posix() if source_coco.is_relative_to(PROJECT_ROOT) else str(source_coco)
        report["annotations_scaled"] += 1

    output_coco.parent.mkdir(parents=True, exist_ok=True)
    output_coco.write_text(json.dumps(migrated, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale legacy UAVape COCO annotations to preserved high-resolution originals.")
    parser.add_argument("--source-coco", default="data/annotations/coco_master.json")
    parser.add_argument("--output-coco", default="data/annotations/coco_master_highres.json")
    parser.add_argument("--curated-dir", default="data/images/curated")
    parser.add_argument("--originals-dir", default="data/images/originals")
    parser.add_argument("--report", default="data/annotations/coco_master_highres_migration_report.json")
    args = parser.parse_args()

    report = migrate(
        source_coco=project_path(args.source_coco),
        output_coco=project_path(args.output_coco),
        curated_dir=project_path(args.curated_dir),
        originals_dir=project_path(args.originals_dir),
    )
    report_path = project_path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
