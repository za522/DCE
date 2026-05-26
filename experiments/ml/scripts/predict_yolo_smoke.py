#!/usr/bin/env python3
"""Run smoke-test predictions on val/test images with the latest smoke weights."""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", default=None)
    parser.add_argument("--source", default=None)
    parser.add_argument("--project", default="experiments/ml/results")
    parser.add_argument("--name", default="smoke_predictions")
    parser.add_argument("--device", default=None)
    return parser.parse_args()


def find_weights(project: Path) -> Path:
    candidates = sorted(project.glob("smoke_uavape_yolo*/weights/best.pt"))
    candidates += sorted(Path("runs/detect/experiments/ml/results").glob("smoke_uavape_yolo*/weights/best.pt"))
    if not candidates:
        candidates = sorted(project.glob("smoke_uavape_yolo*/weights/last.pt"))
        candidates += sorted(Path("runs/detect/experiments/ml/results").glob("smoke_uavape_yolo*/weights/last.pt"))
    if not candidates:
        raise SystemExit(f"No smoke weights found under {project}")
    return candidates[-1]


def choose_source(source: str | None) -> Path:
    if source:
        return Path(source)
    test_dir = Path("data/yolo_export/smoke/images/test")
    val_dir = Path("data/yolo_export/smoke/images/val")
    if test_dir.exists() and any(test_dir.iterdir()):
        return test_dir
    if val_dir.exists() and any(val_dir.iterdir()):
        return val_dir
    raise SystemExit("No smoke test/val images found. Run make_smoke_split.py first.")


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


def main() -> int:
    args = parse_args()
    try:
        from ultralytics import YOLO
    except ModuleNotFoundError:
        raise SystemExit("Ultralytics is not installed in this environment.")

    weights = Path(args.weights) if args.weights else find_weights(Path(args.project))
    source = choose_source(args.source)
    device = choose_device(args.device)
    print(f"weights={weights}")
    print(f"source={source}")
    print(f"device={device}")

    model = YOLO(str(weights))
    project = Path(args.project).resolve()
    results = model.predict(
        source=str(source),
        project=str(project),
        name=args.name,
        exist_ok=True,
        save=True,
        device=device,
    )
    save_dir = getattr(results[0], "save_dir", project / args.name) if results else project / args.name
    print(f"predictions={save_dir}")
    print(f"prediction_items={len(results)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
