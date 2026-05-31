#!/usr/bin/env python3
"""Inspect an external COCO-format object-detection dataset.

This script is intentionally read-only for the source dataset. It writes a
small JSON and Markdown report so the inspection step is reproducible.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median
from typing import Any


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect an external COCO dataset")
    parser.add_argument("--coco", required=True, help="Path to COCO JSON file")
    parser.add_argument("--images-dir", required=True, help="Directory containing image files referenced by COCO")
    parser.add_argument("--output-dir", required=True, help="Directory to write inspection reports")
    return parser.parse_args()


def load_coco(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def pct(value: float) -> float:
    return round(value * 100, 3)


def summarize(coco: dict[str, Any], images_dir: Path) -> dict[str, Any]:
    images = coco.get("images", [])
    annotations = coco.get("annotations", [])
    categories = coco.get("categories", [])

    image_by_id = {image.get("id"): image for image in images}
    category_by_id = {category.get("id"): category.get("name", str(category.get("id"))) for category in categories}
    annotations_by_image: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    class_counts: Counter[str] = Counter()
    invalid_annotations = []
    bbox_widths = []
    bbox_heights = []
    bbox_area_ratios = []

    for ann in annotations:
        image = image_by_id.get(ann.get("image_id"))
        category_name = category_by_id.get(ann.get("category_id"), str(ann.get("category_id")))
        class_counts[category_name] += 1
        annotations_by_image[ann.get("image_id")].append(ann)
        bbox = ann.get("bbox") or []
        if len(bbox) != 4 or not image:
            invalid_annotations.append({"id": ann.get("id"), "reason": "missing_bbox_or_image"})
            continue
        x, y, w, h = bbox
        img_w = image.get("width") or 0
        img_h = image.get("height") or 0
        if w <= 0 or h <= 0:
            invalid_annotations.append({"id": ann.get("id"), "reason": "non_positive_bbox", "bbox": bbox})
            continue
        if x < 0 or y < 0 or x + w > img_w + 1 or y + h > img_h + 1:
            invalid_annotations.append({"id": ann.get("id"), "reason": "bbox_outside_image", "bbox": bbox, "image": image.get("file_name")})
        bbox_widths.append(w)
        bbox_heights.append(h)
        if img_w and img_h:
            bbox_area_ratios.append((w * h) / (img_w * img_h))

    referenced_filenames = {image.get("file_name") for image in images}
    disk_images = sorted(path.name for path in images_dir.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)
    disk_image_set = set(disk_images)
    missing_images = sorted(name for name in referenced_filenames if name and name not in disk_image_set)
    extra_images = sorted(name for name in disk_image_set if name not in referenced_filenames)
    empty_images = [image.get("file_name") for image in images if not annotations_by_image.get(image.get("id"))]
    annotation_counts_per_image = [len(annotations_by_image.get(image.get("id"), [])) for image in images]
    image_sizes = Counter(f"{image.get('width')}x{image.get('height')}" for image in images)

    def numeric_summary(values: list[float]) -> dict[str, float | None]:
        if not values:
            return {"min": None, "median": None, "mean": None, "max": None}
        return {
            "min": round(min(values), 4),
            "median": round(median(values), 4),
            "mean": round(mean(values), 4),
            "max": round(max(values), 4),
        }

    return {
        "image_count_coco": len(images),
        "image_count_disk": len(disk_images),
        "annotation_count": len(annotations),
        "category_count": len(categories),
        "categories": categories,
        "class_counts": dict(class_counts),
        "images_with_annotations": len(images) - len(empty_images),
        "images_without_annotations": len(empty_images),
        "empty_image_examples": empty_images[:20],
        "missing_images_count": len(missing_images),
        "missing_image_examples": missing_images[:20],
        "extra_images_count": len(extra_images),
        "extra_image_examples": extra_images[:20],
        "invalid_annotation_count": len(invalid_annotations),
        "invalid_annotation_examples": invalid_annotations[:20],
        "annotations_per_image": numeric_summary(annotation_counts_per_image),
        "bbox_width_px": numeric_summary(bbox_widths),
        "bbox_height_px": numeric_summary(bbox_heights),
        "bbox_area_percent_of_image": {key: (pct(value / 100) if False else value) for key, value in numeric_summary([ratio * 100 for ratio in bbox_area_ratios]).items()},
        "most_common_image_sizes": image_sizes.most_common(12),
    }


def write_markdown(summary: dict[str, Any], output_path: Path, coco_path: Path, images_dir: Path) -> None:
    lines = [
        "# External COCO Dataset Inspection",
        "",
        f"- COCO file: `{coco_path}`",
        f"- Images dir: `{images_dir}`",
        "",
        "## Counts",
        "",
        f"- COCO images: {summary['image_count_coco']}",
        f"- Disk images: {summary['image_count_disk']}",
        f"- Annotations: {summary['annotation_count']}",
        f"- Categories: {summary['category_count']}",
        f"- Images with annotations: {summary['images_with_annotations']}",
        f"- Images without annotations: {summary['images_without_annotations']}",
        f"- Missing referenced images: {summary['missing_images_count']}",
        f"- Extra disk images: {summary['extra_images_count']}",
        f"- Invalid annotation warnings: {summary['invalid_annotation_count']}",
        "",
        "## Classes",
        "",
    ]
    for name, count in summary["class_counts"].items():
        lines.append(f"- {name}: {count}")
    lines.extend([
        "",
        "## BBox Summary",
        "",
        f"- Width px: `{summary['bbox_width_px']}`",
        f"- Height px: `{summary['bbox_height_px']}`",
        f"- Area % of image: `{summary['bbox_area_percent_of_image']}`",
        "",
        "## Most Common Image Sizes",
        "",
    ])
    for size, count in summary["most_common_image_sizes"]:
        lines.append(f"- {size}: {count}")
    lines.extend([
        "",
        "## Notes For Next Step",
        "",
        "- This inspection is read-only.",
        "- If there is only one source split folder, create a deterministic train/val/test split before training.",
        "- Keep the original external dataset outside UAVape's curated COCO master unless explicitly importing it for a controlled experiment.",
    ])
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    coco_path = Path(args.coco).expanduser().resolve()
    images_dir = Path(args.images_dir).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    summary = summarize(load_coco(coco_path), images_dir)
    (output_dir / "inspection_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_markdown(summary, output_dir / "inspection_summary.md", coco_path, images_dir)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
