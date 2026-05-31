#!/usr/bin/env python3
"""Convert an external COCO dataset into an unsplit YOLO pool.

The source dataset is read-only. Output is written under experiments/ml/results
or another explicit destination. Categories with annotations are preserved as
YOLO class ids in COCO category-id order.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coco-json", required=True)
    parser.add_argument("--images-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--copy", action="store_true", help="Copy images instead of symlinking.")
    parser.add_argument("--include-empty", action="store_true", help="Include COCO images without annotations as empty-label negatives.")
    parser.add_argument("--force", action="store_true", help="Overwrite output directory if it exists.")
    return parser.parse_args()


def yolo_row(bbox: list[float], width: float, height: float, class_id: int) -> str:
    x, y, w, h = bbox
    x = max(0.0, float(x))
    y = max(0.0, float(y))
    w = max(0.0, min(float(w), float(width) - x))
    h = max(0.0, min(float(h), float(height) - y))
    cx = (x + w / 2) / width
    cy = (y + h / 2) / height
    return f"{class_id} {cx:.6f} {cy:.6f} {w / width:.6f} {h / height:.6f}"


def link_or_copy(src: Path, dst: Path, copy: bool) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    if copy:
        shutil.copy2(src, dst)
    else:
        dst.symlink_to(src.resolve())


def normalized_key(value: str) -> str:
    return unicodedata.normalize("NFC", value)


def image_lookup(images_dir: Path) -> dict[str, Path]:
    lookup = {}
    for path in images_dir.iterdir():
        if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
            lookup[path.name] = path
            lookup[normalized_key(path.name)] = path
    return lookup


def write_dataset_yaml(out_dir: Path, class_names: list[str]) -> None:
    lines = [
        f"path: {out_dir.resolve()}",
        "train: images",
        "val: images",
        "test: images",
        "names:",
    ]
    for class_id, name in enumerate(class_names):
        lines.append(f"  {class_id}: {name}")
    lines.append("")
    (out_dir / "dataset.yaml").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    coco_json = Path(args.coco_json).expanduser().resolve()
    images_dir = Path(args.images_dir).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    if out_dir.exists() and any(out_dir.iterdir()):
        if not args.force:
            raise SystemExit(f"{out_dir} already exists and is not empty. Pass --force to overwrite.")
        shutil.rmtree(out_dir)
    out_images = out_dir / "images"
    out_labels = out_dir / "labels"
    out_images.mkdir(parents=True, exist_ok=True)
    out_labels.mkdir(parents=True, exist_ok=True)

    coco = json.loads(coco_json.read_text(encoding="utf-8"))
    images = {image["id"]: image for image in coco.get("images", [])}
    categories = {category["id"]: category["name"] for category in coco.get("categories", [])}
    anns_by_image: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    annotated_category_ids = set()
    for ann in coco.get("annotations", []):
        if "bbox" not in ann:
            continue
        anns_by_image[ann["image_id"]].append(ann)
        annotated_category_ids.add(ann["category_id"])

    sorted_category_ids = sorted(annotated_category_ids)
    category_to_yolo = {category_id: index for index, category_id in enumerate(sorted_category_ids)}
    class_names = [categories.get(category_id, str(category_id)) for category_id in sorted_category_ids]
    disk_lookup = image_lookup(images_dir)

    manifest_rows = []
    class_counts: Counter[str] = Counter()
    exported_images = 0
    exported_boxes = 0
    missing_images = []
    skipped_empty = 0

    for image_id, image in sorted(images.items(), key=lambda item: item[0]):
        anns = anns_by_image.get(image_id, [])
        if not anns and not args.include_empty:
            skipped_empty += 1
            continue
        src = disk_lookup.get(image["file_name"]) or disk_lookup.get(normalized_key(image["file_name"]))
        if not src:
            missing_images.append(image["file_name"])
            continue

        dst_image = out_images / src.name
        link_or_copy(src, dst_image, args.copy)
        rows = []
        for ann in anns:
            class_id = category_to_yolo.get(ann["category_id"])
            if class_id is None:
                continue
            rows.append(yolo_row(ann["bbox"], image["width"], image["height"], class_id))
            class_counts[class_names[class_id]] += 1
        (out_labels / f"{src.stem}.txt").write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
        manifest_rows.append({
            "filename": src.name,
            "label_file": f"{src.stem}.txt",
            "coco_image_id": image_id,
            "annotation_count": len(rows),
            "source_file_name": image["file_name"],
        })
        exported_images += 1
        exported_boxes += len(rows)

    write_dataset_yaml(out_dir, class_names)
    with (out_dir / "conversion_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["filename", "label_file", "coco_image_id", "annotation_count", "source_file_name"])
        writer.writeheader()
        writer.writerows(manifest_rows)
    summary = {
        "source_coco": str(coco_json),
        "source_images_dir": str(images_dir),
        "output_dir": str(out_dir),
        "class_names": class_names,
        "class_counts": dict(class_counts),
        "exported_images": exported_images,
        "exported_boxes": exported_boxes,
        "missing_images": missing_images,
        "missing_images_count": len(missing_images),
        "skipped_empty_images": skipped_empty,
        "included_empty_images": sum(1 for row in manifest_rows if row["annotation_count"] == 0),
    }
    (out_dir / "conversion_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
