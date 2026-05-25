#!/usr/bin/env python3
"""CLI: Export CSV manifest and print dataset summary."""

import argparse
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.manifest import generate_manifest, print_summary


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Generate dataset manifest CSV")
    parser.add_argument("--summary-only", action="store_true", help="Print summary without exporting CSV")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    args = parser.parse_args()

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    manifest_cfg = settings.get("manifest", {})

    metadata_path = paths.get("download_log", "data/metadata/download_log.jsonl")
    output_path = manifest_cfg.get("output_path", "data/metadata/manifest.csv")
    columns = manifest_cfg.get("columns", None)

    if not args.summary_only:
        count = generate_manifest(metadata_path, output_path, columns)
        print(f"Manifest exported: {output_path} ({count} records)")

    print_summary(metadata_path)


if __name__ == "__main__":
    main()
