#!/usr/bin/env python3
"""Create a tiny deterministic YOLO smoke-test split from the UAVape pool."""

from __future__ import annotations

import argparse
import csv
import random
import shutil
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", default="data/yolo_export/all")
    parser.add_argument("--out", default="data/yolo_export/smoke")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true", default=True)
    return parser.parse_args()


def split_items(items: list[Path]) -> dict[str, list[Path]]:
    n = len(items)
    if n == 0:
        return {"train": [], "val": [], "test": []}
    if n == 1:
        print("WARNING: only 1 image found; creating train-only smoke split.")
        return {"train": items, "val": [], "test": []}
    if n == 2:
        print("WARNING: only 2 images found; creating train/val smoke split without test.")
        return {"train": items[:1], "val": items[1:], "test": []}

    train_count = max(1, int(round(n * 0.7)))
    val_count = max(1, int(round(n * 0.2)))
    if train_count + val_count >= n:
        train_count = max(1, n - 2)
        val_count = 1
    test_count = n - train_count - val_count
    if test_count == 0 and n >= 3:
        test_count = 1
        train_count = max(1, train_count - 1)

    return {
        "train": items[:train_count],
        "val": items[train_count : train_count + val_count],
        "test": items[train_count + val_count : train_count + val_count + test_count],
    }


def count_boxes(label_path: Path) -> int:
    return sum(1 for line in label_path.read_text(encoding="utf-8").splitlines() if line.strip())


def main() -> int:
    args = parse_args()
    pool = Path(args.pool)
    out = Path(args.out)
    images_dir = pool / "images"
    labels_dir = pool / "labels"

    if not images_dir.exists() or not labels_dir.exists():
        raise SystemExit(f"Missing YOLO pool at {pool}. Run scripts/export_coco_to_yolo_pool.py first.")

    images = sorted(p for p in images_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)
    pairs: list[tuple[Path, Path]] = []
    missing_labels: list[str] = []
    for image in images:
        label = labels_dir / f"{image.stem}.txt"
        if label.exists():
            pairs.append((image, label))
        else:
            missing_labels.append(image.name)

    if missing_labels:
        raise SystemExit(f"Missing labels for: {', '.join(missing_labels[:10])}")
    if not pairs:
        raise SystemExit(f"No labelled images found under {pool}")

    rng = random.Random(args.seed)
    shuffled_images = [image for image, _ in pairs]
    rng.shuffle(shuffled_images)
    splits = split_items(shuffled_images)

    if out.exists() and args.force:
        shutil.rmtree(out)

    rows = []
    for split, split_images in splits.items():
        for image in split_images:
            label = labels_dir / f"{image.stem}.txt"
            image_out = out / "images" / split / image.name
            label_out = out / "labels" / split / label.name
            image_out.parent.mkdir(parents=True, exist_ok=True)
            label_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(image, image_out)
            shutil.copy2(label, label_out)
            boxes = count_boxes(label)
            rows.append({"filename": image.name, "split": split, "label": label.name, "boxes": boxes})

    (out / "dataset.yaml").write_text(
        "\n".join(
            [
                f"path: {out.resolve()}",
                "train: images/train",
                "val: images/val",
                "test: images/test",
                "names:",
                "  0: vape",
                "",
            ]
        ),
        encoding="utf-8",
    )
    with (out / "split_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "split", "label", "boxes"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"source_pool={pool}")
    print(f"output_split={out}")
    print(f"images={len(pairs)}")
    print(f"boxes={sum(int(row['boxes']) for row in rows)}")
    for split in ("train", "val", "test"):
        split_rows = [row for row in rows if row["split"] == split]
        print(f"{split}_images={len(split_rows)}")
        print(f"{split}_boxes={sum(int(row['boxes']) for row in split_rows)}")
    print(f"dataset_yaml={out / 'dataset.yaml'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
