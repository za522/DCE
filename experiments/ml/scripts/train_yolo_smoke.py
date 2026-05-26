#!/usr/bin/env python3
"""Run a tiny YOLO smoke training job for pipeline verification only."""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data/yolo_export/smoke/dataset.yaml")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=2)
    parser.add_argument("--project", default="experiments/ml/results")
    parser.add_argument("--name", default="smoke_uavape_yolo")
    parser.add_argument("--device", default=None, help="Override device, e.g. cpu or mps.")
    return parser.parse_args()


def choose_device(override: str | None) -> str:
    if override:
        return override
    try:
        import torch

        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def load_smoke_model():
    from ultralytics import YOLO

    errors = []
    for candidate in ("yolo11n.pt", "yolov8n.pt"):
        try:
            model = YOLO(candidate)
            return model, candidate
        except Exception as exc:  # pragma: no cover - depends on local model cache/network.
            errors.append(f"{candidate}: {exc}")
    raise RuntimeError("Could not load YOLO11n or YOLOv8n. " + " | ".join(errors))


def main() -> int:
    args = parse_args()
    data = Path(args.data)
    if not data.exists():
        raise SystemExit(f"Smoke dataset YAML not found: {data}. Run make_smoke_split.py first.")

    try:
        model, model_name = load_smoke_model()
    except ModuleNotFoundError:
        raise SystemExit("Ultralytics is not installed in this environment. Install it before running the smoke train.")

    device = choose_device(args.device)
    print("SMOKE TEST ONLY: dataset is too small for meaningful accuracy.")
    print(f"model={model_name}")
    print(f"data={data}")
    print(f"device={device}")
    print(f"epochs={args.epochs}")

    project = Path(args.project).resolve()
    results = model.train(
        data=str(data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=device,
        project=str(project),
        name=args.name,
        exist_ok=True,
        verbose=True,
    )
    print(f"results={results.save_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
