from __future__ import annotations

from typing import Any

from src.metadata import load_all, update_record

from .project import configured_path


FAILURE_MODE_FIELDS = {
    "surface",
    "lighting",
    "occlusion",
    "background_clutter",
    "condition",
    "scale_band",
    "viewpoint",
    "motion_blur",
}


def metadata_log_path() -> str:
    return str(configured_path("download_log", "data/metadata/download_log.jsonl"))


def load_records() -> list[dict[str, Any]]:
    return load_all(metadata_log_path())


def records_by_filename() -> dict[str, dict[str, Any]]:
    return {r.get("filename"): r for r in load_records() if r.get("filename")}


def get_record_by_filename(filename: str) -> dict[str, Any] | None:
    return records_by_filename().get(filename)


def update_metadata_for_filename(filename: str, updates: dict[str, Any]) -> bool:
    record = get_record_by_filename(filename)
    if not record:
        return False
    return update_record(metadata_log_path(), record["image_id"], updates)


def sync_from_annotation_count(filename: str, count: int, annotation_types: list[str]) -> None:
    record = get_record_by_filename(filename)
    if not record:
        return
    is_positive = record.get("image_category", record.get("category")) == "positive"
    update_metadata_for_filename(filename, {
        "num_vapes": count,
        "has_vape": bool(count) or is_positive,
        "label_status": "labelled" if count > 0 else ("needs_label" if is_positive else "unlabelled"),
        "annotation_type": annotation_types if annotation_types else "none",
    })
