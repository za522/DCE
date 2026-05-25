#!/usr/bin/env python3
"""
CLI: Image curation workflow — review and approve/reject images.

Supports two modes:
  1. Terminal mode (default): y/n/s interactive review
  2. Web UI mode (--web): launches a Streamlit app for visual review

Usage:
  python scripts/curate_images.py              # Interactive terminal review
  python scripts/curate_images.py --approve-all # Bulk approve all review/ → curated/
  python scripts/curate_images.py --stats       # Print curation stage counts
  python scripts/curate_images.py --web         # Launch Streamlit web UI
"""

import argparse
import json
import logging
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.metadata import load_all, update_record, find_record, append_record

logger = logging.getLogger(__name__)


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def log_curation_action(
    curation_log_path: str,
    filename: str,
    action: str,
    reviewer: str,
) -> None:
    """Append a curation action to the curation log."""
    record = {
        "filename": filename,
        "action": action,
        "reviewer": reviewer,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    os.makedirs(os.path.dirname(curation_log_path), exist_ok=True)
    with open(curation_log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def get_curation_stats(review_dir: str, curated_dir: str, rejected_dir: str, raw_dir: str) -> dict:
    """Count images in each curation stage."""
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

    def count_images(d: str) -> int:
        if not os.path.exists(d):
            return 0
        return sum(1 for f in Path(d).iterdir() if f.is_file() and f.suffix.lower() in image_extensions)

    return {
        "raw": count_images(raw_dir),
        "review": count_images(review_dir),
        "curated": count_images(curated_dir),
        "rejected": count_images(rejected_dir),
    }


def print_stats(stats: dict) -> None:
    """Print curation statistics."""
    total = sum(stats.values())
    print(f"\n{'='*40}")
    print(f"  Curation Status ({total} total images)")
    print(f"{'='*40}")
    for stage, count in stats.items():
        pct = (count / total * 100) if total > 0 else 0
        bar = "█" * int(pct / 2)
        print(f"  {stage:<12s} {count:>5d}  ({pct:5.1f}%)  {bar}")
    print(f"{'='*40}\n")


def terminal_review(
    review_dir: str,
    curated_dir: str,
    rejected_dir: str,
    download_log: str,
    curation_log: str,
    reviewer: str,
) -> dict:
    """Interactive terminal review: display images one-by-one with y/n/s."""
    os.makedirs(curated_dir, exist_ok=True)
    os.makedirs(rejected_dir, exist_ok=True)

    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    files = sorted([
        f for f in Path(review_dir).iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ])

    if not files:
        print("No images in review/ to curate.")
        return {"approved": 0, "rejected": 0, "skipped": 0}

    stats = {"approved": 0, "rejected": 0, "skipped": 0}

    print(f"\nStarting curation review ({len(files)} images)")
    print("  [y] approve  [n] reject  [s] skip  [q] quit\n")

    # Try to use matplotlib for display, fall back to just filenames
    try:
        import matplotlib.pyplot as plt
        from PIL import Image
        has_display = True
    except ImportError:
        has_display = False
        print("(matplotlib not available — showing filenames only)\n")

    for i, filepath in enumerate(files):
        filename = filepath.name

        # Show image info
        record = find_record(download_log, filename)
        category = record.get("category", "unknown") if record else "unknown"
        query = record.get("query", "unknown") if record else "unknown"

        print(f"[{i+1}/{len(files)}] {filename}")
        print(f"  Category: {category} | Query: \"{query}\"")

        if has_display:
            try:
                img = Image.open(filepath)
                plt.figure(figsize=(6, 6))
                plt.imshow(img)
                plt.title(f"{filename}\n{category} — \"{query}\"", fontsize=10)
                plt.axis("off")
                plt.show(block=False)
                plt.pause(0.1)
            except Exception:
                pass

        # Get user input
        while True:
            choice = input("  Decision [y/n/s/q]: ").strip().lower()
            if choice in ("y", "n", "s", "q"):
                break
            print("  Invalid input. Use y, n, s, or q.")

        if has_display:
            plt.close("all")

        if choice == "q":
            print("\nCuration stopped by user.")
            break
        elif choice == "y":
            dest = os.path.join(curated_dir, filename)
            shutil.move(str(filepath), dest)
            stats["approved"] += 1
            log_curation_action(curation_log, filename, "approved", reviewer)
            if record:
                update_record(download_log, record["image_id"], {
                    "curation_stage": "curated",
                    "local_path": os.path.relpath(dest),
                })
            print(f"  → curated/ ✓")
        elif choice == "n":
            dest = os.path.join(rejected_dir, filename)
            shutil.move(str(filepath), dest)
            stats["rejected"] += 1
            log_curation_action(curation_log, filename, "rejected", reviewer)
            if record:
                update_record(download_log, record["image_id"], {
                    "curation_stage": "rejected",
                    "local_path": os.path.relpath(dest),
                })
            print(f"  → rejected/ ✗")
        elif choice == "s":
            stats["skipped"] += 1
            log_curation_action(curation_log, filename, "skipped", reviewer)
            print(f"  → skipped")

    return stats


def bulk_approve(
    review_dir: str,
    curated_dir: str,
    download_log: str,
    curation_log: str,
    reviewer: str,
) -> int:
    """Move all images from review/ to curated/."""
    os.makedirs(curated_dir, exist_ok=True)

    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    files = [
        f for f in Path(review_dir).iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ]

    count = 0
    for filepath in files:
        filename = filepath.name
        dest = os.path.join(curated_dir, filename)
        shutil.move(str(filepath), dest)
        count += 1

        log_curation_action(curation_log, filename, "approved", reviewer)

        record = find_record(download_log, filename)
        if record:
            update_record(download_log, record["image_id"], {
                "curation_stage": "curated",
                "local_path": os.path.relpath(dest),
            })

    return count


def launch_web_ui(settings: dict) -> None:
    """Launch the Streamlit curation web UI."""
    streamlit_app = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "_curate_web_ui.py",
    )

    if not os.path.exists(streamlit_app):
        print(f"Error: Streamlit app not found at {streamlit_app}")
        print("Make sure _curate_web_ui.py exists in the scripts/ directory.")
        sys.exit(1)

    try:
        import streamlit
    except ImportError:
        print("Error: streamlit is required for web UI mode.")
        print("  pip install streamlit")
        sys.exit(1)

    os.system(f"streamlit run {streamlit_app}")


def main():
    parser = argparse.ArgumentParser(description="Curate images: review and approve/reject")
    parser.add_argument("--approve-all", action="store_true", help="Bulk approve all review/ → curated/")
    parser.add_argument("--stats", action="store_true", help="Print curation statistics only")
    parser.add_argument("--web", action="store_true", help="Launch Streamlit web UI")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})

    review_dir = paths.get("review_dir", "data/images/review")
    curated_dir = paths.get("curated_dir", "data/images/curated")
    rejected_dir = paths.get("rejected_dir", "data/images/rejected")
    raw_dir = paths.get("raw_dir", "data/images/raw")
    download_log = paths.get("download_log", "data/metadata/download_log.jsonl")
    curation_log = paths.get("curation_log", "data/metadata/curation_log.jsonl")

    reviewer = os.environ.get("USER", "unknown")

    if args.stats:
        stats = get_curation_stats(review_dir, curated_dir, rejected_dir, raw_dir)
        print_stats(stats)
        return

    if args.web:
        launch_web_ui(settings)
        return

    if args.approve_all:
        count = bulk_approve(review_dir, curated_dir, download_log, curation_log, reviewer)
        print(f"\nBulk approved {count} images → curated/")
    else:
        stats = terminal_review(
            review_dir, curated_dir, rejected_dir,
            download_log, curation_log, reviewer,
        )
        print(f"\nCuration complete: {stats}")

    # Print final stats
    final = get_curation_stats(review_dir, curated_dir, rejected_dir, raw_dir)
    print_stats(final)


if __name__ == "__main__":
    main()
