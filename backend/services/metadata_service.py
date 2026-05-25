from __future__ import annotations

from typing import Any
from collections import Counter, defaultdict

from src.metadata import load_all, update_record, update_records_batch

from .project import configured_path, load_settings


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

FIELD_SETTING_KEYS = {
    "surface": "valid_surfaces",
    "lighting": None,
    "occlusion": None,
    "background_clutter": "valid_background_clutter",
    "condition": "valid_conditions",
    "scale_band": "valid_scale_bands",
    "viewpoint": None,
    "motion_blur": "valid_motion_blur",
}

DEFAULT_FIELD_OPTIONS = {
    "lighting": ["daylight", "overcast", "dusk", "shadow", "artificial", "unknown"],
    "occlusion": ["none", "partial", "heavy", "unknown"],
    "viewpoint": ["top_down", "oblique", "ground_level", "unknown"],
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


def is_unknown_value(value: Any) -> bool:
    return value in (None, "", "unknown", "Unknown")


def metadata_field_options() -> dict[str, list[str]]:
    settings = load_settings()
    options: dict[str, list[str]] = {}
    for field in sorted(FAILURE_MODE_FIELDS):
        setting_key = FIELD_SETTING_KEYS.get(field)
        values = settings.get(setting_key, []) if setting_key else DEFAULT_FIELD_OPTIONS.get(field, [])
        if "unknown" not in values:
            values = [*values, "unknown"]
        options[field] = list(dict.fromkeys(values))
    return options


def validate_metadata_updates(updates: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    options = metadata_field_options()
    valid: dict[str, Any] = {}
    errors: list[str] = []
    for key, value in updates.items():
        if key not in FAILURE_MODE_FIELDS:
            errors.append(f"{key} is not an editable failure-mode field")
            continue
        if value not in options[key]:
            errors.append(f"{key}={value!r} is invalid; expected one of {options[key]}")
            continue
        valid[key] = value
    return valid, errors


def metadata_coverage() -> dict[str, Any]:
    records = load_records()
    fields = sorted(FAILURE_MODE_FIELDS)

    def summarize(subset: list[dict[str, Any]]) -> dict[str, Any]:
        total = len(subset)
        field_summary: dict[str, Any] = {}
        for field in fields:
            values = [record.get(field, "unknown") or "unknown" for record in subset]
            known = sum(1 for value in values if not is_unknown_value(value))
            unknown = total - known
            field_summary[field] = {
                "total": total,
                "known": known,
                "unknown": unknown,
                "coverage": (known / total) if total else 0.0,
                "distribution": dict(sorted(Counter(values).items())),
            }
        return field_summary

    by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    curated_positives: list[dict[str, Any]] = []
    for record in records:
        category = record.get("image_category", record.get("category", "unknown"))
        by_category[category].append(record)
        if record.get("curation_stage") == "curated" and category == "positive":
            curated_positives.append(record)

    return {
        "fields": fields,
        "options": metadata_field_options(),
        "all": summarize(records),
        "by_image_category": {category: summarize(items) for category, items in sorted(by_category.items())},
        "curated_positives": summarize(curated_positives),
        "counts": {
            "all": len(records),
            "curated_positives": len(curated_positives),
            "by_image_category": {category: len(items) for category, items in sorted(by_category.items())},
        },
    }


def batch_update_metadata(filenames: list[str], updates: dict[str, Any], overwrite: bool = False) -> dict[str, Any]:
    valid_updates, errors = validate_metadata_updates(updates)
    if errors:
        return {"ok": False, "errors": errors}
    if not valid_updates:
        return {"ok": False, "errors": ["No valid metadata fields supplied"]}

    records = records_by_filename()
    updates_by_id: dict[str, dict[str, Any]] = {}
    skipped: dict[str, list[str]] = {}
    missing: list[str] = []

    for filename in filenames:
        record = records.get(filename)
        if not record:
            missing.append(filename)
            continue
        record_updates: dict[str, Any] = {}
        skipped_fields: list[str] = []
        for field, value in valid_updates.items():
            if overwrite or is_unknown_value(record.get(field)):
                record_updates[field] = value
            else:
                skipped_fields.append(field)
        if record_updates:
            updates_by_id[record["image_id"]] = record_updates
        if skipped_fields:
            skipped[filename] = skipped_fields

    updated = update_records_batch(metadata_log_path(), updates_by_id)
    return {
        "ok": True,
        "updated": updated,
        "requested_count": len(filenames),
        "updated_count": len(updates_by_id),
        "skipped_count": len(skipped),
        "missing_count": len(missing),
        "updates": valid_updates,
        "overwrite": overwrite,
        "skipped": skipped,
        "missing": missing,
    }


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
