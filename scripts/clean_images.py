#!/usr/bin/env python3
"""CLI: Clean, validate, and promote images from raw/ to review/."""

import argparse
import logging
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.cleaner import clean_images


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Clean and validate downloaded images")
    parser.add_argument("--no-resize", action="store_true", help="Skip resizing")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    logger.warning("=" * 60)
    logger.warning("DEPRECATION WARNING: clean_images.py is deprecated.")
    logger.warning("Cleaning is now performed automatically during ingestion")
    logger.warning("by scripts/ingest_images.py and scripts/scraper.py.")
    logger.warning("This script remains for backward compatibility only.")
    logger.warning("=" * 60)

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    min_res = settings.get("min_resolution", [150, 150])
    target_size = settings.get("target_size", 640)

    stats = clean_images(
        raw_dir=paths.get("raw_dir", "data/images/raw"),
        review_dir=paths.get("review_dir", "data/images/review"),
        log_path=paths.get("download_log", "data/metadata/download_log.jsonl"),
        min_resolution=tuple(min_res),
        target_size=target_size,
        do_resize=not args.no_resize,
    )

    print(f"\nCleaning complete: {stats}")


if __name__ == "__main__":
    main()
