#!/usr/bin/env python3
"""Long-running GroundingDINO JSONL worker for annotation sessions."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from PIL import Image

from run_groundingdino_boxes import normalise_prompt, post_process


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CURATED_DIR = PROJECT_ROOT / "data" / "images" / "curated"


processor: Any = None
model: Any = None
loaded_model_name: str | None = None
loaded_device: str | None = None


def write(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, sort_keys=True), flush=True)


def load_model(model_name: str, requested_device: str) -> dict[str, Any]:
    global processor, model, loaded_model_name, loaded_device

    if processor is not None and model is not None and loaded_model_name == model_name and loaded_device == requested_device:
        return {"model_cached": True, "model_load_seconds": 0.0, "device": loaded_device}

    started = time.perf_counter()
    import torch
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    if requested_device == "cuda" and not torch.cuda.is_available():
        device = "cpu"
    elif requested_device == "mps" and not (getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()):
        device = "cpu"
    else:
        device = requested_device

    processor = AutoProcessor.from_pretrained(model_name)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(model_name).to(device)
    model.eval()
    loaded_model_name = model_name
    loaded_device = device
    return {
        "model_cached": False,
        "model_load_seconds": time.perf_counter() - started,
        "device": device,
    }


def run_boxes(request: dict[str, Any]) -> dict[str, Any]:
    import torch

    model_name = request.get("model", "IDEA-Research/grounding-dino-tiny")
    load_info = load_model(model_name, request.get("device", "cpu"))
    prompts = [normalise_prompt(prompt) for prompt in request.get("prompts", [])]
    filenames = request.get("filenames", [])
    box_threshold = float(request.get("box_threshold", 0.10))
    text_threshold = float(request.get("text_threshold", 0.10))
    min_score = float(request.get("min_score", 0.50))
    max_boxes_per_image = int(request.get("max_boxes_per_image", 0))
    results: list[dict[str, Any]] = []

    for filename in filenames:
        image_path = CURATED_DIR / filename
        image = Image.open(image_path).convert("RGB")
        candidates: list[dict[str, Any]] = []
        raw_candidates: list[dict[str, Any]] = []
        raw_proposal_count = 0
        for prompt in prompts:
            started = time.perf_counter()
            inputs = processor(images=image, text=prompt, return_tensors="pt").to(load_info["device"])
            with torch.no_grad():
                outputs = model(**inputs)
            result = post_process(processor, outputs, inputs.input_ids, image, box_threshold, text_threshold)
            runtime_seconds = time.perf_counter() - started

            scores = [float(score) for score in result.get("scores", []).detach().cpu().tolist()]
            boxes = [[float(value) for value in box] for box in result.get("boxes", []).detach().cpu().tolist()]
            labels = [str(label) for label in result.get("labels", [])]
            raw_proposal_count += len(scores)
            for index, (score, box) in enumerate(zip(scores, boxes)):
                raw = {
                    "filename": filename,
                    "prompt": prompt,
                    "label": labels[index] if index < len(labels) else prompt.rstrip("."),
                    "score": score,
                    "box_xyxy": box,
                    "runtime_seconds": runtime_seconds,
                    "box_threshold": box_threshold,
                    "text_threshold": text_threshold,
                    "min_score": min_score,
                    "model": model_name,
                    "device": load_info["device"],
                    "image_width": image.width,
                    "image_height": image.height,
                    "passes_min_score": score >= min_score,
                }
                raw_candidates.append(raw)
                if score >= min_score:
                    candidates.append({key: value for key, value in raw.items() if key != "passes_min_score"})

        candidates.sort(key=lambda item: item["score"], reverse=True)
        raw_candidates.sort(key=lambda item: item["score"], reverse=True)
        selected_candidates = candidates if max_boxes_per_image <= 0 else candidates[:max_boxes_per_image]
        results.append({
            "filename": filename,
            "image_width": image.width,
            "image_height": image.height,
            "raw_candidates": raw_candidates,
            "candidates": selected_candidates,
            "raw_proposal_count": raw_proposal_count,
            "candidate_count_before_limit": len(candidates),
            "max_boxes_per_image": max_boxes_per_image,
        })

    return {
        "ok": True,
        "model": model_name,
        "device": load_info["device"],
        "model_load_seconds": load_info["model_load_seconds"],
        "model_cached": load_info["model_cached"],
        "filenames": filenames,
        "prompts": prompts,
        "results": results,
    }


def main() -> int:
    write({"ok": True, "event": "ready", "worker": "groundingdino_session"})
    for line in __import__("sys").stdin:
        line = line.strip()
        if not line:
            continue
        request_id = None
        try:
            request = json.loads(line)
            request_id = request.get("request_id")
            command = request.get("cmd")
            if command == "shutdown":
                write({"ok": True, "request_id": request_id, "event": "shutdown"})
                return 0
            if command == "preload":
                load_info = load_model(request.get("model", "IDEA-Research/grounding-dino-tiny"), request.get("device", "cpu"))
                write({"ok": True, "request_id": request_id, "event": "preloaded", **load_info})
                continue
            if command == "boxes":
                write({"request_id": request_id, **run_boxes(request)})
                continue
            write({"ok": False, "request_id": request_id, "error": f"Unknown command: {command}"})
        except Exception as exc:
            import traceback
            write({"ok": False, "request_id": request_id, "error": str(exc), "traceback": traceback.format_exc()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
