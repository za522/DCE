#!/usr/bin/env python3
"""Benchmark GroundingDINO prompt quality for UAVape draft proposals.

This intentionally does not run SAM 2 and does not write COCO annotations.
It loads GroundingDINO once, runs all image/prompt combinations in a single
Python process, and writes JSONL records for later inspection.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "annotations" / "groundingdino_prompt_benchmark.jsonl"
DEFAULT_PROMPTS = ["vape.", "disposable vape.", "e-cigarette."]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def load_metadata(log_path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not log_path.exists():
        return records
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def select_images(records: list[dict[str, Any]], curated_dir: Path, category: str, limit: int) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for record in records:
        filename = record.get("filename")
        if not filename or filename in seen:
            continue
        image_category = record.get("image_category") or record.get("category")
        if record.get("curation_stage") != "curated" or image_category != category:
            continue
        path = curated_dir / filename
        if not path.exists() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        selected.append(record)
        seen.add(filename)
        if len(selected) >= limit:
            break
    return selected


def normalise_prompt(prompt: str) -> str:
    prompt = prompt.strip().lower()
    if not prompt.endswith("."):
        prompt = f"{prompt}."
    return prompt


def post_process(processor: Any, outputs: Any, input_ids: Any, image: Image.Image, box_threshold: float, text_threshold: float) -> dict[str, Any]:
    target_sizes = [image.size[::-1]]
    try:
        result = processor.post_process_grounded_object_detection(
            outputs,
            input_ids,
            box_threshold=box_threshold,
            text_threshold=text_threshold,
            target_sizes=target_sizes,
        )[0]
    except TypeError:
        result = processor.post_process_grounded_object_detection(
            outputs,
            input_ids,
            threshold=box_threshold,
            text_threshold=text_threshold,
            target_sizes=target_sizes,
        )[0]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark GroundingDINO prompts on curated positives and hard negatives.")
    parser.add_argument("--model", default="IDEA-Research/grounding-dino-tiny")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--positive-limit", type=int, default=5)
    parser.add_argument("--hard-negative-limit", type=int, default=5)
    parser.add_argument("--box-threshold", type=float, default=0.10)
    parser.add_argument("--text-threshold", type=float, default=0.10)
    parser.add_argument("--device", default="cpu", choices=["cpu", "mps", "cuda"])
    parser.add_argument("--prompt", action="append", dest="prompts", help="Prompt to test. Repeatable.")
    args = parser.parse_args()

    print("Importing torch...", flush=True)
    import torch
    print(f"Imported torch {torch.__version__}.", flush=True)
    print("Importing transformers GroundingDINO classes...", flush=True)
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
    print("Imported transformers classes.", flush=True)

    if args.device == "cuda" and not torch.cuda.is_available():
        print("CUDA requested but unavailable; falling back to CPU.", flush=True)
        device = "cpu"
    elif args.device == "mps" and not (getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()):
        print("MPS requested but unavailable; falling back to CPU.", flush=True)
        device = "cpu"
    else:
        device = args.device

    prompts = [normalise_prompt(prompt) for prompt in (args.prompts or DEFAULT_PROMPTS)]
    records = load_metadata(PROJECT_ROOT / "data" / "metadata" / "download_log.jsonl")
    curated_dir = PROJECT_ROOT / "data" / "images" / "curated"
    images = [
        *select_images(records, curated_dir, "positive", args.positive_limit),
        *select_images(records, curated_dir, "hard_negative", args.hard_negative_limit),
    ]

    if not images:
        raise SystemExit("No curated positive/hard_negative images found.")

    print(f"Loading GroundingDINO once: {args.model}", flush=True)
    processor = AutoProcessor.from_pretrained(args.model)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(args.model).to(device)
    model.eval()
    print(f"Model ready on {device}. Images={len(images)} prompts={len(prompts)}", flush=True)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    run_started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(output_path, "a", encoding="utf-8") as out:
        for image_index, record in enumerate(images, start=1):
            filename = record["filename"]
            image_path = curated_dir / filename
            image_category = record.get("image_category") or record.get("category")
            image_id = record.get("image_id") or filename
            image = Image.open(image_path).convert("RGB")
            for prompt in prompts:
                started = time.perf_counter()
                inputs = processor(images=image, text=prompt, return_tensors="pt").to(device)
                with torch.no_grad():
                    outputs = model(**inputs)
                result = post_process(processor, outputs, inputs.input_ids, image, args.box_threshold, args.text_threshold)
                runtime = time.perf_counter() - started

                scores = [float(score) for score in result.get("scores", []).detach().cpu().tolist()]
                boxes = [
                    [float(value) for value in box]
                    for box in result.get("boxes", []).detach().cpu().tolist()
                ]
                labels = [str(label) for label in result.get("labels", [])]
                row = {
                    "run_started_at": run_started_at,
                    "image_id": image_id,
                    "filename": filename,
                    "image_category": image_category,
                    "prompt": prompt,
                    "proposal_count": len(scores),
                    "top_box_score": max(scores) if scores else 0.0,
                    "all_box_scores": scores,
                    "bbox_count_above_threshold": sum(1 for score in scores if score >= args.box_threshold),
                    "runtime_seconds": runtime,
                    "box_threshold": args.box_threshold,
                    "text_threshold": args.text_threshold,
                    "labels": labels,
                    "boxes_xyxy": boxes,
                    "model": args.model,
                    "device": device,
                    "image_width": image.width,
                    "image_height": image.height,
                }
                out.write(json.dumps(row, sort_keys=True) + "\n")
                print(
                    f"[{image_index}/{len(images)}] {image_category} {filename} | {prompt} "
                    f"count={row['proposal_count']} top={row['top_box_score']:.3f} "
                    f"time={runtime:.2f}s",
                    flush=True,
                )

    print(f"Wrote benchmark JSONL: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
