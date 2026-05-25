#!/usr/bin/env python3
"""
CLI: Download images using Bing image search.

Usage:
  python scripts/download_images.py                         # Full run
  python scripts/download_images.py --max-per-query 5       # Quick test
  python scripts/download_images.py --category positive     # Only positives
  python scripts/download_images.py --slow                  # Extra cautious pacing
"""

import argparse
import logging
import os
import sys

import yaml

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.scraper import scrape_images


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def console_progress_callback(event: dict):
    """Simple callback for terminal progress tracking."""
    # We can rely on logger messages for most things, but this is a nice hook.
    pass


def main():
    parser = argparse.ArgumentParser(
        description="Download images for vape detection dataset",
    )
    parser.add_argument(
        "--queries-file", default=None,
        help="Path to queries YAML file",
    )
    parser.add_argument(
        "--max-per-query", type=int, default=None,
        help="Max images per query (default: from settings)",
    )
    parser.add_argument(
        "--category",
        choices=["positive", "negative", "hard_negative"],
        default=None,
        help="Only scrape a specific category",
    )
    parser.add_argument(
        "--slow", action="store_true",
        help="Use extra cautious pacing (6-10s between queries)",
    )
    parser.add_argument(
        "--settings", default="config/settings.yaml",
        help="Settings YAML file",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Verbose logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})

    queries_file = args.queries_file or paths.get("queries_file", "config/queries.yaml")
    max_per_query = args.max_per_query or settings.get("max_images_per_query", 50)

    # Slow mode: double the delay
    rate_limit_delay = settings.get("rate_limit_delay", 3.0)
    if args.slow:
        rate_limit_delay = max(rate_limit_delay * 2, 6.0)
        print(f"Slow mode: using {rate_limit_delay}s base delay between queries")

    with open(queries_file, "r") as f:
        queries = yaml.safe_load(f)

    # Category filter
    if args.category:
        filtered_queries = {args.category: queries.get(args.category, [])}
        print(f"Filtering to category: {args.category}")
        queries = filtered_queries
    else:
        # Standardize categories
        queries = {cat: queries.get(cat, []) for cat in ("positive", "negative", "hard_negative")}

    stats = scrape_images(
        queries=queries,
        output_dir=paths.get("raw_dir", "data/images/raw"),
        log_path=paths.get("download_log", "data/metadata/download_log.jsonl"),
        max_per_query=max_per_query,
        rate_limit_delay=rate_limit_delay,
        download_timeout=settings.get("download_timeout", 30),
        backend="bing",
        progress_callback=console_progress_callback,
    )

    total = sum(stats.values())
    print(f"\nDownload complete: {stats}")
    print(f"Total images downloaded: {total}")

    if total == 0:
        print("\n⚠  No images were downloaded. This may mean Bing rate-limited you.")
        print("   Options:")
        print("   1. Wait a few minutes and try again with --slow")
        print("   2. Try a smaller batch: --max-per-query 3 --category positive")
        print("   3. Manually collect images and use: python scripts/ingest_images.py")


if __name__ == "__main__":
    main()
