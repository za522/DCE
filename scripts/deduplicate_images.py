#!/usr/bin/env python3
"""CLI: Remove near-duplicate images from review/ using perceptual hashing."""

import argparse
import logging
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.deduplicator import deduplicate_images


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Deduplicate images using perceptual hashing")
    parser.add_argument("--threshold", type=int, default=None, help="Hamming distance threshold")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
    )

    logger.warning("=" * 60)
    logger.warning("DEPRECATION WARNING: deduplicate_images.py is deprecated.")
    logger.warning("Deduplication is now performed automatically during ingestion")
    logger.warning("by scripts/ingest_images.py and scripts/scraper.py.")
    logger.warning("This script remains for backward compatibility only.")
    logger.warning("=" * 60)

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    threshold = args.threshold or settings.get("hash_threshold", 8)

    stats = deduplicate_images(
        source_dir=paths.get("review_dir", "data/images/review"),
        log_path=paths.get("download_log", "data/metadata/download_log.jsonl"),
        hash_threshold=threshold,
    )

    print(f"\nDeduplication complete: {stats}")


if __name__ == "__main__":
    main()
