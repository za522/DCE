#!/usr/bin/env python3
"""Print public dataset download instructions.

By default this script does not download anything. External datasets can be
large and may have license constraints. Use it as a checklist before manual
download and inspection.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = PROJECT_ROOT / "external_datasets" / "manifests" / "dataset_registry.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", help="short_name or dataset_name filter")
    parser.add_argument("--download", action="store_true", help="Reserved for future small/safe downloads; currently prints a warning only.")
    args = parser.parse_args()

    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    needle = args.dataset.lower() if args.dataset else None
    selected = [
        entry for entry in registry
        if not needle
        or needle in entry.get("short_name", "").lower()
        or needle in entry.get("dataset_name", "").lower()
    ]

    if args.download:
        print("Automatic downloads are not enabled yet. Review dataset size/license first, then download manually into external_datasets/datasets/<short_name>/.")
        print()

    for entry in selected:
        print(f"{entry['dataset_name']} ({entry['short_name']})")
        print(f"  local path: {entry['local_path']}")
        print(f"  status: {entry['download_status']}")
        print("  source URLs:")
        for url in entry.get("source_urls", []):
            print(f"    - {url}")
        print(f"  license notes: {entry.get('license_notes')}")
        print(f"  role: {entry.get('usefulness_bucket')}")
        print()


if __name__ == "__main__":
    main()

