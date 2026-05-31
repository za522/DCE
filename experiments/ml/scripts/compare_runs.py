#!/usr/bin/env python3
"""Compare YOLO experiment result summaries.

Accepts JSON files with metric keys such as mAP50, mAP50_95, precision, recall,
and optional failure-mode breakdowns.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", nargs="+", help="Result summary JSON files.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = []
    for summary in args.summaries:
        path = Path(summary)
        data = json.loads(path.read_text(encoding="utf-8"))
        rows.append(
            {
                "run": data.get("run_name", path.stem),
                "mAP50": data.get("mAP50"),
                "mAP50_95": data.get("mAP50_95"),
                "precision": data.get("precision"),
                "recall": data.get("recall"),
            }
        )
    for row in rows:
        print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
