from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import requests

from src.metadata import append_record, load_all

from .dataset_state_service import batch_validation_summaries
from .project import configured_path, load_settings


def batch_llm_summary_log_path():
    return configured_path("batch_llm_summaries", "data/metadata/batch_llm_summaries.jsonl")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def latest_batch_llm_summaries() -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for row in load_all(str(batch_llm_summary_log_path())):
        key = row.get("batch_key")
        if key:
            latest[key] = row
    return latest


def get_batch_llm_summary(batch_key: str) -> dict[str, Any]:
    summary = latest_batch_llm_summaries().get(batch_key)
    if summary:
        return {"ok": True, "summary": summary}
    return {"ok": True, "summary": None}


def generate_batch_llm_summary(batch_key: str, force: bool = False) -> dict[str, Any]:
    existing = latest_batch_llm_summaries().get(batch_key)
    if existing and not force:
        return {"ok": True, "summary": existing}

    batch_summary = _find_batch_summary(batch_key)
    if not batch_summary:
        raise FileNotFoundError(batch_key)

    result = _call_openai_batch_summary(batch_summary)
    row = {
        "batch_key": batch_key,
        "batch_label": batch_summary.get("label"),
        "source_type": batch_summary.get("source_type"),
        "status": "generated",
        "provider": "openai",
        "model": result.get("_model"),
        "generated_at": _now(),
        "summary": {
            "overview": _clean_text(result.get("overview")),
            "dataset_composition": _clean_list(result.get("dataset_composition")),
            "metadata_quality": _clean_list(result.get("metadata_quality")),
            "annotation_quality": _clean_list(result.get("annotation_quality")),
            "export_readiness": _clean_list(result.get("export_readiness")),
            "risks_or_followups": _clean_list(result.get("risks_or_followups")),
            "dissertation_note": _clean_text(result.get("dissertation_note")),
        },
        "input_snapshot": _compact_snapshot(batch_summary),
    }
    append_record(str(batch_llm_summary_log_path()), row)
    return {"ok": True, "summary": row}


def _find_batch_summary(batch_key: str) -> dict[str, Any] | None:
    for summary in batch_validation_summaries().get("summaries", []):
        if summary.get("key") == batch_key:
            return summary
    return None


def _compact_snapshot(summary: dict[str, Any]) -> dict[str, Any]:
    metadata_metrics = (summary.get("metadata") or {}).get("metrics") or {}
    fields = metadata_metrics.get("fields") or {}
    return {
        "key": summary.get("key"),
        "label": summary.get("label"),
        "source_type": summary.get("source_type"),
        "latest_timestamp": summary.get("latest_timestamp"),
        "counts": summary.get("counts"),
        "metadata": {
            **{k: v for k, v in (summary.get("metadata") or {}).items() if k != "metrics"},
            "avg_confidence": metadata_metrics.get("avg_confidence"),
            "review_rows": metadata_metrics.get("review_rows"),
            "changed_rows": metadata_metrics.get("changed_rows"),
            "agreement_rate": metadata_metrics.get("agreement_rate"),
            "correction_rate": metadata_metrics.get("correction_rate"),
            "changed_fields_ranked": metadata_metrics.get("changed_fields_ranked"),
            "field_value_distributions": {
                field: data.get("value_distribution")
                for field, data in fields.items()
            },
        },
        "annotation": summary.get("annotation"),
        "sam2": summary.get("sam2"),
        "export": summary.get("export"),
    }


def _call_openai_batch_summary(batch_summary: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set; LLM batch summaries are disabled.")

    config = load_settings().get("llm_batch_summary", {})
    model = config.get("openai_model") or load_settings().get("metadata_enrichment", {}).get("openai_model", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You write concise dissertation-ready audit summaries for a UAV/drone-oriented "
                    "vape litter detection dataset engine. Use only the supplied metrics. Do not invent "
                    "image details, model results, or export status. Return valid JSON only."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Summarise this batch in a concise, Imperial-style method/evaluation voice. "
                    "Explain composition, metadata quality, annotation/SAM2 evidence, YOLO readiness, "
                    "and concrete follow-ups. Avoid filler.\n\n"
                    f"Batch metrics JSON:\n{json.dumps(_compact_snapshot(batch_summary), sort_keys=True)}\n\n"
                    "Return JSON with keys: overview, dataset_composition, metadata_quality, "
                    "annotation_quality, export_readiness, risks_or_followups, dissertation_note. "
                    "The list keys must be arrays of short strings."
                ),
            },
        ],
    }
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=float(config.get("timeout_seconds", 45)),
    )
    response.raise_for_status()
    data = response.json()
    parsed = json.loads(data["choices"][0]["message"]["content"])
    parsed["_model"] = data.get("model", model)
    return parsed


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:1000]


def _clean_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [_clean_text(item) for item in value if _clean_text(item)][:8]
