#!/usr/bin/env python3
"""Train a YOLO model from an experiment config."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to an experiment YAML config.")
    parser.add_argument("--dry-run", action="store_true", help="Print intended action without training.")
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


def main() -> int:
    args = parse_args()
    config_path = Path(args.config)
    if not config_path.exists():
        raise SystemExit(f"Config not found: {config_path}")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    model_cfg = config.get("model", {})
    data_cfg = config.get("data", {})
    training_cfg = config.get("training", {})
    output_cfg = config.get("output", {})

    dataset_yaml = Path(data_cfg["dataset_yaml"]).resolve()
    model_name = model_cfg.get("candidate", "yolo11n")
    model_weights = model_cfg.get("weights") or f"{model_name}.pt"
    project = Path(output_cfg.get("project", "experiments/ml/results/yolo_runs")).resolve()
    run_name = output_cfg.get("name", config.get("experiment_name", model_name))
    device = choose_device(str(training_cfg.get("device", "auto")))
    train_kwargs = {
        "data": str(dataset_yaml),
        "epochs": int(training_cfg.get("epochs", 50)),
        "imgsz": int(training_cfg.get("image_size", 640)),
        "batch": training_cfg.get("batch_size", "auto"),
        "seed": int(training_cfg.get("seed", 42)),
        "device": device,
        "project": str(project),
        "name": run_name,
        "exist_ok": bool(output_cfg.get("exist_ok", True)),
        "workers": int(training_cfg.get("workers", 0)),
    }

    print(f"Config: {config_path}")
    print(f"Model: {model_weights}")
    print(f"Dataset: {dataset_yaml}")
    print(f"Device: {device}")
    print("Train kwargs:")
    print(json.dumps(train_kwargs, indent=2))
    if args.dry_run:
        print("Dry run only. No model training started.")
        return 0

    try:
        from ultralytics import YOLO
    except Exception as exc:
        raise SystemExit(f"ultralytics import failed: {exc}") from exc

    model = YOLO(model_weights)
    result = model.train(**train_kwargs)
    run_dir = project / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "uavape_train_config_resolved.json").write_text(
        json.dumps({"config": config, "model_weights": model_weights, "train_kwargs": train_kwargs}, indent=2),
        encoding="utf-8",
    )
    print("Training complete.")
    print(f"Run dir: {run_dir}")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
