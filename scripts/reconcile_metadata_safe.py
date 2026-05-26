#!/usr/bin/env python3
"""Report-only or apply-safe metadata/folder reconciliation.

This script is intentionally conservative:
- it never deletes or moves image files;
- it archives only exact duplicate metadata records for the same local_path;
- same basenames in different stage folders are reported as filename collisions,
  because they may represent distinct files that both need metadata.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ModuleNotFoundError:  # Keep the script usable with system python3.
    Image = None

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOWNLOAD_LOG = PROJECT_ROOT / "data" / "metadata" / "download_log.jsonl"
CURATION_LOG = PROJECT_ROOT / "data" / "metadata" / "curation_log.jsonl"
METADATA_DIR = PROJECT_ROOT / "data" / "metadata"
IMAGE_STAGES = {
    "review": PROJECT_ROOT / "data" / "images" / "review",
    "curated": PROJECT_ROOT / "data" / "images" / "curated",
    "rejected": PROJECT_ROOT / "data" / "images" / "rejected",
}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp_path.replace(path)


def stage_from_path(path: str | None) -> str | None:
    if not path:
        return None
    parts = Path(path).parts
    if len(parts) >= 3 and parts[0] == "data" and parts[1] == "images":
        return parts[2]
    return None


def image_files() -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for stage, directory in IMAGE_STAGES.items():
        if not directory.exists():
            continue
        for path in sorted(directory.iterdir()):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
                rel_path = path.relative_to(PROJECT_ROOT).as_posix()
                found[rel_path] = {
                    "filename": path.name,
                    "stage": stage,
                    "local_path": rel_path,
                    "absolute_path": str(path),
                }
    return found


def image_stats(path: Path) -> dict[str, Any]:
    md5 = hashlib.md5(path.read_bytes()).hexdigest()
    width = None
    height = None
    if Image is not None:
        try:
            with Image.open(path) as image:
                width, height = image.size
        except Exception:
            pass
    return {
        "md5_hash": md5,
        "width": width,
        "height": height,
        "file_size_bytes": path.stat().st_size,
    }


def infer_category(filename: str, stage: str) -> str:
    lowered = filename.lower()
    if "hard_negative" in lowered or "hard-negative" in lowered:
        return "hard_negative"
    if "negative" in lowered:
        return "negative"
    if "positive" in lowered or "vape" in lowered:
        return "positive"
    return "unknown" if stage == "rejected" else "negative"


def new_orphan_record(file_info: dict[str, Any]) -> dict[str, Any]:
    stage = file_info["stage"]
    filename = file_info["filename"]
    category = infer_category(filename, stage)
    stats = image_stats(Path(file_info["absolute_path"]))
    has_vape = category == "positive"
    object_class = "vape" if has_vape else "none"
    return {
        "image_id": f"reconcile-{datetime.now(timezone.utc).timestamp():.6f}-{hashlib.md5(file_info['local_path'].encode()).hexdigest()[:8]}",
        "filename": filename,
        "query": "",
        "source_url": "",
        "local_path": file_info["local_path"],
        "category": category,
        "image_category": category,
        "object_class": object_class,
        "source_type": "web",
        "capture_type": "unknown",
        "split": None,
        "curation_stage": stage,
        "label_status": "unlabelled",
        "annotation_type": "none",
        "has_vape": has_vape,
        "num_vapes": 0,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": None,
        "viewpoint": "unknown",
        "occlusion": "unknown",
        "lighting": "unknown",
        "capture_device": None,
        "notes": "Registered by safe metadata/folder reconciliation from existing image file.",
        "surface": "unknown",
        "condition": "unknown",
        "scale_band": "unknown",
        "height_band": "unknown",
        "background_clutter": "unknown",
        "motion_blur": "unknown",
        "group_id": None,
        "synthetic_method": "none",
        "video_id": None,
        "frame_number": None,
        "frame_timestamp_ms": None,
        "phash": None,
        "duplicate_override": False,
        "reconcile_registered_orphan": True,
        **stats,
    }


def score_record(record: dict[str, Any], actual_stage: str | None) -> tuple[int, int, int, float]:
    stage_match = 2 if actual_stage and record.get("curation_stage") == actual_stage else 0
    category_known = 1 if (record.get("image_category") or record.get("category")) in {"positive", "negative", "hard_negative"} else 0
    labelled = 1 if record.get("label_status") == "labelled" else 0
    filled = sum(1 for value in record.values() if value not in (None, "", [], {}))
    try:
        timestamp = datetime.fromisoformat(str(record.get("timestamp", "")).replace("Z", "+00:00")).timestamp()
    except Exception:
        timestamp = 0.0
    return (stage_match, category_known + labelled, filled, timestamp)


def build_plan() -> dict[str, Any]:
    records = read_jsonl(DOWNLOAD_LOG)
    files = image_files()
    paths_on_disk = set(files)

    records_by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    records_by_filename: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, record in enumerate(records):
        record["_reconcile_index"] = index
        local_path = record.get("local_path")
        if local_path:
            records_by_path[local_path].append(record)
        if record.get("filename"):
            records_by_filename[record["filename"]].append(record)

    orphan_files = [
        files[path]
        for path in sorted(paths_on_disk - set(records_by_path))
    ]

    missing_file_records = [
        {
            "filename": record.get("filename"),
            "image_id": record.get("image_id"),
            "local_path": record.get("local_path"),
            "curation_stage": record.get("curation_stage"),
            "recommended_action": "leave untouched unless manually verified",
            "reason": "metadata local_path does not exist on disk",
        }
        for record in records
        if record.get("local_path") and record.get("local_path") not in paths_on_disk
    ]

    exact_duplicate_paths = []
    archive_indices: set[int] = set()
    keep_indices: set[int] = set()
    for local_path, items in sorted(records_by_path.items()):
        if len(items) <= 1:
            continue
        actual_stage = files.get(local_path, {}).get("stage") or stage_from_path(local_path)
        sorted_items = sorted(items, key=lambda row: score_record(row, actual_stage), reverse=True)
        keep = sorted_items[0]
        keep_indices.add(keep["_reconcile_index"])
        archived = sorted_items[1:]
        archive_indices.update(row["_reconcile_index"] for row in archived)
        exact_duplicate_paths.append({
            "local_path": local_path,
            "filename": keep.get("filename"),
            "actual_stage": actual_stage,
            "keep_image_id": keep.get("image_id"),
            "archive_image_ids": [row.get("image_id") for row in archived],
            "recommended_action": "archive duplicate metadata record(s); keep the best current record",
        })

    path_stage_updates = []
    update_indices: dict[int, dict[str, Any]] = {}
    for record in records:
        if record["_reconcile_index"] in archive_indices:
            continue
        local_path = record.get("local_path")
        actual_stage = files.get(local_path or "", {}).get("stage")
        if actual_stage and record.get("curation_stage") != actual_stage:
            update = {
                "curation_stage": actual_stage,
                "local_path": local_path,
            }
            update_indices[record["_reconcile_index"]] = update
            path_stage_updates.append({
                "filename": record.get("filename"),
                "image_id": record.get("image_id"),
                "local_path": local_path,
                "metadata_stage": record.get("curation_stage"),
                "actual_stage": actual_stage,
                "recommended_action": "update metadata curation_stage to match actual local_path folder",
            })

    filename_collisions = []
    for filename, items in sorted(records_by_filename.items()):
        paths = sorted({item.get("local_path") for item in items if item.get("local_path")})
        stages = sorted({stage_from_path(path) or "unknown" for path in paths})
        if len(paths) > 1:
            filename_collisions.append({
                "filename": filename,
                "paths": paths,
                "stages": stages,
                "record_count": len(items),
                "recommended_action": "document intentional cross-stage filename collision; do not archive automatically",
            })

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "report_only": True,
        "records_before": len(records),
        "files_on_disk": len(files),
        "orphan_files_without_metadata": [
            {
                **item,
                "recommended_action": "register orphan metadata because folder stage is clear",
            }
            for item in orphan_files
        ],
        "missing_file_records": missing_file_records,
        "exact_duplicate_metadata_paths": exact_duplicate_paths,
        "cross_stage_filename_collisions": filename_collisions,
        "stage_updates": path_stage_updates,
        "summary": {
            "orphan_files_without_metadata": len(orphan_files),
            "missing_file_records": len(missing_file_records),
            "exact_duplicate_metadata_paths": len(exact_duplicate_paths),
            "cross_stage_filename_collisions_documented": len(filename_collisions),
            "stage_updates": len(path_stage_updates),
            "records_to_archive": len(archive_indices),
            "orphan_records_to_register": len(orphan_files),
        },
        "_internal": {
            "archive_indices": sorted(archive_indices),
            "update_indices": update_indices,
        },
    }


def clean_record(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if key != "_reconcile_index"}


def apply_plan(plan: dict[str, Any]) -> dict[str, Any]:
    timestamp = utc_stamp()
    records = read_jsonl(DOWNLOAD_LOG)
    files = image_files()
    archive_indices = set(plan["_internal"]["archive_indices"])
    update_indices = {int(key): value for key, value in plan["_internal"]["update_indices"].items()}

    backup_path = METADATA_DIR / f"download_log.backup_before_reconcile_{timestamp}.jsonl"
    archive_path = METADATA_DIR / f"archived_reconcile_records_{timestamp}.jsonl"
    report_path = METADATA_DIR / f"reconciliation_report_{timestamp}.json"
    shutil.copy2(DOWNLOAD_LOG, backup_path)

    curation_backup_path = None
    if CURATION_LOG.exists():
        # curation_log is not edited, but keeping a same-run backup makes the
        # reconciliation audit trail self-contained.
        curation_backup_path = METADATA_DIR / f"curation_log.backup_before_reconcile_{timestamp}.jsonl"
        shutil.copy2(CURATION_LOG, curation_backup_path)

    archived = []
    kept = []
    for index, record in enumerate(records):
        record = dict(record)
        if index in archive_indices:
            archived.append({
                **record,
                "reconcile_archived_at": datetime.now(timezone.utc).isoformat(),
                "reconcile_archive_reason": "exact_duplicate_metadata_local_path",
            })
            continue
        if index in update_indices:
            record.update(update_indices[index])
            record["reconcile_stage_corrected_at"] = datetime.now(timezone.utc).isoformat()
        kept.append(record)

    for item in plan["orphan_files_without_metadata"]:
        kept.append(new_orphan_record(files[item["local_path"]]))

    write_jsonl(DOWNLOAD_LOG, kept)
    write_jsonl(archive_path, archived)

    applied = {
        **{key: value for key, value in plan.items() if key != "_internal"},
        "report_only": False,
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "records_after": len(kept),
        "records_archived": len(archived),
        "orphan_records_registered": len(plan["orphan_files_without_metadata"]),
        "download_log_backup": str(backup_path.relative_to(PROJECT_ROOT)),
        "curation_log_backup": str(curation_backup_path.relative_to(PROJECT_ROOT)) if curation_backup_path else None,
        "archive_path": str(archive_path.relative_to(PROJECT_ROOT)),
        "report_path": str(report_path.relative_to(PROJECT_ROOT)),
        "image_files_moved_or_deleted": 0,
    }
    report_path.write_text(json.dumps(applied, indent=2), encoding="utf-8")
    return applied


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Apply safe fixes after printing the plan.")
    args = parser.parse_args()

    plan = build_plan()
    printable_plan = {key: value for key, value in plan.items() if key != "_internal"}
    print(json.dumps(printable_plan, indent=2))
    if args.apply:
        print("\nApplying safe reconciliation fixes...\n")
        print(json.dumps(apply_plan(plan), indent=2))


if __name__ == "__main__":
    main()
