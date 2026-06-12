#!/usr/bin/env python3
"""Freeze and audit the current class-aware real-image annotation pool.

This script is a V4 checkpoint utility. It treats the active curated positive
and hard-negative records as one real-image pool, while preserving their source
metadata for later reporting and split decisions.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime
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
    return load_settings().get("paths", {}).get(key, default)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def yolo_line_from_coco_bbox(bbox: list[float], width: int, height: int, class_id: int) -> str:
    x, y, w, h = [float(value) for value in bbox]
    x_center = (x + (w / 2.0)) / width
    y_center = (y + (h / 2.0)) / height
    norm_w = w / width
    norm_h = h / height
    values = [
        max(0.0, min(1.0, x_center)),
        max(0.0, min(1.0, y_center)),
        max(0.0, min(1.0, norm_w)),
        max(0.0, min(1.0, norm_h)),
    ]
    return f"{class_id} " + " ".join(f"{value:.6f}" for value in values)


def category_maps(coco: dict[str, Any]) -> tuple[dict[int, int], dict[int, str], list[str]]:
    categories = sorted(coco.get("categories", []), key=lambda item: int(item.get("id", 0)))
    if not categories:
        categories = [{"id": 1, "name": "vape"}, {"id": 2, "name": "lighter"}]
    coco_to_yolo = {int(category["id"]): index for index, category in enumerate(categories)}
    category_names = {int(category["id"]): str(category.get("name") or f"class_{index}") for index, category in enumerate(categories)}
    class_names = [category_names[int(category["id"])] for category in categories]
    return coco_to_yolo, category_names, class_names


def infer_group_key(filename: str, record: dict[str, Any]) -> str:
    explicit = record.get("group_id") or record.get("scene_group") or record.get("station_id")
    if explicit:
        return str(explicit)
    batch = record.get("batch_id") or record.get("upload_batch_id") or "unknown_batch"
    timestamp = record.get("timestamp") or ""
    if timestamp:
        minute = timestamp[:16]
        return f"{batch}|minute:{minute}"
    match = re.search(r"upload_image_(\d{8})_(\d{4})", filename)
    if match:
        return f"{batch}|minute:{match.group(1)}_{match.group(2)}"
    return f"{batch}|file:{filename}"


def split_groups(
    group_rows: dict[str, list[dict[str, Any]]],
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
    seed: int = 42,
) -> dict[str, str]:
    group_items = list(group_rows.items())
    rng = random.Random(seed)
    rng.shuffle(group_items)
    total_images = sum(len(rows) for _, rows in group_items)
    targets = {
        "train": total_images * ratios[0],
        "val": total_images * ratios[1],
        "test": total_images * ratios[2],
    }
    split_counts = {"train": 0, "val": 0, "test": 0}
    assignments: dict[str, str] = {}
    for group_key, rows in sorted(group_items, key=lambda item: len(item[1]), reverse=True):
        deficits = {split: targets[split] - split_counts[split] for split in split_counts}
        split = max(deficits, key=deficits.get)
        assignments[group_key] = split
        split_counts[split] += len(rows)
    return assignments


def write_dataset_yaml(path: Path, export_root: Path, class_names: list[str]) -> None:
    lines = [
        f"path: {export_root.resolve()}",
        "train: all/images",
        "val: all/images",
        "test: all/images",
        f"nc: {len(class_names)}",
        "names:",
        *[f"  {index}: {name}" for index, name in enumerate(class_names)],
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze/audit/export the current real annotated pool.")
    parser.add_argument("--coco-json", default=configured_path("coco_master", "data/annotations/coco_master_highres.json"))
    parser.add_argument("--metadata-jsonl", default=configured_path("download_log", "data/metadata/download_log.jsonl"))
    parser.add_argument("--curated-dir", default=configured_path("curated_dir", "data/images/curated"))
    parser.add_argument("--originals-dir", default=configured_path("originals_dir", "data/images/originals"))
    parser.add_argument("--output-root", default="data/freezes")
    parser.add_argument("--export-root", default="data/yolo_export")
    parser.add_argument("--name", default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    freeze_name = args.name or f"current_real_pool_{timestamp}"
    freeze_dir = PROJECT_ROOT / args.output_root / freeze_name
    export_dir = PROJECT_ROOT / args.export_root / freeze_name
    report_dir = freeze_dir / "reports"
    backup_dir = freeze_dir / "backups"
    manifest_dir = freeze_dir / "manifests"
    yolo_images_dir = export_dir / "all" / "images"
    yolo_labels_dir = export_dir / "all" / "labels"

    for directory in (report_dir, backup_dir, manifest_dir, yolo_images_dir, yolo_labels_dir):
        directory.mkdir(parents=True, exist_ok=True)

    coco_path = PROJECT_ROOT / args.coco_json
    metadata_path = PROJECT_ROOT / args.metadata_jsonl
    curated_dir = PROJECT_ROOT / args.curated_dir
    originals_dir = PROJECT_ROOT / args.originals_dir
    if not coco_path.exists():
        raise SystemExit(f"COCO master not found: {coco_path}")
    if not metadata_path.exists():
        raise SystemExit(f"Metadata JSONL not found: {metadata_path}")

    shutil.copy2(coco_path, backup_dir / coco_path.name)
    shutil.copy2(metadata_path, backup_dir / metadata_path.name)

    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    records = load_jsonl(metadata_path)
    records_by_filename = {record.get("filename"): record for record in records if record.get("filename")}
    coco_to_yolo, category_names, class_names = category_maps(coco)

    images_by_id = {int(image["id"]): image for image in coco.get("images", [])}
    image_by_filename = {image.get("file_name"): image for image in coco.get("images", [])}
    anns_by_image: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ann in coco.get("annotations", []):
        anns_by_image[int(ann["image_id"])].append(ann)

    active_rows: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    dim_counter: Counter[str] = Counter()
    category_counter: Counter[str] = Counter()
    class_counter: Counter[str] = Counter()
    source_counter: Counter[str] = Counter()
    status_counter: Counter[str] = Counter()
    group_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for filename, record in sorted(records_by_filename.items()):
        image_category = record.get("image_category") or record.get("category") or "unknown"
        curation_stage = record.get("curation_stage") or "unknown"
        if curation_stage != "curated" or image_category not in {"positive", "hard_negative"}:
            continue
        curated_path = curated_dir / filename
        original_path = originals_dir / filename
        active_path = original_path if original_path.exists() else curated_path
        image = image_by_filename.get(filename)
        annotations = anns_by_image.get(int(image["id"]), []) if image else []
        class_counts = Counter(category_names.get(int(ann.get("category_id", -1)), f"unknown_{ann.get('category_id')}") for ann in annotations)
        for class_name, count in class_counts.items():
            class_counter[class_name] += count
        category_counter[image_category] += 1
        source_counter[str(record.get("source_type") or "unknown")] += 1
        status_counter[str(record.get("label_status") or "unknown")] += 1

        if not image:
            warnings.append({"filename": filename, "warning": "active_metadata_missing_from_coco"})
            width = record.get("width") or ""
            height = record.get("height") or ""
        else:
            width = int(image.get("width") or record.get("width") or 0)
            height = int(image.get("height") or record.get("height") or 0)
            if width <= 0 or height <= 0:
                warnings.append({"filename": filename, "warning": "missing_or_invalid_dimensions"})
            dim_counter[f"{width}x{height}"] += 1

        if not active_path.exists():
            warnings.append({"filename": filename, "warning": "missing_image_file"})
        if not annotations:
            warnings.append({"filename": filename, "warning": "active_real_image_has_no_annotations"})

        group_key = infer_group_key(filename, record)
        row = {
            "filename": filename,
            "image_category": image_category,
            "curation_stage": curation_stage,
            "label_status": record.get("label_status") or "",
            "source_type": record.get("source_type") or "",
            "capture_type": record.get("capture_type") or "",
            "batch_id": record.get("batch_id") or record.get("upload_batch_id") or "",
            "group_key": group_key,
            "width": width,
            "height": height,
            "annotation_count": len(annotations),
            "num_vapes": class_counts.get("vape", 0),
            "num_lighters": class_counts.get("lighter", 0),
            "surface": record.get("surface") or "",
            "scale_band": record.get("scale_band") or "",
            "height_band": record.get("height_band") or "",
            "image_md5": md5(active_path) if active_path.exists() else "",
            "active_image_path": active_path.relative_to(PROJECT_ROOT).as_posix() if active_path.exists() else "",
        }
        active_rows.append(row)
        group_rows[group_key].append(row)

    split_assignment = split_groups(group_rows, seed=args.seed)
    for row in active_rows:
        row["proposed_split"] = split_assignment.get(row["group_key"], "")

    duplicate_hash_rows = []
    hash_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in active_rows:
        if row["image_md5"]:
            hash_groups[row["image_md5"]].append(row)
    for image_hash, rows in hash_groups.items():
        if len(rows) > 1:
            duplicate_hash_rows.append({
                "image_md5": image_hash,
                "count": len(rows),
                "filenames": ";".join(row["filename"] for row in rows),
            })

    split_counts = Counter(row["proposed_split"] for row in active_rows)
    split_class_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in active_rows:
        split_class_counts[row["proposed_split"]]["images"] += 1
        split_class_counts[row["proposed_split"]]["vape_boxes"] += int(row["num_vapes"])
        split_class_counts[row["proposed_split"]]["lighter_boxes"] += int(row["num_lighters"])

    manifest_fields = [
        "filename",
        "image_category",
        "curation_stage",
        "label_status",
        "source_type",
        "capture_type",
        "batch_id",
        "group_key",
        "proposed_split",
        "width",
        "height",
        "annotation_count",
        "num_vapes",
        "num_lighters",
        "surface",
        "scale_band",
        "height_band",
        "image_md5",
        "active_image_path",
    ]
    write_csv(manifest_dir / "current_real_annotated_pool_manifest.csv", active_rows, manifest_fields)
    write_csv(report_dir / "warnings.csv", warnings, ["filename", "warning"])
    write_csv(report_dir / "duplicate_exact_hashes.csv", duplicate_hash_rows, ["image_md5", "count", "filenames"])

    summary_rows = [
        {"metric": "active_real_images", "value": len(active_rows)},
        {"metric": "active_real_annotations", "value": sum(int(row["annotation_count"]) for row in active_rows)},
        {"metric": "vape_boxes", "value": class_counter.get("vape", 0)},
        {"metric": "lighter_boxes", "value": class_counter.get("lighter", 0)},
        {"metric": "group_count", "value": len(group_rows)},
        {"metric": "exact_duplicate_hash_groups", "value": len(duplicate_hash_rows)},
        {"metric": "warnings", "value": len(warnings)},
    ]
    for category, count in sorted(category_counter.items()):
        summary_rows.append({"metric": f"image_category.{category}", "value": count})
    for source, count in sorted(source_counter.items()):
        summary_rows.append({"metric": f"source_type.{source}", "value": count})
    for status, count in sorted(status_counter.items()):
        summary_rows.append({"metric": f"label_status.{status}", "value": count})
    for dim, count in dim_counter.most_common():
        summary_rows.append({"metric": f"dimension.{dim}", "value": count})
    for split, count in sorted(split_counts.items()):
        summary_rows.append({"metric": f"proposed_split.{split}.images", "value": count})
    write_csv(report_dir / "summary.csv", summary_rows, ["metric", "value"])

    split_summary_rows = []
    for split in ("train", "val", "test"):
        counts = split_class_counts.get(split, Counter())
        split_summary_rows.append({
            "split": split,
            "images": counts.get("images", 0),
            "vape_boxes": counts.get("vape_boxes", 0),
            "lighter_boxes": counts.get("lighter_boxes", 0),
        })
    write_csv(report_dir / "proposed_split_summary.csv", split_summary_rows, ["split", "images", "vape_boxes", "lighter_boxes"])

    # Export unsplit YOLO pool from the current active real images.
    annotations_by_filename = {
        image.get("file_name"): anns_by_image.get(int(image["id"]), [])
        for image in coco.get("images", [])
    }
    exported_images = 0
    exported_boxes = 0
    export_manifest_rows = []
    for row in active_rows:
        src = PROJECT_ROOT / row["active_image_path"] if row["active_image_path"] else None
        if not src or not src.exists() or src.suffix.lower() not in IMAGE_EXTS:
            export_manifest_rows.append({**row, "export_status": "missing_image"})
            continue
        image = image_by_filename.get(row["filename"])
        if not image:
            export_manifest_rows.append({**row, "export_status": "missing_coco_image"})
            continue
        width = int(image.get("width") or 0)
        height = int(image.get("height") or 0)
        anns = annotations_by_filename.get(row["filename"], [])
        dst_image = yolo_images_dir / row["filename"]
        dst_label = yolo_labels_dir / f"{src.stem}.txt"
        shutil.copy2(src, dst_image)
        label_lines = []
        for ann in anns:
            category_id = int(ann.get("category_id", 1))
            if category_id not in coco_to_yolo:
                continue
            label_lines.append(yolo_line_from_coco_bbox(ann["bbox"], width, height, coco_to_yolo[category_id]))
        dst_label.write_text(("\n".join(label_lines) + "\n") if label_lines else "", encoding="utf-8")
        exported_images += 1
        exported_boxes += len(label_lines)
        export_manifest_rows.append({
            **row,
            "export_status": "exported",
            "yolo_image": dst_image.relative_to(PROJECT_ROOT).as_posix(),
            "yolo_label": dst_label.relative_to(PROJECT_ROOT).as_posix(),
        })
    write_csv(export_dir / "export_manifest.csv", export_manifest_rows, manifest_fields + ["export_status", "yolo_image", "yolo_label"])
    write_dataset_yaml(export_dir / "dataset.yaml", export_dir, class_names)

    report_md = freeze_dir / "CURRENT_REAL_POOL_FREEZE_REPORT.md"
    split_lines = "\n".join(
        f"| {row['split']} | {row['images']} | {row['vape_boxes']} | {row['lighter_boxes']} |"
        for row in split_summary_rows
    )
    dim_lines = "\n".join(f"- `{dim}`: {count}" for dim, count in dim_counter.most_common(10))
    report_md.write_text(
        f"""# Current Real Pool Freeze Report

Generated: {datetime.now().isoformat(timespec="seconds")}

This checkpoint combines active curated `positive` and `hard_negative` records
as one class-aware real-image pool. The original categories are retained in the
manifest for reporting and leakage checks.

## Summary

- Active real images: {len(active_rows)}
- Active real annotations: {sum(int(row["annotation_count"]) for row in active_rows)}
- Vape boxes: {class_counter.get("vape", 0)}
- Lighter boxes: {class_counter.get("lighter", 0)}
- Source categories: {dict(category_counter)}
- Exact duplicate hash groups: {len(duplicate_hash_rows)}
- Warnings: {len(warnings)}

## Image Dimensions

{dim_lines}

## Proposed Split Protocol

The split proposal is group-aware. It uses explicit `group_id`, `scene_group`,
or `station_id` when present; otherwise it falls back to batch plus timestamp
minute as a conservative near-duplicate grouping heuristic. This is a protocol
proposal for the current audited baseline, not the final V4 split.

| Split | Images | Vape boxes | Lighter boxes |
|:--|--:|--:|--:|
{split_lines}

## YOLO Export

- Export root: `{export_dir.relative_to(PROJECT_ROOT)}`
- Images exported: {exported_images}
- Boxes exported: {exported_boxes}
- YAML classes:

```yaml
names:
  0: {class_names[0] if len(class_names) > 0 else "vape"}
  1: {class_names[1] if len(class_names) > 1 else "lighter"}
```

## Artifacts

- Backed up COCO: `{(backup_dir / coco_path.name).relative_to(PROJECT_ROOT)}`
- Backed up metadata: `{(backup_dir / metadata_path.name).relative_to(PROJECT_ROOT)}`
- Pool manifest: `{(manifest_dir / "current_real_annotated_pool_manifest.csv").relative_to(PROJECT_ROOT)}`
- Summary CSV: `{(report_dir / "summary.csv").relative_to(PROJECT_ROOT)}`
- Warnings CSV: `{(report_dir / "warnings.csv").relative_to(PROJECT_ROOT)}`
- Proposed split summary: `{(report_dir / "proposed_split_summary.csv").relative_to(PROJECT_ROOT)}`
- YOLO dataset YAML: `{(export_dir / "dataset.yaml").relative_to(PROJECT_ROOT)}`
""",
        encoding="utf-8",
    )

    print("Current real pool freeze complete.")
    print(f"Freeze directory: {freeze_dir.relative_to(PROJECT_ROOT)}")
    print(f"YOLO export: {export_dir.relative_to(PROJECT_ROOT)}")
    print(f"Active real images: {len(active_rows)}")
    print(f"Active real annotations: {sum(int(row['annotation_count']) for row in active_rows)}")
    print(f"Vape boxes: {class_counter.get('vape', 0)}")
    print(f"Lighter boxes: {class_counter.get('lighter', 0)}")
    print(f"Warnings: {len(warnings)}")


if __name__ == "__main__":
    main()
