#!/usr/bin/env python3
"""Build an aggregated vape-only YOLO pool from external COCO datasets.

This is intentionally separate from UAVape's real COCO annotations. It reads
external COCO exports, keeps only category IDs that mean "vape", remaps them to
one YOLO class:

    0 = vape

The script also normalizes filenames to ASCII-safe generated names and skips
exact duplicate images by image-byte MD5.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass(frozen=True)
class SourceSpec:
    name: str
    root: Path
    vape_category_ids: set[int]
    coco_json: Path
    images_dir: Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        action="append",
        required=True,
        help=(
            "Source in the form name=/path/to/dataset.coco:category_id[,category_id]. "
            "The script expects train/_annotations.coco.json and train/images beside it."
        ),
    )
    parser.add_argument("--out", required=True, help="Output YOLO pool directory.")
    parser.add_argument("--force", action="store_true", help="Overwrite the output directory if it exists.")
    return parser.parse_args()


def slugify(value: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9]+", "_", value.strip().lower()).strip("_")
    return safe or "external"


def parse_source(value: str) -> SourceSpec:
    if "=" not in value:
        raise SystemExit(f"--source must be name=/path:ids, got: {value}")
    name, rest = value.split("=", 1)
    path_text, sep, id_text = rest.rpartition(":")
    if not sep:
        raise SystemExit(f"--source must include vape category ids after ':', got: {value}")
    try:
        vape_ids = {int(part.strip()) for part in id_text.split(",") if part.strip()}
    except ValueError as exc:
        raise SystemExit(f"Invalid category id list in --source: {value}") from exc
    if not vape_ids:
        raise SystemExit(f"No vape category ids supplied in --source: {value}")

    root = Path(path_text).expanduser().resolve()
    coco_json = root / "train" / "_annotations.coco.json"
    images_dir = root / "train"
    if not coco_json.exists():
        raise SystemExit(f"COCO file not found: {coco_json}")
    if not images_dir.exists():
        raise SystemExit(f"Images directory not found: {images_dir}")
    return SourceSpec(slugify(name), root, vape_ids, coco_json, images_dir)


def file_md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_lookup(images_dir: Path) -> dict[str, Path]:
    lookup: dict[str, Path] = {}
    for path in images_dir.iterdir():
        if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
            lookup[path.name] = path
            lookup[unicodedata.normalize("NFC", path.name)] = path
            lookup[unicodedata.normalize("NFD", path.name)] = path
    return lookup


def yolo_row(bbox: list[float], width: float, height: float) -> str | None:
    x, y, w, h = [float(value) for value in bbox]
    x = max(0.0, min(x, width))
    y = max(0.0, min(y, height))
    w = max(0.0, min(w, width - x))
    h = max(0.0, min(h, height - y))
    if width <= 0 or height <= 0 or w <= 0 or h <= 0:
        return None
    cx = (x + w / 2.0) / width
    cy = (y + h / 2.0) / height
    return f"0 {cx:.6f} {cy:.6f} {w / width:.6f} {h / height:.6f}"


def write_dataset_yaml(out_dir: Path) -> None:
    (out_dir / "dataset.yaml").write_text(
        "\n".join(
            [
                f"path: {out_dir.resolve()}",
                "train: images",
                "val: images",
                "test: images",
                "nc: 1",
                "names:",
                "  0: vape",
                "",
            ]
        ),
        encoding="utf-8",
    )


def build_source(source: SourceSpec, out_dir: Path, seen_md5: dict[str, str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    coco = json.loads(source.coco_json.read_text(encoding="utf-8"))
    images = {image["id"]: image for image in coco.get("images", [])}
    categories = {category["id"]: category.get("name", str(category["id"])) for category in coco.get("categories", [])}
    anns_by_image: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for ann in coco.get("annotations", []):
        if "bbox" in ann:
            anns_by_image[ann["image_id"]].append(ann)

    disk_lookup = image_lookup(source.images_dir)
    rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()

    for image_id, image in sorted(images.items(), key=lambda item: str(item[0])):
        anns = anns_by_image.get(image_id, [])
        kept_anns = [ann for ann in anns if int(ann["category_id"]) in source.vape_category_ids]
        dropped_anns = [ann for ann in anns if int(ann["category_id"]) not in source.vape_category_ids]
        if not kept_anns:
            counts["skipped_no_vape"] += 1
            continue

        src = (
            disk_lookup.get(image["file_name"])
            or disk_lookup.get(unicodedata.normalize("NFC", image["file_name"]))
            or disk_lookup.get(unicodedata.normalize("NFD", image["file_name"]))
        )
        if not src:
            counts["missing_image"] += 1
            rows.append(
                {
                    "source_name": source.name,
                    "source_root": str(source.root),
                    "original_filename": image["file_name"],
                    "output_filename": "",
                    "label_filename": "",
                    "coco_image_id": image_id,
                    "md5": "",
                    "width": image.get("width", ""),
                    "height": image.get("height", ""),
                    "kept_vape_boxes": len(kept_anns),
                    "dropped_non_vape_boxes": len(dropped_anns),
                    "dropped_class_names": "|".join(sorted({categories.get(ann["category_id"], str(ann["category_id"])) for ann in dropped_anns})),
                    "mixed_classes": bool(dropped_anns),
                    "decision": "missing_image",
                }
            )
            continue

        digest = file_md5(src)
        if digest in seen_md5:
            counts["duplicate_skipped"] += 1
            rows.append(
                {
                    "source_name": source.name,
                    "source_root": str(source.root),
                    "original_filename": image["file_name"],
                    "output_filename": seen_md5[digest],
                    "label_filename": "",
                    "coco_image_id": image_id,
                    "md5": digest,
                    "width": image["width"],
                    "height": image["height"],
                    "kept_vape_boxes": len(kept_anns),
                    "dropped_non_vape_boxes": len(dropped_anns),
                    "dropped_class_names": "|".join(sorted({categories.get(ann["category_id"], str(ann["category_id"])) for ann in dropped_anns})),
                    "mixed_classes": bool(dropped_anns),
                    "decision": "duplicate_skipped",
                }
            )
            continue

        yolo_rows = []
        for ann in kept_anns:
            row = yolo_row(ann["bbox"], float(image["width"]), float(image["height"]))
            if row:
                yolo_rows.append(row)
        if not yolo_rows:
            counts["skipped_invalid_bbox"] += 1
            continue

        output_stem = f"{source.name}_{len(seen_md5) + 1:06d}_{digest[:10]}"
        output_filename = f"{output_stem}{src.suffix.lower()}"
        label_filename = f"{output_stem}.txt"
        shutil.copy2(src, out_dir / "images" / output_filename)
        (out_dir / "labels" / label_filename).write_text("\n".join(yolo_rows) + "\n", encoding="utf-8")
        seen_md5[digest] = output_filename

        counts["kept_images"] += 1
        counts["kept_vape_boxes"] += len(yolo_rows)
        counts["dropped_non_vape_boxes"] += len(dropped_anns)
        counts["mixed_images_kept"] += int(bool(dropped_anns))
        counts["non_ascii_filenames_normalized"] += int(not image["file_name"].isascii())
        for ann in kept_anns:
            category_counts[categories.get(ann["category_id"], str(ann["category_id"]))] += 1

        rows.append(
            {
                "source_name": source.name,
                "source_root": str(source.root),
                "original_filename": image["file_name"],
                "output_filename": output_filename,
                "label_filename": label_filename,
                "coco_image_id": image_id,
                "md5": digest,
                "width": image["width"],
                "height": image["height"],
                "kept_vape_boxes": len(yolo_rows),
                "dropped_non_vape_boxes": len(dropped_anns),
                "dropped_class_names": "|".join(sorted({categories.get(ann["category_id"], str(ann["category_id"])) for ann in dropped_anns})),
                "mixed_classes": bool(dropped_anns),
                "decision": "kept",
            }
        )

    summary = {
        "source_name": source.name,
        "source_root": str(source.root),
        "vape_category_ids": sorted(source.vape_category_ids),
        "category_names": {str(key): value for key, value in categories.items()},
        "input_images": len(images),
        "input_annotations": len(coco.get("annotations", [])),
        "kept_category_counts": dict(category_counts),
        **dict(counts),
    }
    return rows, summary


def main() -> int:
    args = parse_args()
    sources = [parse_source(value) for value in args.source]
    out_dir = Path(args.out).expanduser().resolve()
    if out_dir.exists():
        if not args.force:
            raise SystemExit(f"{out_dir} already exists. Pass --force to overwrite.")
        shutil.rmtree(out_dir)
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    (out_dir / "labels").mkdir(parents=True, exist_ok=True)

    manifest_rows: list[dict[str, Any]] = []
    source_summaries = []
    seen_md5: dict[str, str] = {}
    for source in sources:
        rows, summary = build_source(source, out_dir, seen_md5)
        manifest_rows.extend(rows)
        source_summaries.append(summary)

    fieldnames = [
        "source_name",
        "source_root",
        "original_filename",
        "output_filename",
        "label_filename",
        "coco_image_id",
        "md5",
        "width",
        "height",
        "kept_vape_boxes",
        "dropped_non_vape_boxes",
        "dropped_class_names",
        "mixed_classes",
        "decision",
    ]
    with (out_dir / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)

    write_dataset_yaml(out_dir)
    kept_images = sum(1 for row in manifest_rows if row["decision"] == "kept")
    kept_boxes = sum(int(row["kept_vape_boxes"]) for row in manifest_rows if row["decision"] == "kept")
    summary = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "output_dir": str(out_dir),
        "class_mapping": {"0": "vape"},
        "dedupe": "exact image-byte MD5; first copy kept",
        "filename_policy": "ASCII-safe generated filenames: source_index_hash.ext",
        "kept_images": kept_images,
        "kept_vape_boxes": kept_boxes,
        "duplicates_skipped": sum(1 for row in manifest_rows if row["decision"] == "duplicate_skipped"),
        "missing_images": sum(1 for row in manifest_rows if row["decision"] == "missing_image"),
        "mixed_images_kept": sum(1 for row in manifest_rows if row["decision"] == "kept" and row["mixed_classes"]),
        "source_summaries": source_summaries,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
