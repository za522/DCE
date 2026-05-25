"""
metadata.py — JSONL metadata read/write helpers.

Extended schema with optional fields for future real-world data capture
and failure-mode analysis. All optional fields default to None or "unknown" for web-scraped images.
"""

import json
import csv
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Schema definition
# ---------------------------------------------------------------------------

REQUIRED_FIELDS = {
    "image_id",
    "filename",
    "query",
    "source_url",
    "local_path",
    "category",          # Legacy field, kept for backwards compat
    "image_category",    # New standard field
    "object_class",
    "source_type",
    "capture_type",
    "curation_stage",
    "label_status",
    "annotation_type",
    "has_vape",
    "num_vapes",
    "timestamp",
}

OPTIONAL_FIELDS = {
    "split",
    "environment",
    "viewpoint",
    "occlusion",
    "lighting",
    "capture_device",
    "notes",
    "surface",
    "condition",
    "scale_band",
    "height_band",
    "background_clutter",
    "motion_blur",
    "group_id",
    "synthetic_method",
    "video_id",
    "frame_number",
    "frame_timestamp_ms",
    "md5_hash",
    "phash",
    "width",
    "height",
    "file_size_bytes",
}

ALL_FIELDS = REQUIRED_FIELDS | OPTIONAL_FIELDS

VALID_CATEGORIES = {"positive", "negative", "hard_negative"}
VALID_SOURCE_TYPES = {"web", "ground_capture", "drone_capture", "robot_capture", "synthetic"}
VALID_CURATION_STAGES = {"raw", "review", "curated", "rejected"}
VALID_LABEL_STATUSES = {"unlabelled", "needs_label", "labelled", "reviewed"}
VALID_SPLITS = {"train", "val", "test"}
VALID_OBJECT_CLASSES = {"vape", "none"}
VALID_CAPTURE_TYPES = {"product_photo", "overhead_photo", "drone_frame", "video_frame", "ground_context", "composite", "ai_generated", "unknown"}
VALID_ANNOTATION_TYPES = {"none", "bbox", "polygon", "mask", "obb"}
VALID_SURFACES = {"grass", "pavement", "gravel", "leaves", "soil", "curb", "indoor", "unknown"}
VALID_CONDITIONS = {"intact", "crushed", "dirty", "wet", "partial", "unknown"}
VALID_SCALE_BANDS = {"small", "medium", "large", "unknown"}
VALID_HEIGHT_BANDS = {"close", "low", "medium", "high", "unknown"}
VALID_BACKGROUND_CLUTTER = {"low", "medium", "high", "unknown"}
VALID_MOTION_BLUR = {"none", "low", "medium", "high", "unknown"}
VALID_SYNTHETIC_METHODS = {"none", "object_paste", "ai_generated", "style_transfer", "unknown"}


# ---------------------------------------------------------------------------
# Record creation
# ---------------------------------------------------------------------------

def create_record(
    filename: str,
    query: str,
    source_url: str,
    local_path: str,
    category: str,
    source_type: str = "web",
    curation_stage: str = "raw",
    label_status: str = "unlabelled",
    split: Optional[str] = None,
    environment: Optional[str] = None,
    viewpoint: Optional[str] = None,
    occlusion: Optional[str] = None,
    lighting: Optional[str] = None,
    capture_device: Optional[str] = None,
    notes: Optional[str] = None,
    image_id: Optional[str] = None,
    image_category: Optional[str] = None,
    object_class: Optional[str] = None,
    capture_type: str = "unknown",
    annotation_type: str = "none",
    has_vape: Optional[bool] = None,
    num_vapes: int = 0,
    surface: str = "unknown",
    condition: str = "unknown",
    scale_band: str = "unknown",
    height_band: str = "unknown",
    background_clutter: str = "unknown",
    motion_blur: str = "unknown",
    group_id: Optional[str] = None,
    synthetic_method: str = "none",
    video_id: Optional[str] = None,
    frame_number: Optional[int] = None,
    frame_timestamp_ms: Optional[float] = None,
    md5_hash: Optional[str] = None,
    phash: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    file_size_bytes: Optional[int] = None,
) -> dict[str, Any]:
    """Create a new metadata record with all fields, backward-compatible defaults."""
    # Deduce new fields from legacy arguments if not provided
    actual_image_category = image_category if image_category else category
    actual_object_class = object_class if object_class else ("vape" if actual_image_category == "positive" else "none")
    actual_has_vape = has_vape if has_vape is not None else (actual_image_category == "positive")

    return {
        "image_id": image_id or str(uuid.uuid4()),
        "filename": filename,
        "query": query,
        "source_url": source_url,
        "local_path": local_path,
        "category": actual_image_category, # Legacy, mirror image_category
        "image_category": actual_image_category,
        "object_class": actual_object_class,
        "source_type": source_type,
        "capture_type": capture_type,
        "split": split,
        "curation_stage": curation_stage,
        "label_status": label_status,
        "annotation_type": annotation_type,
        "has_vape": actual_has_vape,
        "num_vapes": num_vapes,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        # Optional fields
        "environment": environment,
        "viewpoint": viewpoint,
        "occlusion": occlusion,
        "lighting": lighting,
        "capture_device": capture_device,
        "notes": notes,
        "surface": surface,
        "condition": condition,
        "scale_band": scale_band,
        "height_band": height_band,
        "background_clutter": background_clutter,
        "motion_blur": motion_blur,
        "group_id": group_id,
        "synthetic_method": synthetic_method,
        "video_id": video_id,
        "frame_number": frame_number,
        "frame_timestamp_ms": frame_timestamp_ms,
        "md5_hash": md5_hash,
        "phash": phash,
        "width": width,
        "height": height,
        "file_size_bytes": file_size_bytes,
    }


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_record(record: dict[str, Any]) -> list[str]:
    """Validate a metadata record. Returns list of warning messages (empty = valid)."""
    warnings = []

    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in record or record[field] is None:
            warnings.append(f"Missing required field: {field}")

    # Check enum values
    if record.get("image_category") and record["image_category"] not in VALID_CATEGORIES:
        warnings.append(f"Unknown image_category: {record['image_category']}")
    if record.get("object_class") and record["object_class"] not in VALID_OBJECT_CLASSES:
        warnings.append(f"Unknown object_class: {record['object_class']}")
    if record.get("source_type") and record["source_type"] not in VALID_SOURCE_TYPES:
        warnings.append(f"Unknown source_type: {record['source_type']}")
    if record.get("capture_type") and record["capture_type"] not in VALID_CAPTURE_TYPES:
        warnings.append(f"Unknown capture_type: {record['capture_type']}")
    if record.get("curation_stage") and record["curation_stage"] not in VALID_CURATION_STAGES:
        warnings.append(f"Unknown curation_stage: {record['curation_stage']}")
    if record.get("label_status") and record["label_status"] not in VALID_LABEL_STATUSES:
        warnings.append(f"Unknown label_status: {record['label_status']}")
    if record.get("split") and record["split"] not in VALID_SPLITS:
        warnings.append(f"Unknown split: {record['split']}")
    if record.get("annotation_type") and record["annotation_type"] not in VALID_ANNOTATION_TYPES:
        warnings.append(f"Unknown annotation_type: {record['annotation_type']}")
    if record.get("surface") and record["surface"] not in VALID_SURFACES:
        warnings.append(f"Unknown surface: {record['surface']}")
    if record.get("condition") and record["condition"] not in VALID_CONDITIONS:
        warnings.append(f"Unknown condition: {record['condition']}")
    
    return warnings


# ---------------------------------------------------------------------------
# JSONL I/O
# ---------------------------------------------------------------------------

def append_record(log_path: str, record: dict[str, Any]) -> None:
    """Append a single metadata record to a JSONL file."""
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_all(log_path: str) -> list[dict[str, Any]]:
    """Load all metadata records from a JSONL file."""
    records = []
    if not os.path.exists(log_path):
        return records
    with open(log_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"  [WARN] Skipping malformed JSON on line {line_num}: {e}")
    return records


def update_record(log_path: str, image_id: str, updates: dict[str, Any]) -> bool:
    """
    Update a single record in-place by image_id.
    Rewrites the entire file. If you have many updates, use update_records_batch.
    Returns True if the record was found and updated.
    """
    return update_records_batch(log_path, {image_id: updates})


def update_records_batch(log_path: str, updates_by_id: dict[str, dict[str, Any]]) -> bool:
    """
    Update multiple records in a single file rewrite.
    updates_by_id: mapping of image_id -> dict of fields to update.
    Returns True if AT LEAST ONE record was successfully found and updated.
    """
    if not updates_by_id:
        return False

    records = load_all(log_path)
    found_any = False
    
    for record in records:
        img_id = record.get("image_id")
        if img_id in updates_by_id:
            record.update(updates_by_id[img_id])
            found_any = True

    if found_any:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        # Write to a temporary file first, then atomically replace
        tmp_path = log_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        os.replace(tmp_path, log_path)

    return found_any


def find_record(log_path: str, filename: str) -> Optional[dict[str, Any]]:
    """Find a record by filename. Returns the first match or None."""
    for record in load_all(log_path):
        if record.get("filename") == filename:
            return record
    return None


def find_records_by_field(log_path: str, field: str, value: Any) -> list[dict[str, Any]]:
    """Find all records matching a specific field value."""
    results = []
    for record in load_all(log_path):
        if record.get(field) == value:
            results.append(record)
    return results


def to_csv(log_path: str, csv_path: str, columns: Optional[list[str]] = None) -> int:
    """
    Export JSONL metadata to CSV.
    Returns the number of records written.
    """
    records = load_all(log_path)
    if not records:
        return 0

    if columns is None:
        columns = sorted(ALL_FIELDS)

    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            writer.writerow(record)

    return len(records)
