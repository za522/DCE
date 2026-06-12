from __future__ import annotations

import uuid
from typing import Any

from src.sam_assist import check_sam2_available, run_sam2_subprocess

from .image_service import resolve_curated_image
from .model_session_service import run_sam2_warm
from .project import load_settings


PROPOSALS: dict[str, dict[str, Any]] = {}


def sam2_status() -> dict[str, Any]:
    available, message = check_sam2_available(load_settings())
    return {"available": available, "message": message}


def run_proposal(
    filename: str,
    prompt_type: str,
    point: dict[str, int] | None = None,
    box: list[float] | None = None,
    points: list[dict[str, int]] | None = None,
) -> dict[str, Any]:
    status = sam2_status()
    if not status["available"]:
        return {"error": status["message"], "sam2": status}
    image_path = resolve_curated_image(filename)
    if prompt_type == "point":
        if not point:
            return {"error": "point prompt requires point coordinates"}
        result = run_sam2_warm({
            "image_path": str(image_path),
            "prompt_type": "point",
            "x": int(point["x"]),
            "y": int(point["y"]),
        }) or run_sam2_subprocess(str(image_path), prompt_type="point", point_xy=(int(point["x"]), int(point["y"])))
    elif prompt_type == "points":
        if not points:
            return {"error": "points prompt requires at least one point"}
        normalized_points = [[int(item["x"]), int(item["y"])] for item in points]
        result = run_sam2_warm({
            "image_path": str(image_path),
            "prompt_type": "points",
            "points": normalized_points,
        }) or run_sam2_subprocess(str(image_path), prompt_type="points", points_xy=normalized_points)
    elif prompt_type == "box":
        if not box or len(box) != 4:
            return {"error": "box prompt requires [x1, y1, x2, y2]"}
        result = run_sam2_warm({
            "image_path": str(image_path),
            "prompt_type": "box",
            "box": box,
        }) or run_sam2_subprocess(str(image_path), prompt_type="box", box_xyxy=box)
    else:
        return {"error": f"unsupported prompt_type: {prompt_type}"}

    if result.get("error"):
        return result
    proposal_id = str(uuid.uuid4())
    proposals = result.get("proposals", [])
    selected = proposals[0] if proposals else None
    if selected:
        selected["proposal_id"] = proposal_id
        selected["image_filename"] = filename
        PROPOSALS[proposal_id] = selected
    return {
        **result,
        "proposal_id": proposal_id if selected else None,
        "proposal": selected,
        "sam2": status,
    }


def run_box_proposals(filename: str, boxes: list[list[float]]) -> dict[str, Any]:
    status = sam2_status()
    if not status["available"]:
        return {"error": status["message"], "sam2": status}
    if not boxes:
        return {"error": "boxes prompt requires at least one [x1, y1, x2, y2] box"}
    image_path = resolve_curated_image(filename)
    result = run_sam2_warm({
        "image_path": str(image_path),
        "prompt_type": "boxes",
        "boxes": boxes,
    }) or run_sam2_subprocess(str(image_path), prompt_type="boxes", boxes_xyxy=boxes)
    if result.get("error"):
        return result
    for box_result in result.get("box_results", []):
        proposal_id = str(uuid.uuid4())
        proposals = box_result.get("proposals", [])
        selected = proposals[0] if proposals else None
        if selected:
            selected["proposal_id"] = proposal_id
            selected["image_filename"] = filename
            PROPOSALS[proposal_id] = selected
        box_result["proposal_id"] = proposal_id if selected else None
        box_result["proposal"] = selected
    return {
        **result,
        "sam2": status,
    }


def get_proposal(proposal_id: str) -> dict[str, Any] | None:
    return PROPOSALS.get(proposal_id)
