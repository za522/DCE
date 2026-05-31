#!/usr/bin/env python3
"""Evaluate a trained YOLO model on a prepared YOLO split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", required=True, help="Path to trained YOLO weights.")
    parser.add_argument("--data", required=True, help="Path to YOLO dataset.yaml.")
    parser.add_argument("--split", default="test", choices=["train", "val", "test"], help="Split to evaluate.")
    parser.add_argument("--device", default="auto", help="Device: auto, cpu, mps, cuda, etc.")
    parser.add_argument("--project", default="experiments/ml/results/evaluations", help="Output project directory.")
    parser.add_argument("--name", default=None, help="Evaluation run name.")
    parser.add_argument("--image-size", type=int, default=640)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def choose_device(config_device: str) -> str:
    if config_device != "auto":
        return config_device
    try:
        import torch

        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def metric_value(metrics: dict[str, Any], key: str) -> float | None:
    value = metrics.get(key)
    if value is None:
        return None
    return round(float(value), 4)


def write_eval_summary(result: Any, save_dir: Path, weights: Path, data: Path, split: str) -> None:
    metrics = getattr(result, "results_dict", {}) or {}
    names = getattr(result, "names", {}) or {}
    maps = getattr(result, "maps", [])
    if maps is None:
        maps = []
    nt_per_class = getattr(result, "nt_per_class", [])
    if nt_per_class is None:
        nt_per_class = []
    per_class = []
    for index, class_name in names.items():
        class_index = int(index)
        per_class.append(
            {
                "class_id": class_index,
                "class_name": class_name,
                "instances": int(nt_per_class[class_index]) if class_index < len(nt_per_class) else None,
                "mAP50_95": round(float(maps[class_index]), 4) if class_index < len(maps) else None,
            }
        )

    summary = {
        "weights": str(weights),
        "dataset_yaml": str(data),
        "split": split,
        "precision": metric_value(metrics, "metrics/precision(B)"),
        "recall": metric_value(metrics, "metrics/recall(B)"),
        "mAP50": metric_value(metrics, "metrics/mAP50(B)"),
        "mAP50_95": metric_value(metrics, "metrics/mAP50-95(B)"),
        "fitness": metric_value(metrics, "fitness"),
        "per_class": per_class,
        "speed_ms_per_image": getattr(result, "speed", {}),
    }
    save_dir.mkdir(parents=True, exist_ok=True)
    (save_dir / "eval_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    lines = [
        "# YOLO Evaluation Summary",
        "",
        f"- Weights: `{weights}`",
        f"- Dataset: `{data}`",
        f"- Split: `{split}`",
        "",
        "## Metrics",
        "",
        f"- Precision: {summary['precision']}",
        f"- Recall: {summary['recall']}",
        f"- mAP@50: {summary['mAP50']}",
        f"- mAP@50:95: {summary['mAP50_95']}",
        "",
        "## Per-Class mAP@50:95",
        "",
    ]
    for row in per_class:
        lines.append(f"- {row['class_name']}: {row['mAP50_95']} ({row['instances']} instances)")
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- This is a held-out split evaluation using the trained weights.",
            "- Use validation results for model selection and this test result for the final held-out check.",
        ]
    )
    (save_dir / "eval_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    weights = Path(args.weights).expanduser().resolve()
    data = Path(args.data).expanduser().resolve()
    if not weights.exists():
        raise SystemExit(f"Weights not found: {weights}")
    if not data.exists():
        raise SystemExit(f"Dataset YAML not found: {data}")

    device = choose_device(args.device)
    run_name = args.name or f"{weights.parent.parent.name}_{args.split}"
    val_kwargs = {
        "data": str(data),
        "split": args.split,
        "imgsz": args.image_size,
        "batch": args.batch_size,
        "device": device,
        "project": str(Path(args.project).expanduser().resolve()),
        "name": run_name,
        "exist_ok": True,
    }

    print(f"Weights: {weights}")
    print(f"Dataset: {data}")
    print(f"Split: {args.split}")
    print(f"Device: {device}")
    print("Eval kwargs:")
    print(json.dumps(val_kwargs, indent=2))
    if args.dry_run:
        print("Dry run only. No evaluation started.")
        return 0

    try:
        from ultralytics import YOLO
    except Exception as exc:
        raise SystemExit(f"ultralytics import failed: {exc}") from exc

    model = YOLO(str(weights))
    result = model.val(**val_kwargs)
    write_eval_summary(result, Path(result.save_dir), weights, data, args.split)
    print("Evaluation complete.")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
