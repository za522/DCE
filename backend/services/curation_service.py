from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from src.metadata import update_record

from .image_service import curated_dir, rejected_dir, review_dir
from .metadata_service import get_record_by_filename, metadata_log_path
from .project import PROJECT_ROOT, configured_path


ImageCategory = Literal["positive", "negative", "hard_negative"]


def curation_log_path() -> Path:
    return configured_path("curation_log", "data/metadata/curation_log.jsonl")


def _safe_review_path(filename: str) -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    path = review_dir() / filename
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def _safe_curated_path(filename: str) -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    path = curated_dir() / filename
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def _log_action(filename: str, action: str, reviewer: str, extra: dict[str, Any] | None = None) -> None:
    path = curation_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "filename": filename,
        "action": action,
        "reviewer": reviewer,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if extra:
        record.update(extra)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _move_from_review(filename: str, destination: Path) -> Path:
    source = _safe_review_path(filename)
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / source.name
    if target.exists():
        raise FileExistsError(f"Destination already exists: {target}")
    shutil.move(str(source), str(target))
    return target


def _update_record(filename: str, updates: dict[str, Any]) -> bool:
    record = get_record_by_filename(filename)
    if not record:
        return False
    return update_record(metadata_log_path(), record["image_id"], updates)


def approve_review_image(filename: str, image_category: ImageCategory, reviewer: str | None = None) -> dict[str, Any]:
    if image_category not in {"positive", "negative", "hard_negative"}:
        raise ValueError("image_category must be positive, negative, or hard_negative")

    target = _move_from_review(filename, curated_dir())
    is_positive = image_category == "positive"
    updates = {
        "curation_stage": "curated",
        "local_path": os.path.relpath(target, PROJECT_ROOT),
        "category": image_category,
        "image_category": image_category,
        "object_class": "vape" if is_positive else "none",
        "has_vape": is_positive,
        "label_status": "needs_label" if is_positive else "reviewed",
        "annotation_type": "none",
        "num_vapes": 0,
    }
    metadata_updated = _update_record(filename, updates)
    updated_record = get_record_by_filename(filename)
    _log_action(
        filename,
        "approved",
        reviewer or os.environ.get("USER", "react_ui"),
        {"image_category": image_category, "destination": "curated"},
    )
    return {
        "filename": filename,
        "action": "approved",
        "image_category": image_category,
        "destination": str(target),
        "metadata_updated": metadata_updated,
        "metadata": updated_record,
    }


def reject_review_image(filename: str, reviewer: str | None = None) -> dict[str, Any]:
    target = _move_from_review(filename, rejected_dir())
    updates = {
        "curation_stage": "rejected",
        "local_path": os.path.relpath(target, PROJECT_ROOT),
    }
    metadata_updated = _update_record(filename, updates)
    updated_record = get_record_by_filename(filename)
    _log_action(
        filename,
        "rejected",
        reviewer or os.environ.get("USER", "react_ui"),
        {"destination": "rejected"},
    )
    return {
        "filename": filename,
        "action": "rejected",
        "destination": str(target),
        "metadata_updated": metadata_updated,
        "metadata": updated_record,
    }


def reclassify_curated_image(
    filename: str,
    image_category: Literal["positive", "negative", "hard_negative", "reject"],
    reviewer: str | None = None,
) -> dict[str, Any]:
    if image_category not in {"positive", "negative", "hard_negative", "reject"}:
        raise ValueError("image_category must be positive, negative, hard_negative, or reject")

    source = _safe_curated_path(filename)
    from .coco_service import remove_annotations_for_filename

    annotation_result = remove_annotations_for_filename(filename) if image_category != "positive" else {"removed": 0}
    if image_category == "reject":
        rejected_dir().mkdir(parents=True, exist_ok=True)
        target = rejected_dir() / source.name
        if target.exists():
            raise FileExistsError(f"Destination already exists: {target}")
        shutil.move(str(source), str(target))
        updates = {
            "curation_stage": "rejected",
            "local_path": os.path.relpath(target, PROJECT_ROOT),
            "category": "negative",
            "image_category": "negative",
            "object_class": "none",
            "has_vape": False,
            "label_status": "reviewed",
            "annotation_type": "none",
            "num_vapes": 0,
        }
        destination = "rejected"
        action = "reclassified_rejected"
    else:
        is_positive = image_category == "positive"
        updates = {
            "curation_stage": "curated",
            "local_path": os.path.relpath(source, PROJECT_ROOT),
            "category": image_category,
            "image_category": image_category,
            "object_class": "vape" if is_positive else "none",
            "has_vape": is_positive,
            "label_status": "needs_label" if is_positive else "reviewed",
            "annotation_type": "none",
            "num_vapes": 0,
        }
        destination = "curated"
        action = "reclassified"

    metadata_updated = _update_record(filename, updates)
    updated_record = get_record_by_filename(filename)
    _log_action(
        filename,
        action,
        reviewer or os.environ.get("USER", "react_ui"),
        {
            "image_category": image_category,
            "destination": destination,
            "removed_annotations": annotation_result.get("removed", 0),
        },
    )
    return {
        "filename": filename,
        "action": action,
        "image_category": image_category,
        "destination": destination,
        "metadata_updated": metadata_updated,
        "metadata": updated_record,
        "annotations_removed": annotation_result.get("removed", 0),
    }
