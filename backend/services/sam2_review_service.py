from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project import PROJECT_ROOT


LOG_PATH = PROJECT_ROOT / "data" / "metadata" / "sam2_review_log.jsonl"


def _compact_proposal(proposal: dict[str, Any] | None) -> dict[str, Any] | None:
    if not proposal:
        return None
    return {
        "proposal_id": proposal.get("proposal_id"),
        "bbox": proposal.get("bbox"),
        "score": proposal.get("score"),
        "source": proposal.get("source", "sam2"),
    }


def log_sam2_event(
    event: str,
    *,
    filename: str | None = None,
    proposal_id: str | None = None,
    proposal: dict[str, Any] | None = None,
    annotation_id: int | None = None,
    reason: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "filename": filename or proposal.get("image_filename") if proposal else filename,
        "proposal_id": proposal_id or (proposal or {}).get("proposal_id"),
        "annotation_id": annotation_id,
        "reason": reason,
        "proposal": _compact_proposal(proposal),
    }
    if extra:
        record.update(extra)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def iter_sam2_events() -> list[dict[str, Any]]:
    if not LOG_PATH.exists():
        return []
    records: list[dict[str, Any]] = []
    with LOG_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                records.append({"event": "invalid_jsonl_record", "raw": line})
    return records


def interaction_correction_counts(interaction: dict[str, Any] | None) -> dict[str, int]:
    if not isinstance(interaction, dict):
        return {
            "corrective_clicks": 0,
            "shift_clicks": 0,
            "polygon_edits": 0,
            "proposal_clears": 0,
        }
    return {
        "corrective_clicks": int(interaction.get("corrective_click_count") or 0),
        "shift_clicks": int(interaction.get("shift_click_count") or 0),
        "polygon_edits": int(interaction.get("polygon_edit_count") or 0),
        "proposal_clears": int(interaction.get("clear_count") or 0),
    }


def total_interaction_corrections(interaction: dict[str, Any] | None) -> int:
    return sum(interaction_correction_counts(interaction).values())


def sam2_review_summary() -> dict[str, Any]:
    records = iter_sam2_events()
    counts = Counter(record.get("event", "unknown") for record in records)
    created = counts.get("proposal_created", 0)
    cleared = counts.get("proposal_cleared", 0)
    accepted = counts.get("proposal_accepted", 0)
    accepted_deleted = counts.get("accepted_annotation_deleted", 0)
    polygon_edits = counts.get("polygon_edited", 0)
    accepted_interactions = [
        record.get("interaction")
        for record in records
        if record.get("event") == "proposal_accepted"
        and isinstance(record.get("interaction"), dict)
        and record.get("interaction", {}).get("session_id")
    ]
    accepted_with_corrections = sum(
        1 for interaction in accepted_interactions
        if total_interaction_corrections(interaction) > 0 or interaction.get("first_click_success") is False
    )
    accepted_correction_breakdown = Counter()
    for interaction in accepted_interactions:
        accepted_correction_breakdown.update(interaction_correction_counts(interaction))
    correction_events = sum(accepted_correction_breakdown.values()) + accepted_deleted
    timed_accepts = [
        float(interaction.get("time_to_accept_seconds"))
        for interaction in accepted_interactions
        if interaction.get("time_to_accept_seconds") is not None
    ]
    rejected_or_reworked = cleared + accepted_deleted + polygon_edits
    return {
        "log_path": str(LOG_PATH.relative_to(PROJECT_ROOT)),
        "total_events": len(records),
        "counts": dict(counts),
        "proposal_created": created,
        "proposal_accepted": accepted,
        "proposal_cleared_before_accept": cleared,
        "accepted_annotation_deleted": accepted_deleted,
        "polygon_edited": polygon_edits,
        "rejected_or_reworked": rejected_or_reworked,
        "accept_rate": accepted / created if created else None,
        "rework_rate": rejected_or_reworked / created if created else None,
        "accepted_with_interaction_history": len(accepted_interactions),
        "accepted_with_corrections": accepted_with_corrections,
        "first_click_accuracy": (1 - (accepted_with_corrections / len(accepted_interactions))) if accepted_interactions else None,
        "interaction_efficiency": (len(accepted_interactions) / (len(accepted_interactions) + correction_events)) if (len(accepted_interactions) + correction_events) else None,
        "correction_events": correction_events,
        "correction_breakdown": {
            **dict(accepted_correction_breakdown),
            "accepted_annotation_deletes": accepted_deleted,
            "unaccepted_proposal_clears": max(0, cleared - accepted_correction_breakdown.get("proposal_clears", 0)),
        },
        "mean_time_to_accept_seconds": (sum(timed_accepts) / len(timed_accepts)) if timed_accepts else None,
    }
