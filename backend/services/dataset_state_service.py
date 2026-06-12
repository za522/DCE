from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .coco_service import load_coco_master
from .image_service import curated_dir, list_image_files, rejected_dir, review_dir
from .metadata_service import load_records
from .project import PROJECT_ROOT, configured_path


CATEGORIES = ["positive", "negative", "hard_negative"]
RECOMMENDED_RATIOS = {"positive": 0.65, "hard_negative": 0.25, "negative": 0.10}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _file_count(directory: Path) -> int:
    return len(list_image_files(directory))


def _folder_filenames(directory: Path) -> set[str]:
    return {path.name for path in list_image_files(directory)}


def _stage_files() -> dict[str, set[str]]:
    return {
        "review": _folder_filenames(review_dir()),
        "curated": _folder_filenames(curated_dir()),
        "rejected": _folder_filenames(rejected_dir()),
    }


def _stage_file_paths() -> dict[str, str]:
    paths: dict[str, str] = {}
    for stage, directory in {
        "review": review_dir(),
        "curated": curated_dir(),
        "rejected": rejected_dir(),
    }.items():
        for path in list_image_files(directory):
            try:
                rel_path = path.relative_to(PROJECT_ROOT).as_posix()
            except ValueError:
                rel_path = str(path)
            paths[rel_path] = stage
    return paths


def _sum_runs(runs: list[dict[str, Any]], key: str) -> int:
    return sum(int((run.get("summary") or {}).get(key, 0) or 0) for run in runs)


def _yolo_label_counts() -> dict[str, int]:
    labels_dir = PROJECT_ROOT / "data" / "yolo_export" / "all" / "labels"
    files = list(labels_dir.glob("**/*.txt")) if labels_dir.exists() else []
    boxes = 0
    for path in files:
        try:
            boxes += sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
        except OSError:
            continue
    return {"yolo_label_file_count": len(files), "yolo_bbox_count": boxes}


def _yolo_label_exists(filename: str) -> bool:
    label_path = PROJECT_ROOT / "data" / "yolo_export" / "all" / "labels" / f"{Path(filename).stem}.txt"
    return label_path.exists()


def _status_from_artifact(path: Path) -> str:
    return "last artifact exists" if path.exists() else "not run or no artifact"


def _active_record(record: dict[str, Any], stage: str, filenames: set[str]) -> bool:
    return record.get("curation_stage") == stage and record.get("filename") in filenames


def dataset_state() -> dict[str, Any]:
    records = load_records()
    records_by_filename = {record.get("filename"): record for record in records if record.get("filename")}

    files_by_stage = _stage_files()
    review_files = files_by_stage["review"]
    curated_files = files_by_stage["curated"]
    rejected_files = files_by_stage["rejected"]

    scrape_runs_path = configured_path("scrape_runs_log", "data/metadata/scrape_runs.jsonl")
    scrape_runs = _read_jsonl(scrape_runs_path)
    last_run = scrape_runs[-1] if scrape_runs else None
    last_summary = (last_run or {}).get("summary") or {}

    metadata_review = [r for r in records if r.get("curation_stage") == "review"]
    metadata_curated = [r for r in records if r.get("curation_stage") == "curated"]
    metadata_rejected = [r for r in records if r.get("curation_stage") == "rejected"]

    active_review = [r for r in metadata_review if r.get("filename") in review_files]
    active_curated = [r for r in metadata_curated if r.get("filename") in curated_files]
    active_rejected = [r for r in metadata_rejected if r.get("filename") in rejected_files]

    curated_by_category = Counter((r.get("image_category") or r.get("category") or "unknown") for r in active_curated)
    review_by_category = Counter((r.get("image_category") or r.get("category") or "unknown") for r in active_review)
    rejected_by_category = Counter((r.get("image_category") or r.get("category") or "unknown") for r in active_rejected)

    curated_positive_count = curated_by_category["positive"]
    curated_negative_count = curated_by_category["negative"]
    curated_hard_negative_count = curated_by_category["hard_negative"]

    dataset_total = curated_positive_count + curated_negative_count + curated_hard_negative_count
    ratios = {
        "positive_ratio": (curated_positive_count / dataset_total) if dataset_total else 0.0,
        "negative_ratio": (curated_negative_count / dataset_total) if dataset_total else 0.0,
        "hard_negative_ratio": (curated_hard_negative_count / dataset_total) if dataset_total else 0.0,
    }

    needed_to_target = {
        category: max(0, int(round(RECOMMENDED_RATIOS[category] * dataset_total)) - {
            "positive": curated_positive_count,
            "negative": curated_negative_count,
            "hard_negative": curated_hard_negative_count,
        }[category])
        for category in CATEGORIES
    }

    coco = load_coco_master()
    coco_filename_by_id = {image.get("id"): image.get("file_name") for image in coco.get("images", [])}
    annotation_counts_by_filename: Counter[str] = Counter()
    for ann in coco.get("annotations", []):
        filename = coco_filename_by_id.get(ann.get("image_id"))
        if filename:
            annotation_counts_by_filename[filename] += 1

    curated_positive_files = {
        record.get("filename")
        for record in active_curated
        if (record.get("image_category") or record.get("category")) == "positive"
    }
    annotated_positive_images = sum(1 for filename in curated_positive_files if annotation_counts_by_filename[filename] > 0)
    unannotated_positive_images = max(0, curated_positive_count - annotated_positive_images)

    coco_missing_curated = sorted(
        filename
        for filename in {image.get("file_name") for image in coco.get("images", []) if image.get("file_name")}
        if filename not in curated_files
    )
    coco_non_curated_positive = sorted(
        filename
        for filename in annotation_counts_by_filename
        if filename not in curated_positive_files
    )

    warnings: list[dict[str, Any]] = []
    if len(metadata_review) != len(review_files):
        warnings.append({
            "level": "warning",
            "code": "review_metadata_folder_mismatch",
            "message": f"Metadata has {len(metadata_review)} review record(s), but review folder has {len(review_files)} file(s).",
            "metadata_count": len(metadata_review),
            "folder_count": len(review_files),
        })
    if len(metadata_curated) != len(curated_files):
        warnings.append({
            "level": "warning",
            "code": "curated_metadata_folder_mismatch",
            "message": f"Metadata has {len(metadata_curated)} curated record(s), but curated folder has {len(curated_files)} file(s).",
            "metadata_count": len(metadata_curated),
            "folder_count": len(curated_files),
        })
    if len(metadata_rejected) != len(rejected_files):
        warnings.append({
            "level": "warning",
            "code": "rejected_metadata_folder_mismatch",
            "message": f"Metadata has {len(metadata_rejected)} rejected record(s), but rejected folder has {len(rejected_files)} file(s).",
            "metadata_count": len(metadata_rejected),
            "folder_count": len(rejected_files),
        })
    if coco_missing_curated:
        warnings.append({
            "level": "warning",
            "code": "coco_images_missing_from_curated_folder",
            "message": f"{len(coco_missing_curated)} COCO image record(s) are missing from the curated folder.",
            "filenames": coco_missing_curated[:20],
        })
    if coco_non_curated_positive:
        warnings.append({
            "level": "warning",
            "code": "coco_annotations_not_curated_positive",
            "message": f"{len(coco_non_curated_positive)} annotated image(s) are not active curated positives.",
            "filenames": coco_non_curated_positive[:20],
        })
    if last_summary.get("accepted_into_review", 0) and not active_review:
        warnings.append({
            "level": "info",
            "code": "last_run_accepted_but_review_empty",
            "message": "The last scrape run accepted images into Review historically, but the current Review queue is empty. They were likely curated or rejected after the run.",
            "last_run_accepted_into_review": last_summary.get("accepted_into_review", 0),
            "current_review_queue_count": len(active_review),
        })

    yolo = _yolo_label_counts()
    if yolo["yolo_label_file_count"] == 0 and yolo["yolo_bbox_count"] == 0:
        warnings.append({
            "level": "info",
            "code": "yolo_export_zero_labels",
            "message": "YOLO annotation pool currently has 0 label files / 0 boxes. Run COCO -> YOLO Export after accepting annotations.",
        })

    return {
        "collect": {
            "last_run_id": (last_run or {}).get("run_id"),
            "last_run_urls_found": int(last_summary.get("urls_found", 0) or 0),
            "last_run_downloaded": int(last_summary.get("downloaded", 0) or 0),
            "last_run_failed": int(last_summary.get("failed", 0) or 0),
            "last_run_accepted_into_review": int(last_summary.get("accepted_into_review", 0) or 0),
            "last_run_duplicates_skipped": int(last_summary.get("duplicates_skipped", 0) or 0),
            "last_run_weak_warnings": int(last_summary.get("weak_signal_warnings", 0) or 0),
            "total_scrape_runs": len(scrape_runs),
            "total_urls_found_across_runs": _sum_runs(scrape_runs, "urls_found"),
            "total_downloaded_across_runs": _sum_runs(scrape_runs, "downloaded"),
            "total_accepted_into_review_across_runs": _sum_runs(scrape_runs, "accepted_into_review"),
            "total_duplicates_skipped_across_runs": _sum_runs(scrape_runs, "duplicates_skipped"),
            "current_review_queue_count": len(active_review),
        },
        "review": {
            "review_queue_count": len(active_review),
            "curated_count": len(active_curated),
            "rejected_count": len(active_rejected),
            "curated_positive_count": curated_positive_count,
            "curated_negative_count": curated_negative_count,
            "curated_hard_negative_count": curated_hard_negative_count,
            "review_by_category": dict(review_by_category),
            "curated_by_category": dict(curated_by_category),
            "rejected_by_category": dict(rejected_by_category),
            "folder_counts": {
                "review": len(review_files),
                "curated": len(curated_files),
                "rejected": len(rejected_files),
            },
            "metadata_stage_counts": {
                "review": len(metadata_review),
                "curated": len(metadata_curated),
                "rejected": len(metadata_rejected),
            },
        },
        "composition": {
            "dataset_total": dataset_total,
            "positive_count": curated_positive_count,
            "negative_count": curated_negative_count,
            "hard_negative_count": curated_hard_negative_count,
            **ratios,
            "recommended_ratios": {
                "positive": 0.65,
                "hard_negative": 0.25,
                "negative": 0.10,
            },
            "needed_to_target": needed_to_target,
        },
        "annotation": {
            "curated_positive_count": curated_positive_count,
            "annotated_positive_images": annotated_positive_images,
            "unannotated_positive_images": unannotated_positive_images,
            "images_needing_annotation": unannotated_positive_images,
            "total_coco_annotations": len(coco.get("annotations", [])),
        },
        "coco": {
            "coco_images": len(coco.get("images", [])),
            "coco_annotations": len(coco.get("annotations", [])),
            "images_with_annotations": len(annotation_counts_by_filename),
            "annotation_counts_by_filename": dict(annotation_counts_by_filename),
            "definition": {
                "coco_images": "number of image entries registered in coco_master.json",
                "coco_annotations": "number of accepted object annotations in coco_master.json",
            },
        },
        "audit_export": {
            "last_annotation_audit_status": _status_from_artifact(PROJECT_ROOT / "data" / "metadata" / "annotation_audit.json"),
            "last_duplicate_audit_status": _status_from_artifact(PROJECT_ROOT / "data" / "metadata" / "duplicate_report.csv"),
            "last_yolo_export_status": _status_from_artifact(PROJECT_ROOT / "data" / "yolo_export" / "dataset.yaml"),
            **yolo,
            "yolo_zero_warning": yolo["yolo_label_file_count"] == 0 and yolo["yolo_bbox_count"] == 0,
        },
        "consistency_warnings": warnings,
    }


def _batch_key(record: dict[str, Any]) -> tuple[str, str, str]:
    upload_batch_id = record.get("upload_batch_id") or record.get("batch_id")
    if upload_batch_id:
        if str(upload_batch_id).startswith("upload_video_"):
            return ("upload_video", str(upload_batch_id), f"Video upload {str(upload_batch_id).replace('upload_video_', '')}")
        return ("upload_photo", str(upload_batch_id), f"Photo upload {str(upload_batch_id).replace('upload_photo_', '')}")
    if record.get("source_type") == "web":
        query = record.get("query") or "unknown query"
        return ("scrape", str(query), f"Scrape: {query}")
    source_type = record.get("source_type") or "unknown"
    return ("source", str(source_type), str(source_type).replace("_", " ").title())


def _average(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _metadata_batch_metrics(filenames: list[str]) -> dict[str, Any]:
    from .metadata_suggestion_service import REVIEW_FIELDS, review_log_path, suggestion_log_path

    filename_set = set(filenames)
    latest_suggestions: dict[str, dict[str, Any]] = {}
    for row in _read_jsonl(suggestion_log_path()):
        filename = row.get("filename")
        if filename in filename_set and row.get("status") == "suggested":
            latest_suggestions[filename] = row

    confidences_by_field: dict[str, list[float]] = defaultdict(list)
    value_counts_by_field: dict[str, Counter[str]] = defaultdict(Counter)
    low_confidence_counts: Counter[str] = Counter()
    for suggestion in latest_suggestions.values():
        for field, detail in (suggestion.get("fields") or {}).items():
            if field not in REVIEW_FIELDS or not isinstance(detail, dict):
                continue
            confidence = detail.get("confidence")
            if isinstance(confidence, int | float):
                confidences_by_field[field].append(float(confidence))
                if float(confidence) < float(suggestion.get("confidence_threshold") or 0.65):
                    low_confidence_counts[field] += 1
            value_counts_by_field[field][str(detail.get("value") or "unknown")] += 1

    latest_review_rows: dict[tuple[str, str], dict[str, Any]] = {}
    for row in _read_jsonl(review_log_path()):
        filename = row.get("filename")
        field = row.get("field")
        if filename in filename_set and field:
            latest_review_rows[(filename, field)] = row
    review_rows = list(latest_review_rows.values())
    reviewed_by_field: Counter[str] = Counter()
    changed_by_field: Counter[str] = Counter()
    unchanged_by_field: Counter[str] = Counter()
    correction_pairs_by_field: dict[str, Counter[str]] = defaultdict(Counter)
    examples: list[dict[str, Any]] = []
    for row in review_rows:
        field = row.get("field") or "unknown"
        reviewed_by_field[field] += 1
        changed = row.get("accepted_unchanged") is False
        if changed:
            changed_by_field[field] += 1
            pair = f"{row.get('ai_suggested_value', 'unknown')} -> {row.get('human_final_value', 'unknown')}"
            correction_pairs_by_field[field][pair] += 1
            if len(examples) < 12:
                examples.append({
                    "filename": row.get("filename"),
                    "field": field,
                    "ai_suggested_value": row.get("ai_suggested_value"),
                    "human_final_value": row.get("human_final_value"),
                    "ai_confidence": row.get("ai_confidence"),
                })
        else:
            unchanged_by_field[field] += 1

    confidence_values = [
        value
        for values in confidences_by_field.values()
        for value in values
    ]
    correction_total = sum(changed_by_field.values())
    reviewed_total = sum(reviewed_by_field.values())

    fields: dict[str, Any] = {}
    for field in sorted(set(REVIEW_FIELDS) | set(confidences_by_field) | set(reviewed_by_field)):
        reviewed = reviewed_by_field[field]
        changed = changed_by_field[field]
        confidences = confidences_by_field[field]
        fields[field] = {
            "suggested": sum(value_counts_by_field[field].values()),
            "reviewed": reviewed,
            "changed": changed,
            "unchanged": unchanged_by_field[field],
            "correction_rate": changed / reviewed if reviewed else None,
            "agreement_rate": unchanged_by_field[field] / reviewed if reviewed else None,
            "avg_confidence": _average(confidences),
            "low_confidence": low_confidence_counts[field],
            "value_distribution": dict(value_counts_by_field[field].most_common()),
            "correction_pairs": dict(correction_pairs_by_field[field].most_common(6)),
        }

    return {
        "suggested_images": len(latest_suggestions),
        "suggested_field_count": sum(len((row.get("fields") or {})) for row in latest_suggestions.values()),
        "review_rows": reviewed_total,
        "changed_rows": correction_total,
        "unchanged_rows": reviewed_total - correction_total,
        "avg_confidence": _average(confidence_values),
        "correction_rate": correction_total / reviewed_total if reviewed_total else None,
        "agreement_rate": (reviewed_total - correction_total) / reviewed_total if reviewed_total else None,
        "fields": fields,
        "changed_fields_ranked": changed_by_field.most_common(),
        "correction_examples": examples,
    }


def batch_validation_summaries() -> dict[str, Any]:
    from .annotation_session_service import iter_annotation_sessions
    from .metadata_suggestion_service import metadata_statuses_for_filenames
    from .sam2_review_service import (
        interaction_correction_counts,
        iter_sam2_events,
        total_interaction_corrections,
    )

    records = [record for record in load_records() if record.get("filename")]
    records_by_filename = {record["filename"]: record for record in records}

    coco = load_coco_master()
    coco_filename_by_id = {image.get("id"): image.get("file_name") for image in coco.get("images", [])}
    annotation_counts_by_filename: Counter[str] = Counter()
    for ann in coco.get("annotations", []):
        filename = coco_filename_by_id.get(ann.get("image_id"))
        if filename:
            annotation_counts_by_filename[filename] += 1

    metadata_statuses = metadata_statuses_for_filenames(list(records_by_filename))
    sam2_events = iter_sam2_events()
    annotation_sessions = iter_annotation_sessions()
    sam2_events_by_filename: dict[str, Counter[str]] = defaultdict(Counter)
    for event in sam2_events:
        filename = event.get("filename")
        if filename:
            sam2_events_by_filename[filename][event.get("event", "unknown")] += 1

    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[_batch_key(record)].append(record)

    summaries: list[dict[str, Any]] = []
    for (source_type, key, label), items in sorted(groups.items(), key=lambda item: item[0][2].lower()):
        filenames = [item["filename"] for item in items]
        stage_counts = Counter(item.get("curation_stage") or "unknown" for item in items)
        category_counts = Counter(item.get("image_category") or item.get("category") or "unknown" for item in items)
        positive_filenames = [
            item["filename"] for item in items
            if (item.get("image_category") or item.get("category")) == "positive"
        ]
        annotated_positive_count = sum(
            1 for filename in positive_filenames
            if annotation_counts_by_filename.get(filename, 0) > 0
        )
        coco_annotation_count = sum(annotation_counts_by_filename.get(filename, 0) for filename in filenames)

        status_counts = Counter(metadata_statuses.get(filename, {}).get("status", "unknown") for filename in filenames)
        metadata_done = sum(status_counts.get(status, 0) for status in ["suggested", "reviewed", "complete", "human_edited"])
        metadata_reviewed = sum(status_counts.get(status, 0) for status in ["reviewed", "complete", "human_edited"])
        metadata_pending = sum(status_counts.get(status, 0) for status in ["queued", "running"])
        metadata_missing = sum(status_counts.get(status, 0) for status in ["not_requested", "failed", "unknown"])
        metadata_metrics = _metadata_batch_metrics(filenames)

        sam_counts = Counter()
        for filename in filenames:
            sam_counts.update(sam2_events_by_filename.get(filename, {}))
        proposal_created = sam_counts.get("proposal_created", 0)
        proposal_accepted = sam_counts.get("proposal_accepted", 0)
        proposal_reworked = (
            sam_counts.get("proposal_cleared", 0)
            + sam_counts.get("accepted_annotation_deleted", 0)
            + sam_counts.get("polygon_edited", 0)
        )
        accepted_interactions = [
            event.get("interaction")
            for event in sam2_events
            if event.get("filename") in filenames
            and event.get("event") == "proposal_accepted"
            and isinstance(event.get("interaction"), dict)
            and event.get("interaction", {}).get("session_id")
        ]
        accepted_with_corrections = sum(
            1 for interaction in accepted_interactions
            if total_interaction_corrections(interaction) > 0 or interaction.get("first_click_success") is False
        )
        accepted_correction_breakdown = Counter()
        for interaction in accepted_interactions:
            accepted_correction_breakdown.update(interaction_correction_counts(interaction))
        correction_events = sum(accepted_correction_breakdown.values()) + sam_counts.get("accepted_annotation_deleted", 0)
        timed_accepts = [
            float(interaction.get("time_to_accept_seconds"))
            for interaction in accepted_interactions
            if interaction.get("time_to_accept_seconds") is not None
        ]

        curated_training_files = [
            item["filename"] for item in items
            if item.get("curation_stage") == "curated"
            and (item.get("image_category") or item.get("category")) in {"positive", "hard_negative"}
        ]
        curated_positive_files = [
            item["filename"] for item in items
            if item.get("curation_stage") == "curated"
            and (item.get("image_category") or item.get("category")) == "positive"
        ]
        curated_hard_negative_files = [
            item["filename"] for item in items
            if item.get("curation_stage") == "curated"
            and (item.get("image_category") or item.get("category")) == "hard_negative"
        ]
        yolo_ready_files = sum(1 for filename in curated_training_files if _yolo_label_exists(filename))
        batch_sessions = [
            session for session in annotation_sessions
            if session.get("batch_key") == key
        ]
        session_seconds = [
            float(session.get("duration_seconds") or 0)
            for session in batch_sessions
            if float(session.get("duration_seconds") or 0) > 0
        ]
        session_annotation_total = sum(int(session.get("accepted_annotations") or 0) for session in batch_sessions)
        session_image_total = sum(int(session.get("unique_images_annotated") or 0) for session in batch_sessions)
        session_modes = Counter(session.get("mode") or "unknown" for session in batch_sessions)

        latest_timestamp = max([item.get("timestamp") or "" for item in items], default="")
        summaries.append({
            "key": key,
            "label": label,
            "source_type": source_type,
            "latest_timestamp": latest_timestamp,
            "counts": {
                "total": len(items),
                "review": stage_counts.get("review", 0),
                "curated": stage_counts.get("curated", 0),
                "rejected": stage_counts.get("rejected", 0),
                "positive": category_counts.get("positive", 0),
                "hard_negative": category_counts.get("hard_negative", 0),
                "negative": category_counts.get("negative", 0),
                "unknown_category": category_counts.get("unknown", 0),
            },
            "metadata": {
                "done": metadata_done,
                "reviewed": metadata_reviewed,
                "pending": metadata_pending,
                "missing_or_failed": metadata_missing,
                "human_edited": status_counts.get("human_edited", 0),
                "status_counts": dict(status_counts),
                "metrics": metadata_metrics,
            },
            "annotation": {
                "positive_images": len(positive_filenames),
                "annotated_positive_images": annotated_positive_count,
                "unannotated_positive_images": max(0, len(positive_filenames) - annotated_positive_count),
                "coco_annotations": coco_annotation_count,
                "sessions": {
                    "session_count": len(batch_sessions),
                    "total_time_seconds": sum(session_seconds),
                    "accepted_annotations": session_annotation_total,
                    "unique_images_annotated": session_image_total,
                    "mean_seconds_per_annotation": (sum(session_seconds) / session_annotation_total) if session_annotation_total else None,
                    "mean_seconds_per_image": (sum(session_seconds) / session_image_total) if session_image_total else None,
                    "modes": dict(session_modes),
                    "latest_session_finished_at": max([session.get("finished_at") or "" for session in batch_sessions], default=""),
                },
            },
            "sam2": {
                "proposal_created": proposal_created,
                "proposal_accepted": proposal_accepted,
                "proposal_reworked": proposal_reworked,
                "accept_rate": proposal_accepted / proposal_created if proposal_created else None,
                "rework_rate": proposal_reworked / proposal_created if proposal_created else None,
                "first_click_accuracy": (1 - (accepted_with_corrections / len(accepted_interactions))) if accepted_interactions else None,
                "interaction_efficiency": (len(accepted_interactions) / (len(accepted_interactions) + correction_events)) if (len(accepted_interactions) + correction_events) else None,
                "correction_events": correction_events,
                "correction_breakdown": {
                    **dict(accepted_correction_breakdown),
                    "accepted_annotation_deletes": sam_counts.get("accepted_annotation_deleted", 0),
                    "unaccepted_proposal_clears": max(0, sam_counts.get("proposal_cleared", 0) - accepted_correction_breakdown.get("proposal_clears", 0)),
                },
                "mean_time_to_accept_seconds": (sum(timed_accepts) / len(timed_accepts)) if timed_accepts else None,
                "fca_status": "available" if accepted_interactions else "requires newly accepted annotations with interaction history",
            },
            "export": {
                "training_candidate_files": len(curated_training_files),
                "yolo_ready_files": yolo_ready_files,
                "positive_yolo_files": sum(1 for filename in curated_positive_files if _yolo_label_exists(filename)),
                "hard_negative_yolo_files": sum(1 for filename in curated_hard_negative_files if _yolo_label_exists(filename)),
            },
        })

    return {
        "ok": True,
        "summary_count": len(summaries),
        "summaries": summaries,
    }


def metadata_folder_diagnostics(limit: int = 200) -> dict[str, Any]:
    records = load_records()
    files_by_stage = _stage_files()
    file_paths_by_stage = _stage_file_paths()
    all_files = set(file_paths_by_stage)

    records_by_filename: dict[str, list[dict[str, Any]]] = defaultdict(list)
    records_by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        filename = record.get("filename")
        if filename:
            records_by_filename[filename].append(record)
        local_path = record.get("local_path")
        if local_path:
            records_by_path[local_path].append(record)

    missing_files = []
    stage_mismatches = []
    for record in records:
        stage = record.get("curation_stage") or "unknown"
        if stage not in files_by_stage:
            continue
        local_path = record.get("local_path")
        folder_stage = file_paths_by_stage.get(local_path or "")
        if local_path not in file_paths_by_stage:
            missing_files.append({
                "filename": record.get("filename"),
                "metadata_stage": stage,
                "local_path": local_path,
                "image_id": record.get("image_id"),
                "folder_stage": folder_stage,
            })
        elif folder_stage != stage:
            stage_mismatches.append({
                "filename": record.get("filename"),
                "metadata_stage": stage,
                "folder_stage": folder_stage,
                "local_path": local_path,
                "image_id": record.get("image_id"),
            })

    exact_duplicate_paths = []
    for local_path, items in sorted(records_by_path.items()):
        if len(items) > 1:
            exact_duplicate_paths.append({
                "local_path": local_path,
                "filename": items[0].get("filename"),
                "count": len(items),
                "image_ids": [item.get("image_id") for item in items],
                "stages": [item.get("curation_stage") for item in items],
            })

    cross_stage_filename_collisions = []
    for filename, items in sorted(records_by_filename.items()):
        paths = sorted({item.get("local_path") for item in items if item.get("local_path")})
        stages = sorted({file_paths_by_stage.get(path, "unknown") for path in paths})
        if len(paths) > 1:
            cross_stage_filename_collisions.append({
                "filename": filename,
                "paths": paths,
                "stages": stages,
                "count": len(items),
            })

    orphan_files = []
    for local_path, stage in sorted(file_paths_by_stage.items()):
        if local_path not in records_by_path:
            filename = Path(local_path).name
            orphan_files.append({
                "filename": filename,
                "folder_stage": stage,
                "local_path": local_path,
                "metadata_stage": None,
            })

    return {
        "ok": True,
        "report_only": True,
        "message": "Report-only metadata/folder diagnostics. No images or metadata were changed.",
        "summary": {
            "metadata_records": len(records),
            "folder_files": len(all_files),
            "missing_file_records": len(missing_files),
            "orphan_files_without_metadata": len(orphan_files),
            "exact_duplicate_metadata_paths": len(exact_duplicate_paths),
            "cross_stage_filename_collisions_documented": len(cross_stage_filename_collisions),
            "stage_mismatches": len(stage_mismatches),
        },
        "missing_file_records": missing_files[:limit],
        "orphan_files_without_metadata": orphan_files[:limit],
        "exact_duplicate_metadata_paths": exact_duplicate_paths[:limit],
        "cross_stage_filename_collisions": cross_stage_filename_collisions[:limit],
        "stage_mismatches": stage_mismatches[:limit],
        "truncated": {
            "limit": limit,
            "missing_file_records": len(missing_files) > limit,
            "orphan_files_without_metadata": len(orphan_files) > limit,
            "exact_duplicate_metadata_paths": len(exact_duplicate_paths) > limit,
            "cross_stage_filename_collisions": len(cross_stage_filename_collisions) > limit,
            "stage_mismatches": len(stage_mismatches) > limit,
        },
    }
