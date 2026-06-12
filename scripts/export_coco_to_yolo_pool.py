#!/usr/bin/env python3
"""Export accepted COCO annotations into one YOLO-ready annotation pool.

This is intentionally unsplit. Train/val/test splitting is deferred to the
model-training workflow, where different split strategies can be compared.

Images are copied, not symlinked, so the export folder is portable on macOS and
can be moved into training environments without preserving symlink targets.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def load_settings() -> dict[str, Any]:
    settings_path = PROJECT_ROOT / "config" / "settings.yaml"
    if not settings_path.exists():
        return {}
    try:
        import yaml
    except ImportError:
        return {}
    with settings_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def configured_path(key: str, default: str) -> str:
    settings = load_settings()
    return settings.get("paths", {}).get(key, default)


def reset_output_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for item in path.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def yolo_line_from_coco_bbox(bbox: list[float], width: int, height: int, class_id: int) -> str:
    x, y, w, h = [float(value) for value in bbox]
    x_center = (x + (w / 2.0)) / width
    y_center = (y + (h / 2.0)) / height
    norm_w = w / width
    norm_h = h / height
    return f"{class_id} {x_center:.6f} {y_center:.6f} {norm_w:.6f} {norm_h:.6f}"


def category_export_maps(coco: dict) -> tuple[dict[int, int], list[str]]:
    categories = sorted(coco.get("categories", []), key=lambda item: int(item.get("id", 0)))
    if not categories:
        categories = [{"id": 1, "name": "vape"}]
    coco_to_yolo = {int(category["id"]): index for index, category in enumerate(categories)}
    class_names = [str(category.get("name") or f"class_{index}") for index, category in enumerate(categories)]
    return coco_to_yolo, class_names


def write_dataset_yaml(export_root: Path, class_names: list[str]) -> Path:
    yaml_path = export_root / "dataset.yaml"
    yaml_path.write_text(
        "\n".join([
            f"path: {export_root.resolve()}",
            "train: all/images",
            "val: all/images",
            "test: all/images",
            f"nc: {len(class_names)}",
            "names:",
            *[f"  {index}: {name}" for index, name in enumerate(class_names)],
            "",
        ]),
        encoding="utf-8",
    )
    return yaml_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export annotated COCO positives into an unsplit YOLO pool")
    parser.add_argument("--coco-json", default=configured_path("coco_master", "data/annotations/coco_master.json"))
    parser.add_argument("--curated-dir", default=configured_path("originals_dir", configured_path("curated_dir", "data/images/curated")))
    parser.add_argument("--output-dir", default="data/yolo_export")
    args = parser.parse_args()

    coco_path = PROJECT_ROOT / args.coco_json
    curated_dir = PROJECT_ROOT / args.curated_dir
    export_root = PROJECT_ROOT / args.output_dir
    images_out = export_root / "all" / "images"
    labels_out = export_root / "all" / "labels"
    manifest_path = export_root / "export_manifest.csv"

    if not coco_path.exists():
        raise SystemExit(f"COCO master not found: {coco_path}")
    if not curated_dir.exists():
        raise SystemExit(f"Curated image directory not found: {curated_dir}")

    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    coco_to_yolo_class, class_names = category_export_maps(coco)
    images_by_id = {image["id"]: image for image in coco.get("images", [])}
    annotations_by_image: dict[int, list[dict]] = defaultdict(list)
    skipped_annotations = 0
    for ann in coco.get("annotations", []):
        if int(ann.get("category_id", -1)) not in coco_to_yolo_class:
            skipped_annotations += 1
            continue
        if not ann.get("bbox"):
            skipped_annotations += 1
            continue
        annotations_by_image[ann["image_id"]].append(ann)

    reset_output_dir(images_out)
    reset_output_dir(labels_out)
    for stale_file in (manifest_path, export_root / "dataset.yaml"):
        if stale_file.exists():
            stale_file.unlink()

    manifest_rows = []
    exported_images = 0
    exported_boxes = 0
    missing_images = 0

    for image_id, anns in sorted(annotations_by_image.items(), key=lambda item: str(item[0])):
        image = images_by_id.get(image_id)
        if not image:
            missing_images += 1
            continue
        filename = image.get("file_name")
        if not filename:
            missing_images += 1
            continue
        src = curated_dir / filename
        if not src.exists() or src.suffix.lower() not in IMAGE_EXTS:
            missing_images += 1
            manifest_rows.append({
                "image_id": image_id,
                "filename": filename,
                "annotation_count": len(anns),
                "image_output": "",
                "label_output": "",
                "status": "missing_curated_image",
            })
            continue

        dst_image = images_out / filename
        dst_label = labels_out / f"{src.stem}.txt"
        shutil.copy2(src, dst_image)

        width = int(image.get("width") or 0)
        height = int(image.get("height") or 0)
        if width <= 0 or height <= 0:
            missing_images += 1
            continue

        lines = [
            yolo_line_from_coco_bbox(ann["bbox"], width, height, coco_to_yolo_class[int(ann.get("category_id", 1))])
            for ann in anns
        ]
        dst_label.write_text("\n".join(lines) + "\n", encoding="utf-8")
        exported_images += 1
        exported_boxes += len(lines)
        manifest_rows.append({
            "image_id": image_id,
            "filename": filename,
            "annotation_count": len(lines),
            "image_output": dst_image.relative_to(PROJECT_ROOT).as_posix(),
            "label_output": dst_label.relative_to(PROJECT_ROOT).as_posix(),
            "status": "exported",
        })

    dataset_yaml = write_dataset_yaml(export_root, class_names)
    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "image_id",
            "filename",
            "annotation_count",
            "image_output",
            "label_output",
            "status",
        ])
        writer.writeheader()
        writer.writerows(manifest_rows)

    print("YOLO annotation pool export complete.")
    print("Images are copied rather than symlinked for portability.")
    print(f"Exported image files: {exported_images}")
    print(f"Exported label files: {exported_images}")
    print(f"Exported boxes: {exported_boxes}")
    print(f"Skipped unsupported/invalid annotations: {skipped_annotations}")
    print(f"Missing COCO/curated images: {missing_images}")
    print(f"Images output: {images_out.relative_to(PROJECT_ROOT)}")
    print(f"Labels output: {labels_out.relative_to(PROJECT_ROOT)}")
    print(f"dataset.yaml: {dataset_yaml.relative_to(PROJECT_ROOT)}")
    print(f"Manifest: {manifest_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
