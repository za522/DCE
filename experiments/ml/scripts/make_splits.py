#!/usr/bin/env python3
"""Create YOLO train/val/test splits from an unsplit YOLO annotation pool.

This script is intentionally lightweight and does not train a model. It expects
images and labels from `scripts/export_coco_to_yolo_pool.py`.
"""

from __future__ import annotations

import argparse
import csv
import random
import shutil
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", default="data/yolo_export/all", help="YOLO pool containing images/ and labels/.")
    parser.add_argument("--out", default="experiments/ml/results/splits/uavape_default")
    parser.add_argument("--train", type=float, default=0.7)
    parser.add_argument("--val", type=float, default=0.2)
    parser.add_argument("--test", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--copy", action="store_true", help="Copy files instead of symlinking.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output split directory.")
    return parser.parse_args()


def link_or_copy(src: Path, dst: Path, copy: bool) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if copy:
        shutil.copy2(src, dst)
        return
    target = src.resolve()
    dst.symlink_to(target)


def read_names_from_pool(pool: Path) -> list[str]:
    dataset_yaml = pool / "dataset.yaml"
    if not dataset_yaml.exists():
        dataset_yaml = pool.parent / "dataset.yaml"
    if not dataset_yaml.exists():
        return ["vape"]
    names = []
    in_names = False
    for line in dataset_yaml.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped == "names:":
            in_names = True
            continue
        if in_names:
            if not stripped:
                continue
            if not line.startswith(" ") and not line.startswith("\t"):
                break
            if ":" in stripped:
                _, value = stripped.split(":", 1)
                names.append(value.strip().strip("\"'"))
    return names or ["vape"]


def write_dataset_yaml(out_dir: Path, class_names: list[str]) -> None:
    lines = [
        f"path: {out_dir.resolve()}",
        "train: train/images",
        "val: val/images",
        "test: test/images",
        "names:",
    ]
    for class_id, name in enumerate(class_names):
        lines.append(f"  {class_id}: {name}")
    lines.append("")
    (out_dir / "dataset.yaml").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def main() -> int:
    args = parse_args()
    pool = Path(args.pool)
    images_dir = pool / "images"
    labels_dir = pool / "labels"
    out_dir = Path(args.out)

    if round(args.train + args.val + args.test, 6) != 1.0:
        raise SystemExit("Split ratios must sum to 1.0")
    if not images_dir.exists() or not labels_dir.exists():
        raise SystemExit(f"Missing YOLO pool images/labels under {pool}")
    if out_dir.exists() and any(out_dir.iterdir()):
        if not args.force:
            raise SystemExit(f"{out_dir} already exists and is not empty. Pass --force to overwrite.")
        shutil.rmtree(out_dir)

    images = sorted(p for p in images_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)
    if not images:
        raise SystemExit(f"No images found in {images_dir}")

    rng = random.Random(args.seed)
    rng.shuffle(images)

    n = len(images)
    n_train = int(n * args.train)
    n_val = int(n * args.val)
    splits = {
        "train": images[:n_train],
        "val": images[n_train : n_train + n_val],
        "test": images[n_train + n_val :],
    }

    rows = []
    for split, split_images in splits.items():
        for image_path in split_images:
            label_path = labels_dir / f"{image_path.stem}.txt"
            if not label_path.exists():
                raise SystemExit(f"Missing label for {image_path.name}: {label_path}")
            link_or_copy(image_path, out_dir / split / "images" / image_path.name, args.copy)
            link_or_copy(label_path, out_dir / split / "labels" / label_path.name, args.copy)
            rows.append({"filename": image_path.name, "split": split, "label_file": label_path.name})

    write_dataset_yaml(out_dir, read_names_from_pool(pool))
    with (out_dir / "split_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "split", "label_file"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Created split at {out_dir}")
    for split, split_images in splits.items():
        print(f"{split}: {len(split_images)} images")
    print("dataset_yaml:", out_dir / "dataset.yaml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
