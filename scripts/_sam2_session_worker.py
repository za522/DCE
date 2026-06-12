#!/usr/bin/env python3
"""Long-running SAM2 JSONL worker for annotation sessions."""

from __future__ import annotations

import json
import os
import sys
import time


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


def write(payload: dict) -> None:
    print(json.dumps(payload), flush=True)


def clean_proposal(proposal: dict) -> dict:
    return {key: value for key, value in proposal.items() if not key.startswith("_")}


def main() -> int:
    import yaml

    from src.sam_assist import (
        get_sam2_load_timing,
        load_sam2_predictor,
        run_sam2_with_box,
        run_sam2_with_boxes,
        run_sam2_with_point,
        run_sam2_with_points,
        save_sam2_proposal,
    )

    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)

    write({"ok": True, "event": "ready", "worker": "sam2_session"})

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        started = time.perf_counter()
        try:
            request = json.loads(line)
            command = request.get("cmd")
            request_id = request.get("request_id")

            if command == "shutdown":
                write({"ok": True, "request_id": request_id, "event": "shutdown"})
                return 0

            if command == "preload":
                preload_start = time.perf_counter()
                load_sam2_predictor(settings)
                write({
                    "ok": True,
                    "request_id": request_id,
                    "event": "preloaded",
                    "timings": {
                        **get_sam2_load_timing(),
                        "preload_seconds": time.perf_counter() - preload_start,
                        "worker_request_seconds": time.perf_counter() - started,
                    },
                })
                continue

            if command != "propose":
                write({"ok": False, "request_id": request_id, "error": f"Unknown command: {command}"})
                continue

            image_path = request.get("image_path")
            prompt_type = request.get("prompt_type", "point")
            if not image_path or not os.path.isfile(image_path):
                write({"ok": False, "request_id": request_id, "error": f"Image not found: {image_path}"})
                continue

            if prompt_type == "point":
                proposals = run_sam2_with_point(image_path, int(request.get("x", 0)), int(request.get("y", 0)), settings)
                box_results = []
            elif prompt_type == "points":
                proposals = run_sam2_with_points(image_path, request.get("points", []), settings)
                box_results = []
            elif prompt_type == "box":
                proposals = run_sam2_with_box(image_path, request.get("box", [0, 0, 100, 100]), settings)
                box_results = []
            elif prompt_type == "boxes":
                box_results = run_sam2_with_boxes(image_path, request.get("boxes", []), settings)
                proposals = []
                for box_result in box_results:
                    proposals.extend(box_result.get("proposals", []))
            else:
                write({"ok": False, "request_id": request_id, "error": f"Unknown prompt_type: {prompt_type}"})
                continue

            saved_paths = [save_sam2_proposal(proposal, settings) for proposal in proposals]
            clean_box_results = []
            for box_result in box_results:
                clean_box_results.append({
                    **{key: value for key, value in box_result.items() if key != "proposals"},
                    "proposals": [clean_proposal(proposal) for proposal in box_result.get("proposals", [])],
                })

            write({
                "ok": True,
                "request_id": request_id,
                "success": True,
                "num_proposals": len(proposals),
                "proposals": [clean_proposal(proposal) for proposal in proposals],
                "box_results": clean_box_results,
                "saved_paths": saved_paths,
                "timings": {
                    "worker_request_seconds": time.perf_counter() - started,
                },
            })
        except Exception as exc:
            import traceback
            write({
                "ok": False,
                "error": str(exc),
                "traceback": traceback.format_exc(),
            })

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
