#!/usr/bin/env python3
"""SAM 2 Worker — subprocess entry point.

Called by src/sam_assist.run_sam2_subprocess() from the main UAVape env.
This script runs inside the SAM 2 venv and outputs JSON to stdout.

Usage:
    ../external/sam2_venv/bin/python scripts/_sam2_worker.py '{"image_path": "...", "prompt_type": "point", "x": 100, "y": 200}'
"""
import json
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


def main():
    worker_start = time.perf_counter()
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing JSON arguments"}))
        sys.exit(1)

    try:
        args = json.loads(sys.argv[1])
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON: {e}"}))
        sys.exit(1)

    image_path = args.get("image_path")
    prompt_type = args.get("prompt_type", "point")

    if not image_path or not os.path.isfile(image_path):
        print(json.dumps({"error": f"Image not found: {image_path}"}))
        sys.exit(1)

    timings = {}

    # Load settings
    settings_start = time.perf_counter()
    import yaml
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        settings = yaml.safe_load(f)
    timings["settings_load_seconds"] = time.perf_counter() - settings_start

    import_start = time.perf_counter()
    from src.sam_assist import (
        get_sam2_last_run_timing,
        run_sam2_with_point,
        run_sam2_with_points,
        run_sam2_with_box,
        run_sam2_with_boxes,
        save_sam2_proposal,
    )
    timings["sam_import_seconds"] = time.perf_counter() - import_start

    try:
        sam_start = time.perf_counter()
        if prompt_type == "point":
            x = int(args.get("x", 0))
            y = int(args.get("y", 0))
            proposals = run_sam2_with_point(image_path, x, y, settings)
        elif prompt_type == "points":
            proposals = run_sam2_with_points(image_path, args.get("points", []), settings)
        elif prompt_type == "box":
            box = args.get("box", [0, 0, 100, 100])
            proposals = run_sam2_with_box(image_path, box, settings)
        elif prompt_type == "boxes":
            boxes = args.get("boxes", [])
            box_results = run_sam2_with_boxes(image_path, boxes, settings)
            proposals = []
            for box_result in box_results:
                proposals.extend(box_result.get("proposals", []))
        else:
            print(json.dumps({"error": f"Unknown prompt_type: {prompt_type}"}))
            sys.exit(1)
        timings["sam_total_seconds"] = time.perf_counter() - sam_start
        if proposals and isinstance(proposals[0].get("timings"), dict):
            timings.update(proposals[0]["timings"])
        else:
            timings.update(get_sam2_last_run_timing())

        # Save all proposals
        save_start = time.perf_counter()
        saved_paths = []
        for p in proposals:
            path = save_sam2_proposal(p, settings)
            saved_paths.append(path)
        timings["proposal_save_seconds"] = time.perf_counter() - save_start

        # Generate overlay for best proposal
        overlay_start = time.perf_counter()
        overlay_path = None
        if proposals:
            best = proposals[0]
            try:
                from PIL import Image
                import numpy as np

                best_mask = best.get("_mask_array")
                if best_mask is None:
                    raise RuntimeError("Best proposal did not include a reusable mask for overlay generation.")
                image = Image.open(image_path).convert("RGB")
                img_array = np.array(image)

                # Create overlay
                overlay_array = img_array.copy()
                mask_color = np.zeros_like(overlay_array)
                mask_bool = best_mask > 0
                mask_color[mask_bool] = [0, 255, 0]
                blended = (overlay_array * 0.7 + mask_color * 0.3).astype(np.uint8)

                # Draw bbox
                bbox = best.get("bbox", [0, 0, 0, 0])
                if bbox[2] > 0 and bbox[3] > 0:
                    bx, by, bw, bh = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
                    blended[max(0,by):min(by+2, blended.shape[0]), max(0,bx):min(bx+bw, blended.shape[1])] = [255, 0, 0]
                    blended[max(0,by+bh-2):min(by+bh, blended.shape[0]), max(0,bx):min(bx+bw, blended.shape[1])] = [255, 0, 0]
                    blended[max(0,by):min(by+bh, blended.shape[0]), max(0,bx):min(bx+2, blended.shape[1])] = [255, 0, 0]
                    blended[max(0,by):min(by+bh, blended.shape[0]), max(0,bx+bw-2):min(bx+bw, blended.shape[1])] = [255, 0, 0]

                # Draw prompt marker
                if prompt_type == "point":
                    # Draw small crosshair
                    cx, cy = x, y
                    for dx in range(-5, 6):
                        if 0 <= cy < blended.shape[0] and 0 <= cx+dx < blended.shape[1]:
                            blended[cy, cx+dx] = [255, 255, 0]
                        if 0 <= cy+dx < blended.shape[0] and 0 <= cx < blended.shape[1]:
                            blended[cy+dx, cx] = [255, 255, 0]

                overlay_img = Image.fromarray(blended)
                output_dir = os.path.join(
                    PROJECT_ROOT,
                    settings.get("sam_assist", {}).get("output_dir", "data/annotations/sam_assist_proposals")
                )
                overlay_path = os.path.join(output_dir, f"overlay_{os.path.basename(image_path)}")
                overlay_img.save(overlay_path, quality=90)

            except Exception as e:
                overlay_path = None
                # Non-fatal: overlay generation failure doesn't block proposals
                pass
        timings["overlay_render_seconds"] = time.perf_counter() - overlay_start

        response_proposals = []
        for p in proposals:
            response_proposals.append({k: v for k, v in p.items() if not k.startswith("_")})
        response_box_results = []
        if prompt_type == "boxes":
            for box_result in box_results:
                response_box_results.append({
                    **{k: v for k, v in box_result.items() if k != "proposals"},
                    "proposals": [
                        {k: v for k, v in p.items() if not k.startswith("_")}
                        for p in box_result.get("proposals", [])
                    ],
                })
        timings["worker_total_seconds"] = time.perf_counter() - worker_start

        result = {
            "success": True,
            "num_proposals": len(proposals),
            "proposals": response_proposals,
            "box_results": response_box_results,
            "saved_paths": saved_paths,
            "overlay_path": overlay_path,
            "timings": timings,
        }
        print(json.dumps(result))

    except Exception as e:
        import traceback
        print(json.dumps({
            "error": str(e),
            "traceback": traceback.format_exc(),
        }))
        sys.exit(1)


_CACHED_PREDICTOR = None

def load_predictor_cached(settings):
    global _CACHED_PREDICTOR
    if _CACHED_PREDICTOR is not None:
        return _CACHED_PREDICTOR
    from src.sam_assist import load_sam2_predictor
    _CACHED_PREDICTOR = load_sam2_predictor(settings)
    return _CACHED_PREDICTOR


if __name__ == "__main__":
    main()
