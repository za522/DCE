#!/usr/bin/env python3
"""CLI: Split images into train/val/test sets."""

import argparse
import logging
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.splitter import split_dataset


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Split dataset into train/val/test")
    parser.add_argument(
        "--source",
        choices=["curated", "review", "raw"],
        default=None,
        help="Source directory to split from (default: curated)",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    split_ratios = settings.get("split_ratios", [0.70, 0.15, 0.15])
    random_seed = args.seed or settings.get("random_seed", 42)

    # Determine source directory
    curation = settings.get("curation_workflow", {})
    default_source = curation.get("default_source_for_split", "curated")
    source = args.source or default_source

    source_dir_map = {
        "curated": paths.get("curated_dir", "data/images/curated"),
        "review": paths.get("review_dir", "data/images/review"),
        "raw": paths.get("raw_dir", "data/images/raw"),
    }
    source_dir = source_dir_map[source]

    print(f"Splitting from: {source_dir}")

    stats = split_dataset(
        source_dir=source_dir,
        train_dir=paths.get("train_dir", "data/images/train"),
        val_dir=paths.get("val_dir", "data/images/val"),
        test_dir=paths.get("test_dir", "data/images/test"),
        log_path=paths.get("download_log", "data/metadata/download_log.jsonl"),
        split_ratios=tuple(split_ratios),
        random_seed=random_seed,
    )

    print(f"\nSplit complete: {stats}")


if __name__ == "__main__":
    main()
