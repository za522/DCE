#!/usr/bin/env python3
"""Write a compact Markdown and JSON summary for a YOLO run directory."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ARTIFACTS = [
    "results.png",
    "confusion_matrix.png",
    "confusion_matrix_normalized.png",
    "BoxPR_curve.png",
    "BoxP_curve.png",
    "BoxR_curve.png",
    "BoxF1_curve.png",
    "labels.jpg",
    "val_batch0_labels.jpg",
    "val_batch0_pred.jpg",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, help="YOLO run directory containing results.csv.")
    parser.add_argument("--out-dir", default=None, help="Directory to write the summary files.")
    parser.add_argument("--run-label", default=None, help="Human-readable run label.")
    parser.add_argument("--note", default="", help="Short interpretation note to include in the Markdown.")
    return parser.parse_args()


def read_last_results(results_csv: Path) -> dict[str, str]:
    with results_csv.open("r", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit(f"No rows found in {results_csv}")
    return {key.strip(): value.strip() for key, value in rows[-1].items()}


def as_float(row: dict[str, str], key: str) -> float | None:
    value = row.get(key)
    if value in (None, ""):
        return None
    return round(float(value), 4)


def write_markdown(summary: dict[str, object], out_path: Path) -> None:
    artifact_lines = []
    for artifact in summary["artifacts"]:
        artifact_lines.append(f"- `{artifact}`")

    lines = [
        "# YOLO Run Summary",
        "",
        f"- Run: `{summary['run_label']}`",
        f"- Run directory: `{summary['run_dir']}`",
        f"- Epochs completed: {summary['epoch']}",
        "",
        "## Final Validation Metrics",
        "",
        f"- Precision: {summary['precision']}",
        f"- Recall: {summary['recall']}",
        f"- mAP@50: {summary['mAP50']}",
        f"- mAP@50:95: {summary['mAP50_95']}",
        "",
        "## Interpretation",
        "",
        str(summary["note"] or "This summary records the final row of Ultralytics `results.csv`."),
        "",
        "## Key Artifacts",
        "",
        *artifact_lines,
        "",
        "## Methodology Use",
        "",
        "- Use this as evidence that the pipeline can inspect, convert, split, train, and evaluate a COCO-format dataset.",
        "- Treat very short smoke runs as pipeline validation only, not final performance evidence.",
        "- Use longer runs and held-out test evaluation for dissertation results.",
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    run_dir = Path(args.run_dir).expanduser().resolve()
    results_csv = run_dir / "results.csv"
    if not results_csv.exists():
        raise SystemExit(f"results.csv not found: {results_csv}")

    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else run_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    final = read_last_results(results_csv)
    existing_artifacts = [name for name in ARTIFACTS if (run_dir / name).exists()]
    summary = {
        "run_label": args.run_label or run_dir.name,
        "run_dir": str(run_dir),
        "epoch": final.get("epoch"),
        "precision": as_float(final, "metrics/precision(B)"),
        "recall": as_float(final, "metrics/recall(B)"),
        "mAP50": as_float(final, "metrics/mAP50(B)"),
        "mAP50_95": as_float(final, "metrics/mAP50-95(B)"),
        "final_results_row": final,
        "artifacts": existing_artifacts,
        "note": args.note,
    }
    (out_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_markdown(summary, out_dir / "run_summary.md")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
