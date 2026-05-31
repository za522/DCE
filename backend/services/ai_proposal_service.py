from __future__ import annotations

import importlib.util
import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from .coco_service import append_annotation
from .image_service import resolve_curated_image
from .model_session_service import run_dino_warm
from .metadata_service import get_record_by_filename
from .project import PROJECT_ROOT, load_settings, project_path
from .sam_service import run_box_proposals, run_proposal, sam2_status


DEFAULT_POSITIVE_PROMPTS = [
    "disposable vape",
    "vape",
    "e-cigarette",
    "discarded vape",
]

DEFAULT_DISTRACTOR_PROMPTS = [
    "highlighter",
    "pen",
    "marker",
    "plastic wrapper",
    "small plastic object",
    "coloured plastic object",
    "cylindrical object",
]


def proposal_log_path() -> Path:
    settings = load_settings()
    configured = settings.get("ai_proposals", {}).get("log_path", "data/annotations/grounded_sam2_proposals.jsonl")
    return project_path(configured)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_records() -> list[dict[str, Any]]:
    path = proposal_log_path()
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                records.append({
                    "proposal_id": str(uuid.uuid4()),
                    "status": "failed",
                    "error": "Invalid JSONL proposal record",
                    "raw_line": line[:500],
                    "created_at": _now(),
                })
    return records


def _write_records(records: list[dict[str, Any]]) -> None:
    path = proposal_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, sort_keys=True) + "\n")


def _append_record(record: dict[str, Any]) -> dict[str, Any]:
    path = proposal_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def _grounding_status() -> dict[str, Any]:
    settings = load_settings()
    config = settings.get("ai_proposals", {})
    backend = config.get("grounding_backend", "not_configured")
    dino_python = config.get("dino_python")
    runner = PROJECT_ROOT / "scripts" / "run_groundingdino_boxes.py"
    python_exists = bool(dino_python and Path(dino_python).exists())
    runner_exists = runner.exists()
    importable = bool(importlib.util.find_spec("groundingdino") or importlib.util.find_spec("transformers"))
    enabled = bool(config.get("enabled", False) and backend not in {"none", "not_configured"})
    available = enabled and python_exists and runner_exists
    if available:
        message = "GroundingDINO is configured for positive-image draft proposals."
    elif not enabled:
        message = "GroundingDINO proposal generation is disabled in settings.yaml."
    elif not python_exists:
        message = f"GroundingDINO Python environment not found: {dino_python}"
    elif not runner_exists:
        message = f"GroundingDINO runner not found: {runner}"
    else:
        message = "GroundingDINO proposal generation is not available."
    return {
        "enabled": enabled,
        "backend": backend,
        "dino_python": dino_python,
        "runner": str(runner.relative_to(PROJECT_ROOT)),
        "python_package_detected": importable,
        "available": available,
        "message": message,
    }


def proposal_config() -> dict[str, Any]:
    ai_config = load_settings().get("ai_proposals", {})
    positive_prompts = ai_config.get("positive_prompts", DEFAULT_POSITIVE_PROMPTS)
    distractor_prompts = ai_config.get("distractor_prompts", DEFAULT_DISTRACTOR_PROMPTS)
    records = _read_records()
    status_counts: dict[str, int] = {}
    for record in records:
        status = record.get("status", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
    return {
        "ok": True,
        "log_path": str(proposal_log_path().relative_to(PROJECT_ROOT)),
        "grounding": _grounding_status(),
        "sam2": sam2_status(),
        "prompts": {
            "positive": positive_prompts,
            "negative": distractor_prompts,
            "hard_negative": distractor_prompts,
        },
        "thresholds": {
            "box_threshold": ai_config.get("box_threshold", 0.10),
            "text_threshold": ai_config.get("text_threshold", 0.10),
            "min_score": ai_config.get("min_score", 0.50),
            "max_boxes_per_image": ai_config.get("max_boxes_per_image", 3),
        },
        "status_counts": status_counts,
        "safety": {
            "auto_accepts_coco": False,
            "writes_coco_on_generate": False,
            "requires_human_accept": True,
        },
    }


def prompts_for_filename(filename: str) -> dict[str, Any]:
    record = get_record_by_filename(filename) or {}
    category = record.get("image_category") or record.get("category") or "unknown"
    if category == "positive":
        prompts = proposal_config()["prompts"]["positive"]
        prompt_source = "positive_metadata"
    elif category in {"negative", "hard_negative"}:
        prompts = proposal_config()["prompts"][category]
        prompt_source = f"{category}_distractor_metadata"
    else:
        prompts = DEFAULT_POSITIVE_PROMPTS[:2]
        prompt_source = "fallback_unknown_category"
    return {
        "filename": filename,
        "image_category": category,
        "object_class": record.get("object_class"),
        "label_status": record.get("label_status"),
        "prompt_source": prompt_source,
        "prompts": prompts,
        "metadata": record,
    }


def list_proposals(status: str | None = None, filename: str | None = None, limit: int = 100) -> dict[str, Any]:
    records = _read_records()
    if status:
        records = [record for record in records if record.get("status") == status]
    if filename:
        records = [record for record in records if record.get("filename") == filename]
    records = sorted(records, key=lambda record: record.get("created_at", ""), reverse=True)
    return {
        "ok": True,
        "count": len(records),
        "proposals": records[: max(1, min(limit, 500))],
    }


def get_proposal_record(proposal_id: str) -> dict[str, Any] | None:
    for record in _read_records():
        if record.get("proposal_id") == proposal_id:
            return record
    return None


def _replace_proposal_record(proposal_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    records = _read_records()
    updated: dict[str, Any] | None = None
    for index, record in enumerate(records):
        if record.get("proposal_id") == proposal_id:
            updated = {**record, **updates, "updated_at": _now()}
            records[index] = updated
            break
    if updated:
        _write_records(records)
    return updated


def _dedupe_key(filename: str, prompt: str, box_xyxy: list[float] | None = None) -> str:
    rounded_box = [round(float(value), 2) for value in box_xyxy] if box_xyxy else []
    return json.dumps({"filename": filename, "prompt": prompt, "box": rounded_box}, sort_keys=True)


def create_sam2_box_draft(
    filename: str,
    box_xyxy: list[float],
    prompt: str = "disposable vape",
    prompt_source: str = "manual_box",
    grounding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    image_path = resolve_curated_image(filename)
    metadata_info = prompts_for_filename(filename)
    dedupe_key = _dedupe_key(filename, prompt, box_xyxy)
    for existing in _read_records():
        if existing.get("dedupe_key") == dedupe_key and existing.get("status") in {"draft", "needs_review"}:
            return {"ok": True, "created": False, "proposal": existing, "message": "Matching draft proposal already exists."}

    sam_result = run_proposal(filename, "box", box=box_xyxy)
    if sam_result.get("error"):
        record = {
            "proposal_id": str(uuid.uuid4()),
            "filename": filename,
            "local_path": str(image_path),
            "image_category": metadata_info.get("image_category"),
            "prompt": prompt,
            "prompt_source": prompt_source,
            "dedupe_key": dedupe_key,
            "box_xyxy": box_xyxy,
            "grounding": grounding or {},
            "source": "grounded_sam2",
            "proposal_method": "sam2_box_draft",
            "status": "failed",
            "error": sam_result["error"],
            "created_at": _now(),
        }
        _append_record(record)
        return {"ok": False, "created": True, "proposal": record, "error": sam_result["error"]}

    proposal = sam_result.get("proposal")
    if not proposal:
        record = {
            "proposal_id": str(uuid.uuid4()),
            "filename": filename,
            "local_path": str(image_path),
            "image_category": metadata_info.get("image_category"),
            "prompt": prompt,
            "prompt_source": prompt_source,
            "dedupe_key": dedupe_key,
            "box_xyxy": box_xyxy,
            "grounding": grounding or {},
            "source": "grounded_sam2",
            "proposal_method": "sam2_box_draft",
            "status": "no_proposal",
            "created_at": _now(),
        }
        _append_record(record)
        return {"ok": True, "created": True, "proposal": record}

    with Image.open(image_path) as img:
        width, height = img.size

    proposal_id = str(uuid.uuid4())
    proposal_payload = {
        **proposal,
        "proposal_id": proposal_id,
        "source": "grounded_sam2",
        "backend": "groundingdino_sam2",
        "prompt_type": "text_box",
        "grounding_prompt": prompt,
        "grounding_box_xyxy": box_xyxy,
        "grounding": grounding or {},
    }
    record = {
        "proposal_id": proposal_id,
        "filename": filename,
        "local_path": str(image_path),
        "image_width": width,
        "image_height": height,
        "image_category": metadata_info.get("image_category"),
        "object_class": metadata_info.get("object_class"),
        "label_status": metadata_info.get("label_status"),
        "metadata_snapshot": metadata_info.get("metadata", {}),
        "prompt": prompt,
        "prompt_source": prompt_source,
        "dedupe_key": dedupe_key,
        "box_xyxy": box_xyxy,
        "grounding": grounding or {},
        "grounding_score": (grounding or {}).get("score"),
        "grounding_label": (grounding or {}).get("label"),
        "source": "grounded_sam2",
        "proposal_method": "groundingdino_sam2",
        "status": "draft",
        "created_at": _now(),
        "proposal": proposal_payload,
    }
    _append_record(record)
    return {"ok": True, "created": True, "proposal": record}


def create_sam2_box_drafts(
    filename: str,
    candidates: list[dict[str, Any]],
    prompt_source: str = "groundingdino_positive_metadata",
) -> dict[str, Any]:
    image_path = resolve_curated_image(filename)
    metadata_info = prompts_for_filename(filename)
    reusable_records = _read_records()
    created: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    duplicate_count = 0

    for candidate in candidates:
        box_xyxy = candidate["box_xyxy"]
        prompt = candidate.get("prompt", "disposable vape")
        dedupe_key = _dedupe_key(filename, prompt, box_xyxy)
        existing = next(
            (
                record
                for record in reusable_records
                if record.get("dedupe_key") == dedupe_key and record.get("status") in {"draft", "needs_review"}
            ),
            None,
        )
        if existing:
            created.append(existing)
            duplicate_count += 1
            continue
        pending.append({
            "candidate": candidate,
            "box_xyxy": box_xyxy,
            "prompt": prompt,
            "dedupe_key": dedupe_key,
        })

    if not pending:
        return {"ok": True, "created": created, "existing": duplicate_count, "failed": failed}

    sam_result = run_box_proposals(filename, [item["box_xyxy"] for item in pending])
    if sam_result.get("error"):
        for item in pending:
            record = {
                "proposal_id": str(uuid.uuid4()),
                "filename": filename,
                "local_path": str(image_path),
                "image_category": metadata_info.get("image_category"),
                "prompt": item["prompt"],
                "prompt_source": prompt_source,
                "dedupe_key": item["dedupe_key"],
                "box_xyxy": item["box_xyxy"],
                "grounding": item["candidate"],
                "source": "grounded_sam2",
                "proposal_method": "sam2_box_draft_batch",
                "status": "failed",
                "error": sam_result["error"],
                "created_at": _now(),
            }
            _append_record(record)
            failed.append(record)
        return {"ok": False, "created": created, "existing": duplicate_count, "failed": failed, "error": sam_result["error"]}

    with Image.open(image_path) as img:
        width, height = img.size

    box_results = sam_result.get("box_results", [])
    for index, item in enumerate(pending):
        box_result = box_results[index] if index < len(box_results) else {}
        proposal = box_result.get("proposal")
        if not proposal:
            record = {
                "proposal_id": str(uuid.uuid4()),
                "filename": filename,
                "local_path": str(image_path),
                "image_category": metadata_info.get("image_category"),
                "prompt": item["prompt"],
                "prompt_source": prompt_source,
                "dedupe_key": item["dedupe_key"],
                "box_xyxy": item["box_xyxy"],
                "grounding": item["candidate"],
                "source": "grounded_sam2",
                "proposal_method": "sam2_box_draft_batch",
                "status": "no_proposal",
                "created_at": _now(),
            }
            _append_record(record)
            created.append(record)
            continue

        proposal_id = str(uuid.uuid4())
        proposal_payload = {
            **proposal,
            "proposal_id": proposal_id,
            "source": "grounded_sam2",
            "backend": "groundingdino_sam2",
            "prompt_type": "text_box",
            "grounding_prompt": item["prompt"],
            "grounding_box_xyxy": item["box_xyxy"],
            "grounding": item["candidate"],
        }
        record = {
            "proposal_id": proposal_id,
            "filename": filename,
            "local_path": str(image_path),
            "image_width": width,
            "image_height": height,
            "image_category": metadata_info.get("image_category"),
            "object_class": metadata_info.get("object_class"),
            "label_status": metadata_info.get("label_status"),
            "metadata_snapshot": metadata_info.get("metadata", {}),
            "prompt": item["prompt"],
            "prompt_source": prompt_source,
            "dedupe_key": item["dedupe_key"],
            "box_xyxy": item["box_xyxy"],
            "grounding": item["candidate"],
            "grounding_score": item["candidate"].get("score"),
            "grounding_label": item["candidate"].get("label"),
            "source": "grounded_sam2",
            "proposal_method": "groundingdino_sam2_batch",
            "status": "draft",
            "created_at": _now(),
            "proposal": proposal_payload,
        }
        _append_record(record)
        created.append(record)

    return {"ok": True, "created": created, "existing": duplicate_count, "failed": failed}


def _run_groundingdino_boxes(filenames: list[str], prompts: list[str]) -> dict[str, Any]:
    settings = load_settings()
    config = settings.get("ai_proposals", {})
    status = _grounding_status()
    if not status["available"]:
        return {"ok": False, "error": status["message"], "grounding": status}

    cmd = [
        str(config["dino_python"]),
        str(PROJECT_ROOT / "scripts" / "run_groundingdino_boxes.py"),
        "--model",
        str(config.get("model", "IDEA-Research/grounding-dino-tiny")),
        "--filenames-json",
        json.dumps(filenames),
        "--prompts-json",
        json.dumps(prompts),
        "--box-threshold",
        str(config.get("box_threshold", 0.10)),
        "--text-threshold",
        str(config.get("text_threshold", 0.10)),
        "--min-score",
        str(config.get("min_score", 0.50)),
        "--max-boxes-per-image",
        str(config.get("max_boxes_per_image", 3)),
        "--device",
        str(config.get("device", "cpu")),
    ]
    warm_result = run_dino_warm({
        "model": str(config.get("model", "IDEA-Research/grounding-dino-tiny")),
        "filenames": filenames,
        "prompts": prompts,
        "box_threshold": float(config.get("box_threshold", 0.10)),
        "text_threshold": float(config.get("text_threshold", 0.10)),
        "min_score": float(config.get("min_score", 0.50)),
        "max_boxes_per_image": int(config.get("max_boxes_per_image", 3)),
        "device": str(config.get("device", "cpu")),
    })
    if warm_result is not None:
        if warm_result.get("ok"):
            warm_result["grounding"] = status
            return warm_result
        return {"ok": False, "error": warm_result.get("error", "GroundingDINO session failed."), "grounding": status}

    try:
        result = subprocess.run(cmd, cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "GroundingDINO timed out after 180 seconds.", "grounding": status}

    if result.returncode != 0:
        return {
            "ok": False,
            "error": "GroundingDINO runner failed.",
            "stdout": result.stdout[-1000:],
            "stderr": result.stderr[-2000:],
            "grounding": status,
        }
    try:
        payload = json.loads(result.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError) as exc:
        return {
            "ok": False,
            "error": f"GroundingDINO runner did not return valid JSON: {exc}",
            "stdout": result.stdout[-1000:],
            "stderr": result.stderr[-2000:],
            "grounding": status,
        }
    payload["grounding"] = status
    return payload


def generate_text_proposals(filenames: list[str], prompts: list[str] | None = None, limit: int = 20) -> dict[str, Any]:
    selected = filenames[: max(1, min(limit, 100))]
    prompt_plans = []
    positive_filenames: list[str] = []
    skipped: list[dict[str, Any]] = []
    for filename in selected:
        info = prompts_for_filename(filename)
        if info.get("image_category") == "positive":
            positive_filenames.append(filename)
        else:
            skipped.append({
                "filename": filename,
                "image_category": info.get("image_category"),
                "reason": "AI annotation proposals are generated only for curated positive images.",
            })
        prompt_plans.append({
            "filename": filename,
            "image_category": info.get("image_category"),
            "prompt_source": info.get("prompt_source"),
            "prompts": prompts or info.get("prompts", []),
        })

    if not positive_filenames:
        return {
            "ok": True,
            "generated": 0,
            "skipped": skipped,
            "message": "No positive images selected. DINO/SAM2 annotation proposals only run on curated positives.",
            "prompt_plans": prompt_plans,
        }

    sam_status = sam2_status()
    if not sam_status.get("available"):
        return {
            "ok": False,
            "generated": 0,
            "requires_configuration": True,
            "sam2": sam_status,
            "grounding": _grounding_status(),
            "message": f"SAM2 is required to convert DINO boxes into draft masks: {sam_status.get('message')}",
            "prompt_plans": prompt_plans,
            "skipped": skipped,
        }

    active_prompts = prompts or proposal_config()["prompts"]["positive"]
    grounding_result = _run_groundingdino_boxes(positive_filenames, active_prompts)
    if not grounding_result.get("ok"):
        return {
            "ok": False,
            "generated": 0,
            "requires_configuration": not grounding_result.get("grounding", {}).get("available", False),
            "grounding": grounding_result.get("grounding", _grounding_status()),
            "message": grounding_result.get("error", "GroundingDINO failed."),
            "error": grounding_result.get("error"),
            "prompt_plans": prompt_plans,
            "skipped": skipped,
        }

    created: list[dict[str, Any]] = []
    duplicate_count = 0
    failed: list[dict[str, Any]] = []
    no_boxes: list[dict[str, Any]] = []
    for image_result in grounding_result.get("results", []):
        filename = image_result["filename"]
        candidates = image_result.get("candidates", [])
        if not candidates:
            no_boxes.append({"filename": filename, "reason": "No GroundingDINO box met the configured score threshold."})
            continue
        draft_result = create_sam2_box_drafts(filename, candidates, "groundingdino_positive_metadata")
        created.extend(draft_result.get("created", []))
        duplicate_count += int(draft_result.get("existing", 0))
        for failure in draft_result.get("failed", []):
            failed.append({
                "filename": filename,
                "prompt": failure.get("prompt"),
                "box_xyxy": failure.get("box_xyxy"),
                "error": failure.get("error") or "SAM2 draft generation failed.",
            })

    generated = sum(1 for proposal in created if proposal.get("status") == "draft")
    return {
        "ok": True,
        "generated": generated,
        "created_or_existing": len(created),
        "existing": duplicate_count,
        "failed": failed,
        "skipped": skipped,
        "no_boxes": no_boxes,
        "grounding": grounding_result.get("grounding", _grounding_status()),
        "model_load_seconds": grounding_result.get("model_load_seconds"),
        "message": f"Generated {generated} DINO/SAM2 draft proposal(s). COCO was not changed.",
        "prompt_plans": prompt_plans,
        "grounding_results": grounding_result.get("results", []),
    }


def accept_proposal(proposal_id: str) -> dict[str, Any]:
    record = get_proposal_record(proposal_id)
    if not record:
        raise FileNotFoundError(proposal_id)
    if record.get("status") not in {"draft", "needs_review", "refined"}:
        raise ValueError(f"Only draft/needs_review/refined proposals can be accepted. Current status: {record.get('status')}")
    if record.get("image_category") != "positive":
        raise ValueError("Only positive-image proposals can be accepted as vape COCO annotations.")
    proposal = record.get("proposal")
    if not proposal:
        raise ValueError("Proposal record does not contain a SAM 2 mask proposal.")
    result = append_annotation(record["filename"], {
        **proposal,
        "source": "grounded_sam2",
        "ai_proposal_id": proposal_id,
        "grounding_prompt": record.get("prompt"),
        "prompt_source": record.get("prompt_source"),
    })
    updated = _replace_proposal_record(proposal_id, {
        "status": "accepted",
        "review_decision": "accepted",
        "reviewed_at": _now(),
        "accepted_coco_annotation_id": result.get("annotation", {}).get("id"),
    })
    return {"ok": True, "proposal": updated, **result}


def reject_proposal(proposal_id: str, reason: str = "user_rejected") -> dict[str, Any]:
    record = get_proposal_record(proposal_id)
    if not record:
        raise FileNotFoundError(proposal_id)
    updated = _replace_proposal_record(proposal_id, {
        "status": "rejected",
        "review_decision": "rejected",
        "review_reason": reason,
        "reviewed_at": _now(),
    })
    return {"ok": True, "proposal": updated}


def refine_proposal_box(proposal_id: str, box_xyxy: list[float]) -> dict[str, Any]:
    record = get_proposal_record(proposal_id)
    if not record:
        raise FileNotFoundError(proposal_id)
    if record.get("status") not in {"draft", "needs_review", "refined"}:
        raise ValueError(f"Only draft/needs_review/refined proposals can be adjusted. Current status: {record.get('status')}")
    if len(box_xyxy) != 4:
        raise ValueError("box_xyxy must contain [x1, y1, x2, y2]")

    filename = record["filename"]
    image_path = resolve_curated_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    x1, y1, x2, y2 = [float(value) for value in box_xyxy]
    x1 = max(0.0, min(x1, width - 1))
    y1 = max(0.0, min(y1, height - 1))
    x2 = max(x1 + 1.0, min(x2, width))
    y2 = max(y1 + 1.0, min(y2, height))
    adjusted_box = [x1, y1, x2, y2]

    sam_result = run_proposal(filename, "box", box=adjusted_box)
    if sam_result.get("error"):
        raise ValueError(sam_result["error"])
    proposal = sam_result.get("proposal")
    if not proposal:
        raise ValueError("SAM2 did not return a mask for the adjusted box.")

    previous_boxes = list(record.get("box_edit_history", []))
    previous_boxes.append({
        "box_xyxy": record.get("box_xyxy"),
        "proposal_bbox": record.get("proposal", {}).get("bbox"),
        "edited_at": _now(),
    })
    proposal_payload = {
        **proposal,
        "proposal_id": proposal_id,
        "source": "grounded_sam2",
        "backend": "groundingdino_sam2",
        "prompt_type": "text_box",
        "grounding_prompt": record.get("prompt"),
        "grounding_box_xyxy": adjusted_box,
        "grounding": record.get("grounding", {}),
    }
    updated = _replace_proposal_record(proposal_id, {
        "status": "refined",
        "box_xyxy": adjusted_box,
        "dedupe_key": _dedupe_key(filename, record.get("prompt", "disposable vape"), adjusted_box),
        "proposal": proposal_payload,
        "box_edit_history": previous_boxes,
        "box_adjusted_at": _now(),
    })
    return {"ok": True, "proposal": updated}
