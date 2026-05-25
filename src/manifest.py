"""
manifest.py — CSV manifest export for annotation tracking.

Generates a manifest CSV summarising the entire dataset: filename, category,
source_type, split, curation_stage, and label_status. Also provides a
summary table for quick dataset health checks.
"""

import csv
import os
from collections import Counter
from typing import Optional

from src.metadata import load_all


def generate_manifest(
    metadata_path: str,
    output_path: str,
    columns: Optional[list[str]] = None,
) -> int:
    """
    Read all JSONL metadata records and export a CSV manifest.

    Default columns: filename, category, source_type, split, curation_stage, label_status.
    Sorted by category, then filename.

    Returns the number of records written.
    """
    if columns is None:
        columns = [
            "filename",
            "category",
            "source_type",
            "split",
            "curation_stage",
            "label_status",
        ]

    records = load_all(metadata_path)
    if not records:
        print("  No metadata records found.")
        return 0

    # Sort by category, then filename
    records.sort(key=lambda r: (r.get("category", ""), r.get("filename", "")))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            # Fill missing fields with "unassigned"
            row = {col: record.get(col, "unassigned") or "unassigned" for col in columns}
            writer.writerow(row)

    return len(records)


def print_summary(metadata_path: str) -> None:
    """
    Print a summary table of dataset composition to stdout.
    """
    records = load_all(metadata_path)
    if not records:
        print("  No metadata records found.")
        return

    total = len(records)

    cat_counts = Counter(r.get("category", "unknown") for r in records)
    src_counts = Counter(r.get("source_type", "unknown") for r in records)
    split_counts = Counter(r.get("split", "unassigned") or "unassigned" for r in records)
    label_counts = Counter(r.get("label_status", "unknown") for r in records)
    stage_counts = Counter(r.get("curation_stage", "unknown") for r in records)

    print(f"\n{'='*50}")
    print(f"  Dataset Manifest Summary  ({total} total images)")
    print(f"{'='*50}")

    _print_section("Category", cat_counts, total)
    _print_section("Source Type", src_counts, total)
    _print_section("Split", split_counts, total)
    _print_section("Curation Stage", stage_counts, total)
    _print_section("Label Status", label_counts, total)

    print(f"{'='*50}\n")


def _print_section(title: str, counts: Counter, total: int) -> None:
    """Print a summary section."""
    print(f"\n  {title}:")
    for key, count in sorted(counts.items()):
        pct = (count / total) * 100
        bar = "█" * int(pct / 2)
        print(f"    {key:<20s} {count:>5d}  ({pct:5.1f}%)  {bar}")
