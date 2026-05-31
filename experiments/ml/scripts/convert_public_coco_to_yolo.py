#!/usr/bin/env python3
"""Convert a public COCO-style dataset into a YOLO pool.

This is intended for inspected public datasets such as UAVVaste. It preserves
the original dataset outside Git and writes converted YOLO labels to an ignored
experiment output folder.
"""

from __future__ import annotations

import argparse
import json
import shutil
from collections import defaultdict
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coco-json", required=True)
    parser.add_argument("--images-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--class-id", type=int, default=0, help="YOLO class id to write.")
    parser.add_argument("--copy", action="store_true", help="Copy images instead of symlinking.")
    return parser.parse_args()


def yolo_row(bbox: list[float], width: float, height: float, class_id: int) -> str:
    x, y, w, h = bbox
    cx = (x + w / 2) / width
    cy = (y + h / 2) / height
    return f"{class_id} {cx:.6f} {cy:.6f} {w / width:.6f} {h / height:.6f}"


def link_or_copy(src: Path, dst: Path, copy: bool) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if copy:
        shutil.copy2(src, dst)
    else:
        dst.symlink_to(src.resolve())


def main() -> int:
    args = parse_args()
    coco = json.loads(Path(args.coco_json).read_text(encoding="utf-8"))
    images_dir = Path(args.images_dir)
    out = Path(args.out)
    out_images = out / "images"
    out_labels = out / "labels"
    out_images.mkdir(parents=True, exist_ok=True)
    out_labels.mkdir(parents=True, exist_ok=True)

    images = {img["id"]: img for img in coco.get("images", [])}
    anns_by_image = defaultdict(list)
    for ann in coco.get("annotations", []):
        if "bbox" in ann:
            anns_by_image[ann["image_id"]].append(ann)

    exported_images = 0
    exported_boxes = 0
    for image_id, anns in anns_by_image.items():
        image = images.get(image_id)
        if not image:
            continue
        src = images_dir / image["file_name"]
        if not src.exists() or src.suffix.lower() not in IMAGE_EXTS:
            print(f"missing image: {src}")
            continue
        link_or_copy(src, out_images / src.name, args.copy)
        rows = [yolo_row(ann["bbox"], image["width"], image["height"], args.class_id) for ann in anns]
        (out_labels / f"{src.stem}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
        exported_images += 1
        exported_boxes += len(rows)

    (out / "dataset.yaml").write_text(
        f"path: {out.resolve()}\ntrain: images\nval: images\nnames:\n  {args.class_id}: litter\n",
        encoding="utf-8",
    )
    print(f"exported_images={exported_images}")
    print(f"exported_boxes={exported_boxes}")
    print(f"out={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
