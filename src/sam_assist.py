"""
SAM 2 Visual-Prompt Annotation Assistant wrapper.

This module provides functions for using SAM 2 as an interactive annotation
assistant. Unlike SAM 3 (text-prompt concept detection), SAM 2 works with
visual prompts — the user clicks a point on the vape or draws a rough bounding
box, and SAM 2 generates a precise segmentation mask.

The mask is converted to COCO segmentation polygons and bounding boxes,
then stored as proposals until the user explicitly approves them.

SAM 2 runs in an isolated venv (../external/sam2_venv) via subprocess
to keep heavy dependencies out of the main UAVape environment.

Usage from the main UAVape env:
    from src.sam_assist import run_sam2_subprocess

Usage from within the SAM 2 venv (direct):
    from src.sam_assist import load_sam2_predictor, run_sam2_with_point
"""

import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

try:
    import numpy as np
except ImportError:
    np = None

try:
    import yaml
except ImportError:
    yaml = None

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Environment detection helpers
# ---------------------------------------------------------------------------

def get_sam2_venv_python() -> Optional[str]:
    """Return path to the SAM 2 venv Python, or None if not found."""
    candidates = [
        os.path.join(PROJECT_ROOT, "..", "external", "sam2_venv", "bin", "python"),
        os.path.join(PROJECT_ROOT, "..", "external", "sam2_venv", "Scripts", "python.exe"),
    ]
    for c in candidates:
        c = os.path.normpath(c)
        if os.path.isfile(c):
            return c
    return None


def check_sam2_available(settings: Dict[str, Any]) -> Tuple[bool, str]:
    """Check if SAM 2 can be loaded based on settings and environment."""
    sam_config = settings.get("sam_assist", {})
    if not sam_config.get("enabled", False):
        return False, "SAM 2 is disabled in settings.yaml (sam_assist.enabled = false)."

    backend = sam_config.get("backend", "sam2")
    if backend != "sam2":
        return False, f"Unknown sam_assist backend: {backend}"

    # Check if the venv exists
    venv_python = get_sam2_venv_python()
    if venv_python:
        return True, f"SAM 2 venv found at {venv_python}"

    # Fallback: check if we can import directly (running inside the venv)
    try:
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        return True, "SAM 2 is available in the current Python environment."
    except ImportError:
        return False, (
            "SAM 2 venv not found and sam2 not importable. "
            "Run: bash scripts/setup_sam2_mac.sh"
        )


# ---------------------------------------------------------------------------
# Direct API (used inside the SAM 2 venv)
# ---------------------------------------------------------------------------

_SAM2_PREDICTOR = None
_SAM2_LAST_LOAD_SECONDS = 0.0
_SAM2_MODEL_WAS_CACHED = False
_SAM2_LAST_RUN_TIMINGS: Dict[str, Any] = {}


def load_sam2_predictor(settings: Dict[str, Any]):
    """Lazy-load SAM 2 predictor. Must be called inside the SAM 2 venv."""
    global _SAM2_PREDICTOR, _SAM2_LAST_LOAD_SECONDS, _SAM2_MODEL_WAS_CACHED
    if _SAM2_PREDICTOR is not None:
        _SAM2_LAST_LOAD_SECONDS = 0.0
        _SAM2_MODEL_WAS_CACHED = True
        return _SAM2_PREDICTOR

    start = time.perf_counter()
    import torch
    from sam2.sam2_image_predictor import SAM2ImagePredictor

    sam_config = settings.get("sam_assist", {})
    checkpoint = sam_config.get("checkpoint_path", "facebook/sam2.1-hiera-tiny")
    device = sam_config.get("device", "mps")

    # Resolve device
    if device == "mps" and not (getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available()):
        device = "cpu"
    elif device == "cuda" and not torch.cuda.is_available():
        if getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"

    _SAM2_PREDICTOR = SAM2ImagePredictor.from_pretrained(checkpoint, device=device)
    _SAM2_LAST_LOAD_SECONDS = time.perf_counter() - start
    _SAM2_MODEL_WAS_CACHED = False
    return _SAM2_PREDICTOR


def get_sam2_load_timing() -> Dict[str, Any]:
    return {
        "model_load_seconds": _SAM2_LAST_LOAD_SECONDS,
        "model_cached": _SAM2_MODEL_WAS_CACHED,
    }


def get_sam2_last_run_timing() -> Dict[str, Any]:
    return dict(_SAM2_LAST_RUN_TIMINGS)


def run_sam2_with_point(
    image_path: str, x: int, y: int, settings: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Run SAM 2 with a foreground point prompt. Returns list of proposals."""
    return run_sam2_with_points(image_path, [[x, y]], settings)


def run_sam2_with_points(
    image_path: str, points_xy: List[List[int]], settings: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Run SAM 2 with one or more foreground point prompts."""
    global _SAM2_LAST_RUN_TIMINGS
    import torch
    from PIL import Image

    if not points_xy:
        return []

    timings: Dict[str, Any] = {}
    load_start = time.perf_counter()
    predictor = load_sam2_predictor(settings)
    timings.update(get_sam2_load_timing())
    timings["predictor_ready_seconds"] = time.perf_counter() - load_start
    image_start = time.perf_counter()
    image = Image.open(image_path).convert("RGB")
    img_array = np.array(image)
    img_w, img_h = image.size
    timings["image_load_seconds"] = time.perf_counter() - image_start

    normalized_points = [[int(point[0]), int(point[1])] for point in points_xy]
    point_coords = np.array(normalized_points, dtype=np.float32)
    point_labels = np.ones((len(normalized_points),), dtype=np.int32)

    inference_start = time.perf_counter()
    with torch.inference_mode():
        predictor.set_image(img_array)
        masks, scores, logits = predictor.predict(
            point_coords=point_coords,
            point_labels=point_labels,
            multimask_output=True,
        )
    timings["inference_seconds"] = time.perf_counter() - inference_start

    proposals = []
    fallback_proposals = []
    score_threshold = settings.get("sam_assist", {}).get("score_threshold", 0.5)
    max_det = settings.get("sam_assist", {}).get("max_detections_per_image", 5)

    for i in range(len(scores)):
        score = float(scores[i])
        mask = masks[i]
        bbox = mask_to_bbox(mask)
        segmentation = mask_to_polygon(mask)
        if bbox[2] <= 0 or bbox[3] <= 0:
            continue
        prompt_hits = [
            bool(mask[point_y, point_x]) if 0 <= point_y < mask.shape[0] and 0 <= point_x < mask.shape[1] else False
            for point_x, point_y in normalized_points
        ]
        proposal = {
            "source": "sam2",
            "backend": "sam2",
            "status": "proposal",
            "prompt_type": "points" if len(normalized_points) > 1 else "point",
            "point_coords": normalized_points[-1],
            "prompt_points": normalized_points,
            "image_filename": os.path.basename(image_path),
            "image_width": img_w,
            "image_height": img_h,
            "bbox": bbox,
            "segmentation": segmentation,
            "score": score,
            "mask_index": i,
            "mask_contains_prompt": all(prompt_hits),
            "mask_contains_prompt_points": prompt_hits,
            "_mask_array": mask,
        }
        fallback_proposals.append(proposal)
        if score >= score_threshold:
            proposals.append(proposal)

    if not proposals and len(normalized_points) > 1:
        proposals = sorted(fallback_proposals, key=lambda p: p["score"], reverse=True)[:1]
        for proposal in proposals:
            proposal["below_score_threshold"] = True
            proposal["score_threshold"] = score_threshold

    proposals.sort(key=lambda p: p["score"], reverse=True)
    _SAM2_LAST_RUN_TIMINGS = timings
    selected = proposals[:max_det]
    for p in selected:
        p["timings"] = timings
    return selected


def run_sam2_with_box(
    image_path: str, box_xyxy: List[float], settings: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Run SAM 2 with a bounding box prompt [x1, y1, x2, y2]."""
    global _SAM2_LAST_RUN_TIMINGS
    import torch
    from PIL import Image

    timings: Dict[str, Any] = {}
    load_start = time.perf_counter()
    predictor = load_sam2_predictor(settings)
    timings.update(get_sam2_load_timing())
    timings["predictor_ready_seconds"] = time.perf_counter() - load_start
    image_start = time.perf_counter()
    image = Image.open(image_path).convert("RGB")
    img_array = np.array(image)
    img_w, img_h = image.size
    timings["image_load_seconds"] = time.perf_counter() - image_start

    box = np.array(box_xyxy, dtype=np.float32)

    inference_start = time.perf_counter()
    with torch.inference_mode():
        predictor.set_image(img_array)
        masks, scores, logits = predictor.predict(
            box=box,
            multimask_output=True,
        )
    timings["inference_seconds"] = time.perf_counter() - inference_start

    proposals = []
    score_threshold = settings.get("sam_assist", {}).get("score_threshold", 0.5)
    max_det = settings.get("sam_assist", {}).get("max_detections_per_image", 5)

    for i in range(len(scores)):
        score = float(scores[i])
        if score < score_threshold:
            continue
        mask = masks[i]
        bbox = mask_to_bbox(mask)
        segmentation = mask_to_polygon(mask)
        if bbox[2] <= 0 or bbox[3] <= 0:
            continue
        proposals.append({
            "source": "sam2",
            "backend": "sam2",
            "status": "proposal",
            "prompt_type": "box",
            "box_xyxy": list(box_xyxy),
            "image_filename": os.path.basename(image_path),
            "image_width": img_w,
            "image_height": img_h,
            "bbox": bbox,
            "segmentation": segmentation,
            "score": score,
            "mask_index": i,
            "_mask_array": mask,
        })

    proposals.sort(key=lambda p: p["score"], reverse=True)
    _SAM2_LAST_RUN_TIMINGS = timings
    selected = proposals[:max_det]
    for p in selected:
        p["timings"] = timings
    return selected


def run_sam2_with_boxes(
    image_path: str, boxes_xyxy: List[List[float]], settings: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Run SAM 2 for multiple bounding boxes after loading the image/model once."""
    global _SAM2_LAST_RUN_TIMINGS
    import torch
    from PIL import Image

    timings: Dict[str, Any] = {}
    load_start = time.perf_counter()
    predictor = load_sam2_predictor(settings)
    timings.update(get_sam2_load_timing())
    timings["predictor_ready_seconds"] = time.perf_counter() - load_start
    image_start = time.perf_counter()
    image = Image.open(image_path).convert("RGB")
    img_array = np.array(image)
    img_w, img_h = image.size
    timings["image_load_seconds"] = time.perf_counter() - image_start

    set_image_start = time.perf_counter()
    with torch.inference_mode():
        predictor.set_image(img_array)
    timings["set_image_seconds"] = time.perf_counter() - set_image_start

    score_threshold = settings.get("sam_assist", {}).get("score_threshold", 0.5)
    max_det = settings.get("sam_assist", {}).get("max_detections_per_image", 5)
    box_results: List[Dict[str, Any]] = []
    inference_total = 0.0

    for box_index, box_xyxy in enumerate(boxes_xyxy):
        box = np.array(box_xyxy, dtype=np.float32)
        inference_start = time.perf_counter()
        with torch.inference_mode():
            masks, scores, logits = predictor.predict(
                box=box,
                multimask_output=True,
            )
        box_inference_seconds = time.perf_counter() - inference_start
        inference_total += box_inference_seconds

        proposals = []
        for i in range(len(scores)):
            score = float(scores[i])
            if score < score_threshold:
                continue
            mask = masks[i]
            bbox = mask_to_bbox(mask)
            segmentation = mask_to_polygon(mask)
            if bbox[2] <= 0 or bbox[3] <= 0:
                continue
            proposals.append({
                "source": "sam2",
                "backend": "sam2",
                "status": "proposal",
                "prompt_type": "box",
                "box_xyxy": list(box_xyxy),
                "box_index": box_index,
                "image_filename": os.path.basename(image_path),
                "image_width": img_w,
                "image_height": img_h,
                "bbox": bbox,
                "segmentation": segmentation,
                "score": score,
                "mask_index": i,
                "_mask_array": mask,
            })

        proposals.sort(key=lambda p: p["score"], reverse=True)
        selected = proposals[:max_det]
        box_timings = {
            **timings,
            "box_inference_seconds": box_inference_seconds,
            "batch_box_count": len(boxes_xyxy),
        }
        for p in selected:
            p["timings"] = box_timings
        box_results.append({
            "box_index": box_index,
            "box_xyxy": list(box_xyxy),
            "num_proposals": len(selected),
            "proposals": selected,
            "timings": box_timings,
        })

    timings["inference_seconds"] = inference_total
    timings["batch_box_count"] = len(boxes_xyxy)
    _SAM2_LAST_RUN_TIMINGS = timings
    return box_results


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def mask_to_bbox(mask) -> List[float]:
    """Convert a binary mask to COCO bbox [x, y, width, height]."""
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    if not np.any(rows) or not np.any(cols):
        return [0.0, 0.0, 0.0, 0.0]
    y1, y2 = np.where(rows)[0][[0, -1]]
    x1, x2 = np.where(cols)[0][[0, -1]]
    return [float(x1), float(y1), float(x2 - x1), float(y2 - y1)]


def mask_to_polygon(mask) -> List[List[float]]:
    """Convert a binary mask to COCO segmentation polygons via cv2."""
    try:
        import cv2
        mask_uint8 = (mask * 255).astype(np.uint8)
        contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        polygons = []
        for contour in contours:
            if contour.shape[0] >= 3:
                polygons.append(contour.flatten().tolist())
        return polygons
    except ImportError:
        return []


# ---------------------------------------------------------------------------
# Proposal persistence
# ---------------------------------------------------------------------------

def save_sam2_proposal(proposal: Dict[str, Any], settings: Dict[str, Any]) -> str:
    """Save a single proposal to the proposals output directory. Returns the file path."""
    output_dir = os.path.join(
        PROJECT_ROOT,
        settings.get("sam_assist", {}).get("output_dir", "data/annotations/sam_assist_proposals")
    )
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    uid = str(uuid.uuid4())[:8]
    filename = f"proposal_{proposal.get('image_filename', 'unknown')}_{timestamp}_{uid}.json"

    serializable_proposal = {k: v for k, v in proposal.items() if not k.startswith("_")}
    proposal_with_meta = {
        **serializable_proposal,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    path = os.path.join(output_dir, filename)
    with open(path, "w") as f:
        json.dump(proposal_with_meta, f, indent=2)
    return path


def proposal_to_coco_annotation(
    proposal: Dict[str, Any], image_id: int, category_id: int
) -> Dict[str, Any]:
    """Convert a SAM 2 proposal to a COCO annotation dict."""
    bbox = proposal["bbox"]
    area = bbox[2] * bbox[3]
    return {
        "id": int(uuid.uuid4().int >> 64) % 1000000000,
        "image_id": image_id,
        "category_id": category_id,
        "bbox": bbox,
        "segmentation": proposal.get("segmentation", []),
        "area": area,
        "iscrowd": 0,
        "source": "sam2",
        "backend": "sam2",
        "status": "approved",
        "prompt_type": proposal.get("prompt_type", "unknown"),
        "score": proposal.get("score", 0.0),
    }


# ---------------------------------------------------------------------------
# Subprocess bridge (for calling SAM 2 from the main UAVape env)
# ---------------------------------------------------------------------------

def run_sam2_subprocess(
    image_path: str,
    prompt_type: str = "point",
    point_xy: Optional[Tuple[int, int]] = None,
    points_xy: Optional[List[List[int]]] = None,
    box_xyxy: Optional[List[float]] = None,
    boxes_xyxy: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    """
    Run SAM 2 in the isolated venv via subprocess.
    Returns the parsed JSON result.

    This is the primary entry point from Streamlit / main env code.
    """
    venv_python = get_sam2_venv_python()
    if not venv_python:
        return {"error": "SAM 2 venv not found. Run: bash scripts/setup_sam2_mac.sh"}

    # Build the subprocess command
    script = os.path.join(PROJECT_ROOT, "scripts", "_sam2_worker.py")

    cmd_args = {
        "image_path": os.path.abspath(image_path),
        "prompt_type": prompt_type,
    }
    if prompt_type == "point" and point_xy:
        cmd_args["x"] = point_xy[0]
        cmd_args["y"] = point_xy[1]
    elif prompt_type == "points" and points_xy:
        cmd_args["points"] = points_xy
    elif prompt_type == "box" and box_xyxy:
        cmd_args["box"] = box_xyxy
    elif prompt_type == "boxes" and boxes_xyxy:
        cmd_args["boxes"] = boxes_xyxy

    cmd = [venv_python, script, json.dumps(cmd_args)]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=PROJECT_ROOT,
        )
        if result.returncode != 0:
            return {"error": f"SAM 2 worker failed: {result.stderr.strip()}"}

        # Parse output — worker prints JSON to stdout
        output_lines = result.stdout.strip().split("\n")
        # Find the last line that looks like JSON
        for line in reversed(output_lines):
            line = line.strip()
            if line.startswith("{") or line.startswith("["):
                return json.loads(line)
        return {"error": f"No JSON output from SAM 2 worker. stdout: {result.stdout[:500]}"}

    except subprocess.TimeoutExpired:
        return {"error": "SAM 2 timed out after 120 seconds."}
    except Exception as e:
        return {"error": str(e)}
