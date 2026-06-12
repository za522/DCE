#!/usr/bin/env python3
"""Freeze, audit, split and export the final V4 real-image dataset.

The split policy is deliberately conservative:
- old audited V3 real images are train/val candidates only;
- the new 2026-06-10 daylight batch supplies the official held-out test set;
- new-batch split decisions are made by sequential capture blocks rather than
  individual images, reducing near-duplicate leakage when explicit scene IDs
  were not collected.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
V4_BATCH_ID = "v4_real_daylight_expansion_20260610"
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
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def category_maps(coco: dict[str, Any]) -> tuple[dict[int, int], dict[int, str], list[str]]:
    categories = sorted(coco.get("categories", []), key=lambda item: int(item.get("id", 0)))
    if not categories:
        categories = [{"id": 1, "name": "vape"}, {"id": 2, "name": "lighter"}]
    coco_to_yolo = {int(category["id"]): index for index, category in enumerate(categories)}
    category_names = {int(category["id"]): str(category.get("name") or f"class_{index}") for index, category in enumerate(categories)}
    class_names = [category_names[int(category["id"])] for category in categories]
    return coco_to_yolo, category_names, class_names


def yolo_line_from_coco_bbox(bbox: list[float], width: int, height: int, class_id: int) -> str:
    x, y, w, h = [float(value) for value in bbox]
    x_center = (x + (w / 2.0)) / width
    y_center = (y + (h / 2.0)) / height
    values = [
        max(0.0, min(1.0, x_center)),
        max(0.0, min(1.0, y_center)),
        max(0.0, min(1.0, w / width)),
        max(0.0, min(1.0, h / height)),
    ]
    return f"{class_id} " + " ".join(f"{value:.6f}" for value in values)


def v4_sequence_index(filename: str) -> int | None:
    match = re.search(r"v4_real_daylight_expansion_20260610_(\d+)_", filename)
    return int(match.group(1)) if match else None


def group_key(filename: str, record: dict[str, Any], block_size: int) -> str:
    explicit = record.get("scene_group") or record.get("station_id") or record.get("group_id")
    if explicit:
        return str(explicit)
    if record.get("upload_batch_id") == V4_BATCH_ID:
        index = v4_sequence_index(filename)
        block = (max(index or 1, 1) - 1) // block_size
        return f"{V4_BATCH_ID}|block:{block:03d}"
    batch = record.get("upload_batch_id") or record.get("batch_id") or "unknown_batch"
    timestamp = record.get("timestamp") or ""
    if timestamp:
        return f"{batch}|minute:{timestamp[:16]}"
    return f"{batch}|file:{filename}"


def split_group_rows(
    groups: dict[str, list[dict[str, Any]]],
    target_images: int,
    seed: int,
    target_vape: int | None = None,
    target_lighter: int | None = None,
) -> set[str]:
    """Pick groups up to a target while preserving deterministic randomness.

    The scoring balances image count and the two class counts. This keeps the
    held-out subsets useful for both the primary vape class and the auxiliary
    lighter/confuser class without splitting near-duplicate capture blocks.
    """
    rng = random.Random(seed)
    remaining = list(groups.items())
    rng.shuffle(remaining)
    target_vape = target_vape or 0
    target_lighter = target_lighter or 0
    selected: set[str] = set()
    selected_images = 0
    selected_vape = 0
    selected_lighter = 0

    def group_counts(rows: list[dict[str, Any]]) -> tuple[int, int, int]:
        return (
            len(rows),
            sum(int(row["num_vapes"]) for row in rows),
            sum(int(row["num_lighters"]) for row in rows),
        )

    def score(rows: list[dict[str, Any]]) -> float:
        images, vape, lighter = group_counts(rows)
        next_images = selected_images + images
        next_vape = selected_vape + vape
        next_lighter = selected_lighter + lighter
        image_term = abs(next_images - target_images) / max(target_images, 1)
        vape_term = abs(next_vape - target_vape) / max(target_vape, 1) if target_vape else 0
        lighter_term = abs(next_lighter - target_lighter) / max(target_lighter, 1) if target_lighter else 0
        overshoot = max(0, next_images - target_images) / max(target_images, 1)
        return (image_term * 2.0) + vape_term + lighter_term + (overshoot * 1.5)

    while remaining and selected_images < target_images:
        best_index, (best_key, best_rows) = min(enumerate(remaining), key=lambda item: score(item[1][1]))
        images, vape, lighter = group_counts(best_rows)
        selected.add(best_key)
        selected_images += images
        selected_vape += vape
        selected_lighter += lighter
        remaining.pop(best_index)
        if selected_images >= target_images:
            break
    return selected


def write_dataset_yaml(path: Path, export_root: Path, class_names: list[str]) -> None:
    lines = [
        f"path: {export_root.resolve()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        f"nc: {len(class_names)}",
        "names:",
        *[f"  {index}: {name}" for index, name in enumerate(class_names)],
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Finalise the V4 real class-aware dataset.")
    parser.add_argument("--name", default="v4_real_final_20260610")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--v4-block-size", type=int, default=10)
    parser.add_argument("--coco-json", default=configured_path("coco_master", "data/annotations/coco_master_highres.json"))
    parser.add_argument("--metadata-jsonl", default=configured_path("download_log", "data/metadata/download_log.jsonl"))
    parser.add_argument("--curated-dir", default=configured_path("curated_dir", "data/images/curated"))
    parser.add_argument("--originals-dir", default=configured_path("originals_dir", "data/images/originals"))
    parser.add_argument("--freeze-root", default="data/freezes")
    parser.add_argument("--export-root", default="data/yolo_export")
    args = parser.parse_args()

    coco_path = PROJECT_ROOT / args.coco_json
    metadata_path = PROJECT_ROOT / args.metadata_jsonl
    curated_dir = PROJECT_ROOT / args.curated_dir
    originals_dir = PROJECT_ROOT / args.originals_dir
    freeze_dir = PROJECT_ROOT / args.freeze_root / args.name
    export_dir = PROJECT_ROOT / args.export_root / args.name
    backup_dir = freeze_dir / "backups"
    report_dir = freeze_dir / "reports"
    manifest_dir = freeze_dir / "manifests"
    if freeze_dir.exists():
        shutil.rmtree(freeze_dir)
    if export_dir.exists():
        shutil.rmtree(export_dir)
    for directory in (backup_dir, report_dir, manifest_dir, export_dir):
        directory.mkdir(parents=True, exist_ok=True)

    shutil.copy2(coco_path, backup_dir / coco_path.name)
    shutil.copy2(metadata_path, backup_dir / metadata_path.name)

    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    records = load_jsonl(metadata_path)
    records_by_filename = {record["filename"]: record for record in records if record.get("filename")}
    coco_to_yolo, category_names, class_names = category_maps(coco)
    images_by_filename = {image.get("file_name"): image for image in coco.get("images", [])}
    filename_by_image_id = {int(image["id"]): image.get("file_name") for image in coco.get("images", [])}
    anns_by_filename: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ann in coco.get("annotations", []):
        filename = filename_by_image_id.get(int(ann.get("image_id", -1)))
        if filename:
            anns_by_filename[filename].append(ann)

    rows: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for filename, record in sorted(records_by_filename.items()):
        image_category = record.get("image_category") or record.get("category")
        if record.get("curation_stage") != "curated" or image_category not in {"positive", "hard_negative"}:
            continue
        image = images_by_filename.get(filename)
        annotations = anns_by_filename.get(filename, [])
        original_path = originals_dir / filename
        curated_path = curated_dir / filename
        image_path = original_path if original_path.exists() else curated_path
        if not image:
            warnings.append({"filename": filename, "warning": "missing_coco_image"})
            continue
        if not image_path.exists():
            warnings.append({"filename": filename, "warning": "missing_image_file"})
            continue
        if image_path.suffix.lower() not in IMAGE_EXTS:
            warnings.append({"filename": filename, "warning": "unsupported_image_extension"})
            continue
        class_counts = Counter(category_names.get(int(ann.get("category_id", -1)), "unknown") for ann in annotations)
        if not annotations:
            warnings.append({"filename": filename, "warning": "active_image_has_no_annotations"})
        source_pool = "new_v4_daylight" if record.get("upload_batch_id") == V4_BATCH_ID else "audited_old_v3_real"
        key = group_key(filename, record, args.v4_block_size)
        row = {
            "filename": filename,
            "source_pool": source_pool,
            "image_category": image_category,
            "batch_id": record.get("upload_batch_id") or record.get("batch_id") or "",
            "group_key": key,
            "width": int(image.get("width") or 0),
            "height": int(image.get("height") or 0),
            "annotation_count": len(annotations),
            "num_vapes": class_counts.get("vape", 0),
            "num_lighters": class_counts.get("lighter", 0),
            "active_image_path": image_path.relative_to(PROJECT_ROOT).as_posix(),
            "surface": record.get("surface") or "",
            "lighting": record.get("lighting") or "",
            "occlusion": record.get("occlusion") or "",
            "background_clutter": record.get("background_clutter") or "",
            "motion_blur": record.get("motion_blur") or "",
        }
        rows.append(row)
        groups[key].append(row)

    total_images = len(rows)
    test_target = round(total_images * args.test_ratio)
    val_target = round(total_images * args.val_ratio)
    v4_groups = {key: group for key, group in groups.items() if any(row["source_pool"] == "new_v4_daylight" for row in group)}
    v4_totals = {
        "images": sum(len(group) for group in v4_groups.values()),
        "vape": sum(int(row["num_vapes"]) for group in v4_groups.values() for row in group),
        "lighter": sum(int(row["num_lighters"]) for group in v4_groups.values() for row in group),
    }
    test_groups = split_group_rows(
        v4_groups,
        test_target,
        args.seed,
        target_vape=round(v4_totals["vape"] * (test_target / max(v4_totals["images"], 1))),
        target_lighter=round(v4_totals["lighter"] * (test_target / max(v4_totals["images"], 1))),
    )
    remaining_groups = {key: group for key, group in groups.items() if key not in test_groups}
    remaining_totals = {
        "images": sum(len(group) for group in remaining_groups.values()),
        "vape": sum(int(row["num_vapes"]) for group in remaining_groups.values() for row in group),
        "lighter": sum(int(row["num_lighters"]) for group in remaining_groups.values() for row in group),
    }
    # Keep validation source-aware too: after the new-batch test groups are held
    # out, validation should still include a meaningful share of new daylight
    # images rather than becoming an old-V3-only tuning set.
    remaining_new_groups = {
        key: group for key, group in remaining_groups.items()
        if any(row["source_pool"] == "new_v4_daylight" for row in group)
    }
    remaining_old_groups = {
        key: group for key, group in remaining_groups.items()
        if key not in remaining_new_groups
    }
    remaining_new_images = sum(len(group) for group in remaining_new_groups.values())
    remaining_old_images = sum(len(group) for group in remaining_old_groups.values())
    val_new_target = round(val_target * (remaining_new_images / max(remaining_totals["images"], 1)))
    val_old_target = max(0, val_target - val_new_target)

    def target_for(groups_subset: dict[str, list[dict[str, Any]]], image_target: int, class_name: str) -> int:
        images = sum(len(group) for group in groups_subset.values())
        boxes = sum(int(row[f"num_{class_name}"]) for group in groups_subset.values() for row in group)
        return round(boxes * (image_target / max(images, 1)))

    val_groups = set()
    val_groups.update(split_group_rows(
        remaining_new_groups,
        val_new_target,
        args.seed + 1,
        target_vape=target_for(remaining_new_groups, val_new_target, "vapes"),
        target_lighter=target_for(remaining_new_groups, val_new_target, "lighters"),
    ))
    val_groups.update(split_group_rows(
        remaining_old_groups,
        val_old_target,
        args.seed + 2,
        target_vape=target_for(remaining_old_groups, val_old_target, "vapes"),
        target_lighter=target_for(remaining_old_groups, val_old_target, "lighters"),
    ))

    for row in rows:
        if row["group_key"] in test_groups:
            row["split"] = "test"
        elif row["group_key"] in val_groups:
            row["split"] = "val"
        else:
            row["split"] = "train"

    manifest_fields = [
        "filename",
        "split",
        "source_pool",
        "image_category",
        "batch_id",
        "group_key",
        "width",
        "height",
        "annotation_count",
        "num_vapes",
        "num_lighters",
        "surface",
        "lighting",
        "occlusion",
        "background_clutter",
        "motion_blur",
        "active_image_path",
    ]
    write_csv(manifest_dir / "v4_real_final_manifest.csv", rows, manifest_fields)
    write_csv(report_dir / "warnings.csv", warnings, ["filename", "warning"])

    split_summary: list[dict[str, Any]] = []
    for split in ("train", "val", "test"):
        split_rows = [row for row in rows if row["split"] == split]
        split_summary.append({
            "split": split,
            "images": len(split_rows),
            "vape_boxes": sum(int(row["num_vapes"]) for row in split_rows),
            "lighter_boxes": sum(int(row["num_lighters"]) for row in split_rows),
            "old_v3_images": sum(1 for row in split_rows if row["source_pool"] == "audited_old_v3_real"),
            "new_v4_images": sum(1 for row in split_rows if row["source_pool"] == "new_v4_daylight"),
            "groups": len({row["group_key"] for row in split_rows}),
        })
    write_csv(report_dir / "split_summary.csv", split_summary, list(split_summary[0].keys()))

    source_summary: list[dict[str, Any]] = []
    for source_pool in sorted({row["source_pool"] for row in rows}):
        source_rows = [row for row in rows if row["source_pool"] == source_pool]
        source_summary.append({
            "source_pool": source_pool,
            "images": len(source_rows),
            "vape_boxes": sum(int(row["num_vapes"]) for row in source_rows),
            "lighter_boxes": sum(int(row["num_lighters"]) for row in source_rows),
        })
    write_csv(report_dir / "source_summary.csv", source_summary, list(source_summary[0].keys()))

    dimension_summary = Counter(f"{row['width']}x{row['height']}" for row in rows)
    write_csv(
        report_dir / "dimension_summary.csv",
        [{"dimension": key, "images": value} for key, value in dimension_summary.most_common()],
        ["dimension", "images"],
    )

    for split in ("train", "val", "test"):
        (export_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (export_dir / "labels" / split).mkdir(parents=True, exist_ok=True)

    export_rows: list[dict[str, Any]] = []
    exported_boxes = 0
    for row in rows:
        split = row["split"]
        src_image = PROJECT_ROOT / row["active_image_path"]
        dst_image = export_dir / "images" / split / row["filename"]
        dst_label = export_dir / "labels" / split / f"{Path(row['filename']).stem}.txt"
        shutil.copy2(src_image, dst_image)
        image = images_by_filename[row["filename"]]
        width = int(image.get("width") or row["width"])
        height = int(image.get("height") or row["height"])
        label_lines = []
        for ann in anns_by_filename.get(row["filename"], []):
            category_id = int(ann.get("category_id", 1))
            if category_id not in coco_to_yolo:
                continue
            label_lines.append(yolo_line_from_coco_bbox(ann["bbox"], width, height, coco_to_yolo[category_id]))
        dst_label.write_text(("\n".join(label_lines) + "\n") if label_lines else "", encoding="utf-8")
        exported_boxes += len(label_lines)
        export_rows.append({
            **row,
            "yolo_image": dst_image.relative_to(PROJECT_ROOT).as_posix(),
            "yolo_label": dst_label.relative_to(PROJECT_ROOT).as_posix(),
            "exported_boxes": len(label_lines),
        })
    write_csv(export_dir / "export_manifest.csv", export_rows, manifest_fields + ["yolo_image", "yolo_label", "exported_boxes"])
    write_dataset_yaml(export_dir / "dataset.yaml", export_dir, class_names)

    split_lines = "\n".join(
        f"| {row['split']} | {row['images']} | {row['vape_boxes']} | {row['lighter_boxes']} | {row['old_v3_images']} | {row['new_v4_images']} | {row['groups']} |"
        for row in split_summary
    )
    source_lines = "\n".join(
        f"| {row['source_pool']} | {row['images']} | {row['vape_boxes']} | {row['lighter_boxes']} |"
        for row in source_summary
    )
    report = f"""# V4 Real Dataset Finalisation Report

Generated: {datetime.now().isoformat(timespec="seconds")}

This checkpoint freezes the completed class-aware real-image dataset after the
V4 daylight expansion annotation pass. The official held-out test subset is
drawn only from the new daylight batch to avoid mixing old V3 scene families
with train/validation.

## Source Summary

| Source pool | Images | Vape boxes | Lighter boxes |
|:--|--:|--:|--:|
{source_lines}

## Split Summary

| Split | Images | Vape boxes | Lighter boxes | Old V3 images | New V4 images | Groups |
|:--|--:|--:|--:|--:|--:|--:|
{split_lines}

## Export

- Export root: `{export_dir.relative_to(PROJECT_ROOT)}`
- Images exported: {len(export_rows)}
- Boxes exported: {exported_boxes}
- Warnings: {len(warnings)}

```yaml
names:
  0: {class_names[0] if len(class_names) > 0 else "vape"}
  1: {class_names[1] if len(class_names) > 1 else "lighter"}
```

## Artifacts

- COCO backup: `{(backup_dir / coco_path.name).relative_to(PROJECT_ROOT)}`
- Metadata backup: `{(backup_dir / metadata_path.name).relative_to(PROJECT_ROOT)}`
- Manifest: `{(manifest_dir / "v4_real_final_manifest.csv").relative_to(PROJECT_ROOT)}`
- Split summary: `{(report_dir / "split_summary.csv").relative_to(PROJECT_ROOT)}`
- Dataset YAML: `{(export_dir / "dataset.yaml").relative_to(PROJECT_ROOT)}`
"""
    (freeze_dir / "V4_REAL_DATASET_FINALISATION_REPORT.md").write_text(report, encoding="utf-8")

    print("V4 real dataset finalisation complete.")
    print(f"Freeze directory: {freeze_dir.relative_to(PROJECT_ROOT)}")
    print(f"YOLO export: {export_dir.relative_to(PROJECT_ROOT)}")
    print(f"Images exported: {len(export_rows)}")
    print(f"Boxes exported: {exported_boxes}")
    print(f"Warnings: {len(warnings)}")
    for row in split_summary:
        print(f"{row['split']}: {row['images']} images, {row['vape_boxes']} vape, {row['lighter_boxes']} lighter")


if __name__ == "__main__":
    main()
