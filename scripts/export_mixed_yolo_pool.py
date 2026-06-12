#!/usr/bin/env python3
"""Build a YOLO pool containing real exported labels plus promoted synthetic labels."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def reset_output_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for item in path.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def class_names_from_coco() -> list[str]:
    coco_path = PROJECT_ROOT / "data" / "annotations" / "coco_master.json"
    if not coco_path.exists():
        return ["vape", "lighter"]
    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    categories = sorted(coco.get("categories", []), key=lambda item: int(item.get("id", 0)))
    return [str(category.get("name") or f"class_{index}") for index, category in enumerate(categories)] or ["vape", "lighter"]


def write_dataset_yaml(export_root: Path, class_names: list[str]) -> Path:
    yaml_path = export_root / "dataset.yaml"
    yaml_path.write_text(
        "\n".join([
            f"path: {export_root.resolve()}",
            "train: all/images",
            "val: all/images",
            "test: all/images",
            f"nc: {len(class_names)}",
            "names:",
            *[f"  {index}: {name}" for index, name in enumerate(class_names)],
            "",
        ]),
        encoding="utf-8",
    )
    return yaml_path


def copy_pair(image_src: Path, label_src: Path, image_dst: Path, label_dst: Path) -> bool:
    if not image_src.exists() or not label_src.exists():
        return False
    image_dst.parent.mkdir(parents=True, exist_ok=True)
    label_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(image_src, image_dst)
    shutil.copy2(label_src, label_dst)
    return True


def main() -> None:
    real_root = PROJECT_ROOT / "data" / "yolo_export" / "all"
    synthetic_root = PROJECT_ROOT / "data" / "synthetic" / "promoted"
    export_root = PROJECT_ROOT / "data" / "yolo_export_mixed"
    images_out = export_root / "all" / "images"
    labels_out = export_root / "all" / "labels"
    manifest_path = export_root / "export_manifest.csv"

    reset_output_dir(images_out)
    reset_output_dir(labels_out)
    for stale_file in (manifest_path, export_root / "dataset.yaml"):
        if stale_file.exists():
            stale_file.unlink()

    rows: list[dict[str, str]] = []
    real_count = 0
    synthetic_count = 0
    synthetic_missing = 0

    real_images_dir = real_root / "images"
    real_labels_dir = real_root / "labels"
    if real_images_dir.exists() and real_labels_dir.exists():
        for image_src in sorted(real_images_dir.iterdir()):
            if not image_src.is_file():
                continue
            label_src = real_labels_dir / f"{image_src.stem}.txt"
            if not copy_pair(image_src, label_src, images_out / image_src.name, labels_out / label_src.name):
                continue
            real_count += 1
            rows.append({
                "filename": image_src.name,
                "label_filename": label_src.name,
                "source_type": "real",
                "image_output": (images_out / image_src.name).relative_to(PROJECT_ROOT).as_posix(),
                "label_output": (labels_out / label_src.name).relative_to(PROJECT_ROOT).as_posix(),
                "status": "exported",
            })

    synthetic_images_dir = synthetic_root / "images"
    synthetic_labels_dir = synthetic_root / "labels"
    if synthetic_images_dir.exists() and synthetic_labels_dir.exists():
        for image_src in sorted(synthetic_images_dir.iterdir()):
            if not image_src.is_file():
                continue
            label_src = synthetic_labels_dir / f"{image_src.stem}.txt"
            dst_name = f"synthetic_{image_src.name}"
            dst_label = f"synthetic_{label_src.name}"
            if not copy_pair(image_src, label_src, images_out / dst_name, labels_out / dst_label):
                synthetic_missing += 1
                continue
            synthetic_count += 1
            rows.append({
                "filename": image_src.name,
                "label_filename": label_src.name,
                "source_type": "synthetic",
                "image_output": (images_out / dst_name).relative_to(PROJECT_ROOT).as_posix(),
                "label_output": (labels_out / dst_label).relative_to(PROJECT_ROOT).as_posix(),
                "status": "exported",
            })

    dataset_yaml = write_dataset_yaml(export_root, class_names_from_coco())
    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "filename",
            "label_filename",
            "source_type",
            "image_output",
            "label_output",
            "status",
        ])
        writer.writeheader()
        writer.writerows(rows)

    print("Mixed YOLO pool export complete.")
    print("Existing COCO-only YOLO export was not modified.")
    print(f"Real images included: {real_count}")
    print(f"Promoted synthetic images included: {synthetic_count}")
    print(f"Promoted synthetic pairs missing image/label: {synthetic_missing}")
    print(f"Images output: {images_out.relative_to(PROJECT_ROOT)}")
    print(f"Labels output: {labels_out.relative_to(PROJECT_ROOT)}")
    print(f"dataset.yaml: {dataset_yaml.relative_to(PROJECT_ROOT)}")
    print(f"Manifest: {manifest_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
