#!/usr/bin/env python3
"""Run GroundingDINO box proposals for curated UAVape images.

This script is intentionally DINO-only. It does not run SAM 2 and it never
writes COCO annotations. The FastAPI proposal service calls it once per batch
so the GroundingDINO model is loaded once and reused across all requested
images/prompts.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CURATED_DIR = PROJECT_ROOT / "data" / "images" / "curated"


def post_process(processor: Any, outputs: Any, input_ids: Any, image: Image.Image, box_threshold: float, text_threshold: float) -> dict[str, Any]:
    target_sizes = [image.size[::-1]]
    try:
        return processor.post_process_grounded_object_detection(
            outputs,
            input_ids,
            box_threshold=box_threshold,
            text_threshold=text_threshold,
            target_sizes=target_sizes,
        )[0]
    except TypeError:
        return processor.post_process_grounded_object_detection(
            outputs,
            input_ids,
            threshold=box_threshold,
            text_threshold=text_threshold,
            target_sizes=target_sizes,
        )[0]


def normalise_prompt(prompt: str) -> str:
    prompt = prompt.strip().lower()
    return prompt if prompt.endswith(".") else f"{prompt}."


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate GroundingDINO box proposals as JSON.")
    parser.add_argument("--model", default="IDEA-Research/grounding-dino-tiny")
    parser.add_argument("--filenames-json", required=True, help="JSON list of curated image filenames.")
    parser.add_argument("--prompts-json", required=True, help="JSON list of text prompts.")
    parser.add_argument("--box-threshold", type=float, default=0.10)
    parser.add_argument("--text-threshold", type=float, default=0.10)
    parser.add_argument("--min-score", type=float, default=0.50)
    parser.add_argument("--max-boxes-per-image", type=int, default=0, help="0 means no limit.")
    parser.add_argument("--device", default="cpu", choices=["cpu", "mps", "cuda"])
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    if args.device == "cuda" and not torch.cuda.is_available():
        device = "cpu"
    elif args.device == "mps" and not (getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()):
        device = "cpu"
    else:
        device = args.device

    filenames = json.loads(args.filenames_json)
    prompts = [normalise_prompt(prompt) for prompt in json.loads(args.prompts_json)]

    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(args.model).to(device)
    model.eval()
    model_load_seconds = time.perf_counter() - load_started

    results: list[dict[str, Any]] = []
    for filename in filenames:
        image_path = CURATED_DIR / filename
        image = Image.open(image_path).convert("RGB")
        candidates: list[dict[str, Any]] = []
        raw_candidates: list[dict[str, Any]] = []
        raw_proposal_count = 0
        for prompt in prompts:
            started = time.perf_counter()
            inputs = processor(images=image, text=prompt, return_tensors="pt").to(device)
            with torch.no_grad():
                outputs = model(**inputs)
            result = post_process(processor, outputs, inputs.input_ids, image, args.box_threshold, args.text_threshold)
            runtime_seconds = time.perf_counter() - started

            scores = [float(score) for score in result.get("scores", []).detach().cpu().tolist()]
            boxes = [[float(value) for value in box] for box in result.get("boxes", []).detach().cpu().tolist()]
            labels = [str(label) for label in result.get("labels", [])]
            raw_proposal_count += len(scores)
            for index, (score, box) in enumerate(zip(scores, boxes)):
                raw_candidates.append({
                    "filename": filename,
                    "prompt": prompt,
                    "label": labels[index] if index < len(labels) else prompt.rstrip("."),
                    "score": score,
                    "box_xyxy": box,
                    "runtime_seconds": runtime_seconds,
                    "box_threshold": args.box_threshold,
                    "text_threshold": args.text_threshold,
                    "min_score": args.min_score,
                    "model": args.model,
                    "device": device,
                    "image_width": image.width,
                    "image_height": image.height,
                    "passes_min_score": score >= args.min_score,
                })
                if score < args.min_score:
                    continue
                candidates.append({
                    "filename": filename,
                    "prompt": prompt,
                    "label": labels[index] if index < len(labels) else prompt.rstrip("."),
                    "score": score,
                    "box_xyxy": box,
                    "runtime_seconds": runtime_seconds,
                    "box_threshold": args.box_threshold,
                    "text_threshold": args.text_threshold,
                    "min_score": args.min_score,
                    "model": args.model,
                    "device": device,
                    "image_width": image.width,
                    "image_height": image.height,
                })

        candidates.sort(key=lambda item: item["score"], reverse=True)
        raw_candidates.sort(key=lambda item: item["score"], reverse=True)
        selected_candidates = candidates if args.max_boxes_per_image <= 0 else candidates[:args.max_boxes_per_image]
        results.append({
            "filename": filename,
            "image_width": image.width,
            "image_height": image.height,
            "raw_candidates": raw_candidates,
            "candidates": selected_candidates,
            "raw_proposal_count": raw_proposal_count,
            "candidate_count_before_limit": len(candidates),
            "max_boxes_per_image": args.max_boxes_per_image,
        })

    print(json.dumps({
        "ok": True,
        "model": args.model,
        "device": device,
        "model_load_seconds": model_load_seconds,
        "filenames": filenames,
        "prompts": prompts,
        "results": results,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
