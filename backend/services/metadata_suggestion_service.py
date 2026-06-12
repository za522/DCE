from __future__ import annotations

import base64
import json
import os
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image

from src.metadata import append_record, load_all

from .image_service import resolve_curated_image, resolve_image
from .metadata_service import get_record_by_filename, metadata_field_options, update_metadata_for_filename
from .project import configured_path, load_settings


VLM_FIELDS = [
    "surface",
    "lighting",
    "background_clutter",
    "occlusion",
    "motion_blur",
]
RULE_FIELDS: list[str] = []
REVIEW_FIELDS = [*VLM_FIELDS]
DINO_PROMPTS = {"disposable vape", "vape", "e-cigarette"}
DEFAULT_CONFIDENCE_THRESHOLD = 0.65

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="metadata-enrichment")
_status_lock = threading.Lock()
_runtime_status: dict[str, dict[str, Any]] = {}


def suggestion_log_path() -> Path:
    return configured_path("ai_metadata_suggestions", "data/metadata/ai_metadata_suggestions.jsonl")


def review_log_path() -> Path:
    return configured_path("metadata_ai_review_log", "data/metadata/metadata_ai_review_log.jsonl")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _base_response(filename: str) -> dict[str, Any]:
    latest = latest_suggestion_for_filename(filename)
    runtime = _runtime_status.get(filename, {})
    if runtime:
        merged = {**(latest or {}), **runtime}
        return _normalize_response(filename, merged)
    if latest:
        if latest.get("status") == "suggested":
            auto_applied = _auto_apply_suggestion(filename, latest)
            if auto_applied:
                latest = {
                    **latest,
                    "auto_applied_fields": sorted(set([*latest.get("auto_applied_fields", []), *auto_applied])),
                    "message": f"Metadata suggestion ready and auto-applied for: {', '.join(auto_applied)}.",
                }
        return _normalize_response(filename, latest)
    return {
        "filename": filename,
        "status": "not_requested",
        "suggestion": None,
        "message": "No metadata suggestion has been queued for this image.",
    }


def _normalize_response(filename: str, record: dict[str, Any]) -> dict[str, Any]:
    status = record.get("status") or "suggested"
    suggestion = record if status == "suggested" else record.get("suggestion")
    return {
        "filename": filename,
        "status": status,
        "suggestion": suggestion if status == "suggested" else None,
        "message": record.get("message"),
        "error": record.get("error"),
        "queued_at": record.get("queued_at"),
        "started_at": record.get("started_at"),
        "completed_at": record.get("completed_at"),
    }


def latest_suggestion_for_filename(filename: str) -> dict[str, Any] | None:
    records = [r for r in load_all(str(suggestion_log_path())) if r.get("filename") == filename]
    if not records:
        return None
    return records[-1]


def get_suggestion_status(filename: str) -> dict[str, Any]:
    with _status_lock:
        return _base_response(filename)


def metadata_statuses_for_filenames(filenames: list[str]) -> dict[str, dict[str, Any]]:
    requested = [filename for filename in filenames if filename]
    suggestions_by_filename: dict[str, dict[str, Any]] = {}
    for record in load_all(str(suggestion_log_path())):
        filename = record.get("filename")
        if filename in requested:
            suggestions_by_filename[filename] = record

    review_rows_by_filename: dict[str, dict[str, dict[str, Any]]] = {}
    for row in load_all(str(review_log_path())):
        filename = row.get("filename")
        field = row.get("field")
        if filename in requested and field:
            review_rows_by_filename.setdefault(filename, {})[field] = row

    statuses: dict[str, dict[str, Any]] = {}
    with _status_lock:
        runtime = {filename: _runtime_status.get(filename) for filename in requested}

    for filename in requested:
        current = runtime.get(filename)
        latest = suggestions_by_filename.get(filename)
        review_rows = review_rows_by_filename.get(filename, {})
        changed_fields = sorted(
            field for field, row in review_rows.items()
            if row.get("accepted_unchanged") is False
        )

        if current and current.get("status") in {"queued", "running"}:
            status = current.get("status")
            message = current.get("message") or f"Metadata enrichment is {status}."
        elif changed_fields:
            status = "human_edited"
            message = "Human edited metadata after AI suggestion."
        elif review_rows:
            status = "complete" if len(review_rows) >= len(REVIEW_FIELDS) else "reviewed"
            message = "AI metadata was reviewed without tracked changes."
        elif latest and latest.get("status") == "suggested":
            status = "suggested"
            message = "AI metadata suggested; no human edits tracked."
        elif latest and latest.get("status") == "failed":
            status = "failed"
            message = latest.get("message") or "Metadata enrichment failed."
        else:
            status = "not_requested"
            message = "Metadata not suggested yet."

        statuses[filename] = {
            "status": status,
            "message": message,
            "changed_fields": changed_fields,
            "reviewed_fields": sorted(review_rows.keys()),
            "suggestion_status": latest.get("status") if latest else None,
            "suggestion_created_at": latest.get("created_at") if latest else None,
            "completed_at": latest.get("completed_at") if latest else None,
        }

    return statuses


def attach_metadata_status(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    statuses = metadata_statuses_for_filenames([item.get("filename", "") for item in items])
    return [
        {**item, "metadata_status": statuses.get(item.get("filename", ""), {
            "status": "unknown",
            "message": "Metadata status unknown.",
            "changed_fields": [],
            "reviewed_fields": [],
        })}
        for item in items
    ]


def _resolve_metadata_image(filename: str) -> Path:
    try:
        return resolve_curated_image(filename)
    except FileNotFoundError:
        return resolve_image(filename, "review")


def queue_metadata_suggestion(filename: str, force: bool = False) -> dict[str, Any]:
    _resolve_metadata_image(filename)
    if not os.environ.get("OPENAI_API_KEY"):
        failed = {
            "filename": filename,
            "status": "failed",
            "completed_at": _now(),
            "error": "OPENAI_API_KEY is not set in the backend process environment.",
            "message": "OpenAI vision metadata is unavailable until the backend is restarted with OPENAI_API_KEY.",
        }
        with _status_lock:
            _runtime_status[filename] = failed
        return _normalize_response(filename, failed)
    with _status_lock:
        current = _runtime_status.get(filename)
        if current and current.get("status") in {"queued", "running"}:
            return _base_response(filename)
        latest = latest_suggestion_for_filename(filename)
        if latest and latest.get("status") == "suggested" and not force:
            return _normalize_response(filename, latest)
        if latest and latest.get("status") == "failed" and not force:
            return _normalize_response(filename, latest)
        _runtime_status[filename] = {
            "filename": filename,
            "status": "queued",
            "queued_at": _now(),
            "message": "Metadata enrichment queued.",
        }
    _executor.submit(_run_metadata_suggestion_job, filename)
    return get_suggestion_status(filename)


def _run_metadata_suggestion_job(filename: str) -> None:
    with _status_lock:
        queued_at = _runtime_status.get(filename, {}).get("queued_at")
        _runtime_status[filename] = {
            "filename": filename,
            "status": "running",
            "queued_at": queued_at,
            "started_at": _now(),
            "message": "OpenAI vision metadata enrichment is running.",
        }
    try:
        suggestion = generate_metadata_suggestion(filename)
    except Exception as exc:
        message = "Metadata enrichment failed."
        error = str(exc)
        if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 429:
            message = "OpenAI rate limit or quota hit. Background retries are paused for this image; use Regenerate later."
            error = _openai_error_message(exc.response) or error
        failed = {
            "filename": filename,
            "status": "failed",
            "queued_at": queued_at,
            "started_at": _runtime_status.get(filename, {}).get("started_at"),
            "completed_at": _now(),
            "error": error,
            "message": message,
        }
        append_record(str(suggestion_log_path()), failed)
        with _status_lock:
            _runtime_status[filename] = failed
        return

    auto_applied = _auto_apply_suggestion(filename, suggestion)
    if auto_applied:
        suggestion["auto_applied_fields"] = auto_applied
        suggestion["message"] = f"Metadata suggestion ready and auto-applied for: {', '.join(auto_applied)}."
    append_record(str(suggestion_log_path()), suggestion)
    with _status_lock:
        _runtime_status.pop(filename, None)


def _auto_apply_suggestion(filename: str, suggestion: dict[str, Any]) -> list[str]:
    record = get_record_by_filename(filename) or {}
    updates: dict[str, Any] = {}
    for field in REVIEW_FIELDS:
        current = record.get(field)
        if current not in (None, "", "unknown", "Unknown"):
            continue
        field_suggestion = (suggestion.get("fields") or {}).get(field) or {}
        value = field_suggestion.get("value")
        if value and value != "unknown":
            updates[field] = value
    if not updates:
        return []
    update_metadata_for_filename(filename, updates)
    return sorted(updates)


def generate_metadata_suggestion(filename: str) -> dict[str, Any]:
    record = get_record_by_filename(filename)
    if not record:
        raise FileNotFoundError(f"Metadata not found for {filename}")
    image_path = _resolve_metadata_image(filename)
    options = metadata_field_options()
    threshold = float(load_settings().get("metadata_enrichment", {}).get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD))
    raw = _call_openai_vision(image_path, options, threshold)
    fields = _validate_ai_fields(raw.get("fields", {}), options, threshold)
    category = record.get("image_category") or record.get("category")
    prompt = raw.get("dino_prompt_recommendation")
    if category != "positive" or prompt not in DINO_PROMPTS:
        prompt = None

    return {
        "filename": filename,
        "image_id": record.get("image_id"),
        "status": "suggested",
        "provider": "openai",
        "model": raw.get("_model"),
        "confidence_threshold": threshold,
        "fields": fields,
        "short_image_description": _clean_description(raw.get("short_image_description")),
        "dino_prompt_recommendation": prompt,
        "created_at": _now(),
        "completed_at": _now(),
        "message": "Metadata suggestion ready for human review.",
    }


def _call_openai_vision(image_path: Path, options: dict[str, list[str]], threshold: float) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set; metadata enrichment is disabled.")

    config = load_settings().get("metadata_enrichment", {})
    model = config.get("openai_model", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You suggest draft metadata for a vape litter detection dataset. "
                    "Return only valid JSON. Use only the allowed enum values. "
                    "Prefer the best visible enum value over unknown. Use unknown only when the field is not visible or no allowed value fits."
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": _metadata_prompt(options, threshold),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": _image_data_url(image_path)},
                    },
                ],
            },
        ],
    }
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=float(config.get("timeout_seconds", 45)),
    )
    try:
        response.raise_for_status()
    except requests.HTTPError:
        raise
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    parsed["_model"] = data.get("model", model)
    return parsed


def _openai_error_message(response: requests.Response) -> str | None:
    try:
        data = response.json()
    except ValueError:
        return None
    message = data.get("error", {}).get("message")
    return message if isinstance(message, str) else None


def _metadata_prompt(options: dict[str, list[str]], threshold: float) -> str:
    allowed = {field: options[field] for field in VLM_FIELDS}
    return (
        "Inspect this curated image and suggest draft metadata for the visible scene. "
        "The image may be a vape-positive sample or a hard-negative lookalike.\n"
        f"Allowed field values: {json.dumps(allowed, sort_keys=True)}\n"
        "For surface, choose the dominant ground material directly under or around the target. "
        "For lighting, use shadowed when the target is mainly in shade or strong cast shadow. "
        "For background_clutter, count visually competing objects only: other litter, extra vapes, lighters, "
        "sticks, wrappers, cables, caps, packaging, cigarette waste, batteries, or other small object-like debris. "
        "Do not count grass, soil, pavement texture, stains, or ordinary natural texture as clutter unless it is an actual physical item competing with the target. "
        "For occlusion, describe whether the target is physically hidden by another item. "
        "For motion_blur, use slight for mild softness and high only when blur materially impairs annotation/detection.\n"
        f"Use confidence from 0 to 1. Prefer a best-effort value even when confidence is low. "
        f"Use unknown only when the field is not visible or no allowed enum fits. The review UI will keep confidence scores below {threshold} as low-confidence suggestions.\n"
        "Also write one concise short_image_description sentence.\n"
        "Optionally recommend one DINO prompt from exactly: disposable vape, vape, e-cigarette.\n"
        "Return JSON with this shape:\n"
        "{"
        "\"fields\":{\"surface\":{\"value\":\"pavement\",\"confidence\":0.91},"
        "\"lighting\":{\"value\":\"daylight\",\"confidence\":0.8}},"
        "\"short_image_description\":\"Disposable vape lying on grey pavement.\","
        "\"dino_prompt_recommendation\":\"vape\""
        "}"
    )


def _image_data_url(image_path: Path) -> str:
    suffix = image_path.suffix.lower()
    mime = "image/png" if suffix == ".png" else "image/webp" if suffix == ".webp" else "image/jpeg"
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _validate_ai_fields(raw_fields: dict[str, Any], options: dict[str, list[str]], threshold: float) -> dict[str, dict[str, Any]]:
    fields: dict[str, dict[str, Any]] = {}
    for field in VLM_FIELDS:
        raw = raw_fields.get(field, {})
        if isinstance(raw, str):
            value = raw
            confidence = 0.0
        else:
            value = raw.get("value", "unknown")
            confidence = _safe_confidence(raw.get("confidence"))
        if value not in options.get(field, []):
            value = "unknown"
        fields[field] = {
            "value": value,
            "confidence": confidence,
            "source": "openai_vision",
        }
    return fields


def _safe_confidence(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, number))


def _clean_description(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:240]


def _derive_scale_band(filename: str) -> dict[str, Any]:
    from .coco_service import annotations_for_filename, load_coco_master

    image_path = _resolve_metadata_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    image_area = max(1, width * height)
    annotations = annotations_for_filename(load_coco_master(), filename)
    ratios = []
    for ann in annotations:
        bbox = ann.get("bbox") or []
        if len(bbox) >= 4:
            ratios.append(max(0.0, float(bbox[2]) * float(bbox[3]) / image_area))
    if not ratios:
        return {"value": "unknown", "confidence": 0.0, "source": "bbox_rule"}
    largest = max(ratios)
    if largest < 0.025:
        value = "small"
    elif largest < 0.12:
        value = "medium"
    else:
        value = "large"
    return {"value": value, "confidence": 1.0, "source": "bbox_rule", "bbox_area_ratio": largest}


def log_metadata_review(filename: str, final_updates: dict[str, Any]) -> int:
    suggestion = latest_suggestion_for_filename(filename)
    if not suggestion or suggestion.get("status") != "suggested":
        return 0
    fields = suggestion.get("fields", {})
    metadata_record = get_record_by_filename(filename) or {}
    image_id = suggestion.get("image_id") or metadata_record.get("image_id")
    count = 0
    for field in REVIEW_FIELDS:
        if field not in final_updates or field not in fields:
            continue
        ai_value = fields[field].get("value", "unknown")
        row = {
            "image_id": image_id,
            "filename": filename,
            "field": field,
            "ai_suggested_value": ai_value,
            "ai_confidence": fields[field].get("confidence", 0.0),
            "ai_source": fields[field].get("source"),
            "human_final_value": final_updates[field],
            "accepted_unchanged": final_updates[field] == ai_value,
            "suggestion_created_at": suggestion.get("created_at"),
            "provider": suggestion.get("provider"),
            "model": suggestion.get("model"),
            "logged_at": _now(),
        }
        append_record(str(review_log_path()), row)
        count += 1
    return count


def metadata_review_summary() -> dict[str, Any]:
    latest_rows: dict[tuple[str, str], dict[str, Any]] = {}
    for row in load_all(str(review_log_path())):
        filename = row.get("filename")
        field = row.get("field")
        if filename and field:
            latest_rows[(filename, field)] = row
    rows = list(latest_rows.values())
    field_counts: Counter[str] = Counter()
    changed_counts: Counter[str] = Counter()
    unchanged_counts: Counter[str] = Counter()
    by_filename: dict[str, dict[str, Any]] = {}
    for row in rows:
        field = row.get("field") or "unknown"
        filename = row.get("filename") or "unknown"
        changed = row.get("accepted_unchanged") is False
        field_counts[field] += 1
        if changed:
            changed_counts[field] += 1
        else:
            unchanged_counts[field] += 1
        item = by_filename.setdefault(filename, {"reviewed": 0, "changed": 0, "changed_fields": set()})
        item["reviewed"] += 1
        if changed:
            item["changed"] += 1
            item["changed_fields"].add(field)

    total = len(rows)
    changed_total = sum(changed_counts.values())
    unchanged_total = total - changed_total
    field_summary = {}
    for field in sorted(field_counts):
        reviewed = field_counts[field]
        changed = changed_counts[field]
        field_summary[field] = {
            "reviewed": reviewed,
            "unchanged": unchanged_counts[field],
            "changed": changed,
            "agreement_rate": unchanged_counts[field] / reviewed if reviewed else None,
            "correction_rate": changed / reviewed if reviewed else None,
        }

    changed_images = sum(1 for item in by_filename.values() if item["changed"] > 0)
    return {
        "log_path": str(review_log_path()),
        "review_rows": total,
        "unchanged_rows": unchanged_total,
        "changed_rows": changed_total,
        "ai_human_agreement_rate": unchanged_total / total if total else None,
        "metadata_correction_rate": changed_total / total if total else None,
        "images_reviewed": len(by_filename),
        "images_with_any_human_change": changed_images,
        "image_change_rate": changed_images / len(by_filename) if by_filename else None,
        "fields": field_summary,
        "changed_fields_ranked": changed_counts.most_common(),
    }
