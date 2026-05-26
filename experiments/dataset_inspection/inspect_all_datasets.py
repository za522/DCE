#!/usr/bin/env python3
"""Inspect all locally available datasets listed in the public dataset registry."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "experiments" / "dataset_inspection"))

from inspect_dataset_structure import inspect_dataset  # noqa: E402

REGISTRY_PATH = PROJECT_ROOT / "external_datasets" / "manifests" / "dataset_registry.json"
SUMMARY_JSON = PROJECT_ROOT / "external_datasets" / "manifests" / "inspection_summary.json"
SUMMARY_CSV = PROJECT_ROOT / "external_datasets" / "manifests" / "inspection_summary.csv"


def main() -> None:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    summaries = []
    skipped = []
    for entry in registry:
        local_path = entry.get("local_path")
        dataset_path = PROJECT_ROOT / local_path if local_path else None
        if not dataset_path or not dataset_path.exists():
            skipped.append({"dataset_name": entry.get("dataset_name"), "reason": "local_path_missing_or_not_downloaded"})
            continue
        summaries.append(inspect_dataset(entry.get("dataset_name", entry.get("short_name", "unknown")), dataset_path))

    output = {
        "inspected_count": len(summaries),
        "skipped_count": len(skipped),
        "summaries": summaries,
        "skipped": skipped,
    }
    SUMMARY_JSON.write_text(json.dumps(output, indent=2), encoding="utf-8")

    with SUMMARY_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "dataset_name",
            "path",
            "exists",
            "image_count",
            "image_file_count",
            "coco_image_count",
            "referenced_image_count",
            "annotation_count",
            "annotation_formats",
            "class_names",
            "has_bbox",
            "has_segmentation",
            "classification_only",
            "inspected_at",
        ])
        writer.writeheader()
        for summary in summaries:
            row = dict(summary)
            row["annotation_formats"] = "; ".join(summary["annotation_formats"])
            row["class_names"] = "; ".join(summary["class_names"])
            writer.writerow({key: row.get(key) for key in writer.fieldnames})

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
