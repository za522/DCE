from __future__ import annotations

import base64
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image

from src.metadata import append_record, load_all

from .image_service import resolve_curated_image
from .metadata_service import get_record_by_filename, metadata_field_options
from .project import configured_path, load_settings


VLM_FIELDS = [
    "surface",
    "lighting",
    "background_clutter",
    "condition",
    "viewpoint",
    "occlusion",
    "motion_blur",
]
RULE_FIELDS = ["scale_band"]
REVIEW_FIELDS = [*VLM_FIELDS, *RULE_FIELDS]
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


def queue_metadata_suggestion(filename: str, force: bool = False) -> dict[str, Any]:
    resolve_curated_image(filename)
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

    append_record(str(suggestion_log_path()), suggestion)
    with _status_lock:
        _runtime_status.pop(filename, None)


def generate_metadata_suggestion(filename: str) -> dict[str, Any]:
    record = get_record_by_filename(filename)
    if not record:
        raise FileNotFoundError(f"Metadata not found for {filename}")
    image_path = resolve_curated_image(filename)
    options = metadata_field_options()
    threshold = float(load_settings().get("metadata_enrichment", {}).get("confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD))
    raw = _call_openai_vision(image_path, options, threshold)
    fields = _validate_ai_fields(raw.get("fields", {}), options, threshold)
    scale_suggestion = _derive_scale_band(filename)
    fields["scale_band"] = scale_suggestion

    prompt = raw.get("dino_prompt_recommendation")
    if prompt not in DINO_PROMPTS:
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
                    "If uncertain or confidence is low, use unknown."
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
        "Inspect this curated positive image and suggest draft metadata for the visible scene.\n"
        f"Allowed field values: {json.dumps(allowed, sort_keys=True)}\n"
        f"Use confidence from 0 to 1. If confidence is below {threshold}, set value to unknown.\n"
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
        if confidence < threshold or value not in options.get(field, []):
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

    image_path = resolve_curated_image(filename)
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
