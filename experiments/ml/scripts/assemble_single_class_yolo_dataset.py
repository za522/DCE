#!/usr/bin/env python3
"""Assemble single-class vape YOLO experiment datasets.

This script combines one or more YOLO pools into experiment-ready variants while
preserving provenance. It does not edit COCO, the app annotation state, or any
source pool.

All output labels are remapped to:

    0 = vape

Use cases:

- real-only baseline from UAVape's YOLO export
- real + promoted synthetic
- real + filtered external vape datasets
- hard-negative images with empty labels
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
from dataclasses import dataclass
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass(frozen=True)
class SourceSpec:
    name: str
    source_type: str
    images_dir: Path
    labels_dir: Path
    class_id: int
    annotation_origin: str


@dataclass(frozen=True)
class Sample:
    source_name: str
    source_type: str
    annotation_origin: str
    source_image: Path
    source_label: Path | None
    output_stem: str
    box_count: int
    is_hard_negative: bool = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", required=True, help="Variant name, e.g. real_only or real_synthetic.")
    parser.add_argument("--out-root", default="experiments/ml/results/single_class_variants")
    parser.add_argument("--real-pool", default="data/yolo_export/all", help="YOLO pool with images/ and labels/.")
    parser.add_argument("--include-real", action="store_true", default=False)
    parser.add_argument("--synthetic-pool", default="data/synthetic/promoted", help="Promoted synthetic pool with images/ and labels/.")
    parser.add_argument("--include-synthetic", action="store_true", default=False)
    parser.add_argument(
        "--external-pool",
        action="append",
        default=[],
        help=(
            "External YOLO pool to include. Format: name=PATH[:class_id]. "
            "Example: roboflow=experiments/ml/results/external/yolo_pool:2"
        ),
    )
    parser.add_argument(
        "--hard-negatives",
        action="append",
        default=[],
        help="Directory of no-vape hard-negative images. Can be passed multiple times.",
    )
    parser.add_argument("--train", type=float, default=0.7)
    parser.add_argument("--val", type=float, default=0.2)
    parser.add_argument("--test", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--non-real-train-only",
        action="store_true",
        help="Put synthetic/external/hard-negative samples in train only; split only real samples into train/val/test.",
    )
    parser.add_argument("--copy", action="store_true", help="Copy files instead of symlinking.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing variant directory.")
    return parser.parse_args()


def source_pool_dirs(pool: Path) -> tuple[Path, Path]:
    if (pool / "images").exists() and (pool / "labels").exists():
        return pool / "images", pool / "labels"
    if (pool / "all" / "images").exists() and (pool / "all" / "labels").exists():
        return pool / "all" / "images", pool / "all" / "labels"
    raise SystemExit(f"Could not find images/ and labels/ under {pool}")


def parse_external_pool(value: str) -> SourceSpec:
    if "=" not in value:
        raise SystemExit(f"External pool must be name=PATH[:class_id], got: {value}")
    name, rest = value.split("=", 1)
    class_id = 0
    path_text = rest
    maybe_path, sep, maybe_class = rest.rpartition(":")
    if sep and maybe_class.isdigit():
        path_text = maybe_path
        class_id = int(maybe_class)
    pool = Path(path_text).expanduser()
    images_dir, labels_dir = source_pool_dirs(pool)
    return SourceSpec(
        name=name,
        source_type="external",
        images_dir=images_dir,
        labels_dir=labels_dir,
        class_id=class_id,
        annotation_origin="external_converted",
    )


def unique_stem(source_type: str, source_name: str, image_path: Path) -> str:
    safe_source = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in source_name.lower())
    return f"{source_type}_{safe_source}_{image_path.stem}"


def remap_label(label_path: Path, keep_class_id: int) -> tuple[str, int]:
    rows = []
    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) != 5:
            continue
        try:
            class_id = int(float(parts[0]))
        except ValueError:
            continue
        if class_id != keep_class_id:
            continue
        rows.append(" ".join(["0", *parts[1:]]))
    return ("\n".join(rows) + ("\n" if rows else ""), len(rows))


def collect_source_samples(spec: SourceSpec) -> list[Sample]:
    samples = []
    for image_path in sorted(spec.images_dir.iterdir()):
        if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTS:
            continue
        label_path = spec.labels_dir / f"{image_path.stem}.txt"
        if not label_path.exists():
            continue
        _, box_count = remap_label(label_path, spec.class_id)
        if box_count == 0:
            continue
        samples.append(
            Sample(
                source_name=spec.name,
                source_type=spec.source_type,
                annotation_origin=spec.annotation_origin,
                source_image=image_path,
                source_label=label_path,
                output_stem=unique_stem(spec.source_type, spec.name, image_path),
                box_count=box_count,
            )
        )
    return samples


def collect_hard_negative_samples(directory: Path) -> list[Sample]:
    if not directory.exists():
        raise SystemExit(f"Hard-negative directory not found: {directory}")
    samples = []
    for image_path in sorted(directory.iterdir()):
        if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTS:
            continue
        samples.append(
            Sample(
                source_name=directory.name,
                source_type="hard_negative",
                annotation_origin="empty_label",
                source_image=image_path,
                source_label=None,
                output_stem=unique_stem("hard_negative", directory.name, image_path),
                box_count=0,
                is_hard_negative=True,
            )
        )
    return samples


def link_or_copy(src: Path, dst: Path, copy: bool) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    if copy:
        shutil.copy2(src, dst)
    else:
        dst.symlink_to(src.resolve())


def split_samples(samples: list[Sample], train: float, val: float, test: float, seed: int) -> dict[str, list[Sample]]:
    if round(train + val + test, 6) != 1.0:
        raise SystemExit("Split ratios must sum to 1.0")
    shuffled = list(samples)
    random.Random(seed).shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * train)
    n_val = int(n * val)
    return {
        "train": shuffled[:n_train],
        "val": shuffled[n_train : n_train + n_val],
        "test": shuffled[n_train + n_val :],
    }


def split_with_non_real_train_only(samples: list[Sample], train: float, val: float, test: float, seed: int) -> dict[str, list[Sample]]:
    real_samples = [sample for sample in samples if sample.source_type == "real"]
    non_real_samples = [sample for sample in samples if sample.source_type != "real"]
    if not real_samples:
        raise SystemExit("--non-real-train-only requires at least one real sample for validation/test splitting.")
    splits = split_samples(real_samples, train, val, test, seed)
    rng = random.Random(seed + 1)
    rng.shuffle(non_real_samples)
    splits["train"].extend(non_real_samples)
    return splits


def write_dataset_yaml(out_dir: Path) -> None:
    (out_dir / "dataset.yaml").write_text(
        "\n".join(
            [
                f"path: {out_dir.resolve()}",
                "train: train/images",
                "val: val/images",
                "test: test/images",
                "nc: 1",
                "names:",
                "  0: vape",
                "",
            ]
        ),
        encoding="utf-8",
    )


def source_specs_from_args(args: argparse.Namespace) -> list[SourceSpec]:
    specs = []
    if args.include_real:
        images_dir, labels_dir = source_pool_dirs(Path(args.real_pool))
        specs.append(
            SourceSpec(
                name="uavape_real",
                source_type="real",
                images_dir=images_dir,
                labels_dir=labels_dir,
                class_id=0,
                annotation_origin="human_coco",
            )
        )
    if args.include_synthetic:
        images_dir, labels_dir = source_pool_dirs(Path(args.synthetic_pool))
        specs.append(
            SourceSpec(
                name="uavape_synthetic",
                source_type="synthetic",
                images_dir=images_dir,
                labels_dir=labels_dir,
                class_id=0,
                annotation_origin="synthetic_generated",
            )
        )
    specs.extend(parse_external_pool(value) for value in args.external_pool)
    return specs


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_root) / args.variant
    if out_dir.exists() and any(out_dir.iterdir()):
        if not args.force:
            raise SystemExit(f"{out_dir} exists. Pass --force to overwrite.")
        shutil.rmtree(out_dir)

    samples: list[Sample] = []
    source_counts = {}
    for spec in source_specs_from_args(args):
        source_samples = collect_source_samples(spec)
        source_counts[spec.name] = len(source_samples)
        samples.extend(source_samples)
    for hard_negative_dir in args.hard_negatives:
        negative_samples = collect_hard_negative_samples(Path(hard_negative_dir).expanduser())
        source_counts[f"hard_negative:{hard_negative_dir}"] = len(negative_samples)
        samples.extend(negative_samples)

    if not samples:
        raise SystemExit("No samples collected. Check include flags and source paths.")

    source_specs = source_specs_from_args(args)
    source_class_lookup = {(spec.source_type, spec.name): spec.class_id for spec in source_specs}

    if args.non_real_train_only:
        splits = split_with_non_real_train_only(samples, args.train, args.val, args.test, args.seed)
    else:
        splits = split_samples(samples, args.train, args.val, args.test, args.seed)
    manifest_rows = []
    for split, split_samples_list in splits.items():
        for sample in split_samples_list:
            output_image_name = f"{sample.output_stem}{sample.source_image.suffix.lower()}"
            output_label_name = f"{sample.output_stem}.txt"
            output_image = out_dir / split / "images" / output_image_name
            output_label = out_dir / split / "labels" / output_label_name
            link_or_copy(sample.source_image, output_image, args.copy)
            if sample.source_label is None:
                output_label.parent.mkdir(parents=True, exist_ok=True)
                output_label.write_text("", encoding="utf-8")
            else:
                keep_class_id = source_class_lookup.get((sample.source_type, sample.source_name), 0)
                label_text, _ = remap_label(sample.source_label, keep_class_id)
                output_label.parent.mkdir(parents=True, exist_ok=True)
                output_label.write_text(label_text, encoding="utf-8")
            manifest_rows.append(
                {
                    "variant": args.variant,
                    "split": split,
                    "output_image": output_image.relative_to(out_dir).as_posix(),
                    "output_label": output_label.relative_to(out_dir).as_posix(),
                    "source_type": sample.source_type,
                    "source_name": sample.source_name,
                    "annotation_origin": sample.annotation_origin,
                    "source_image": str(sample.source_image),
                    "source_label": str(sample.source_label) if sample.source_label else "",
                    "box_count": sample.box_count,
                    "is_hard_negative": sample.is_hard_negative,
                }
            )

    write_dataset_yaml(out_dir)
    with (out_dir / "provenance_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = [
            "variant",
            "split",
            "output_image",
            "output_label",
            "source_type",
            "source_name",
            "annotation_origin",
            "source_image",
            "source_label",
            "box_count",
            "is_hard_negative",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)

    summary = {
        "variant": args.variant,
        "output_dir": str(out_dir),
        "class_names": ["vape"],
        "source_counts": source_counts,
        "split_counts": {split: len(split_samples_list) for split, split_samples_list in splits.items()},
        "total_samples": len(samples),
        "total_boxes": sum(sample.box_count for sample in samples),
        "hard_negatives": sum(1 for sample in samples if sample.is_hard_negative),
        "seed": args.seed,
        "ratios": {"train": args.train, "val": args.val, "test": args.test},
        "non_real_train_only": args.non_real_train_only,
    }
    (out_dir / "assembly_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
