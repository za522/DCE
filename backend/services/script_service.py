from __future__ import annotations

import os
import csv
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project import PROJECT_ROOT


def _python3_command() -> list[str]:
    return ["python3"]


def _project_python_command() -> list[str]:
    venv_python = PROJECT_ROOT / ".venv" / "bin" / "python"
    if venv_python.exists():
        return [str(venv_python)]
    return [sys.executable]


SCRIPT_COMMANDS: dict[str, dict[str, Any]] = {
    "annotation_audit": {
        "label": "Annotation audit",
        "script": "audit_annotations.py",
        "command": lambda: [*_python3_command(), "scripts/audit_annotations.py"],
        "timeout": 180,
    },
    "yolo_export": {
        "label": "COCO to YOLO annotation pool export",
        "script": "export_coco_to_yolo_pool.py",
        "command": lambda: [*_python3_command(), "scripts/export_coco_to_yolo_pool.py"],
        "timeout": 180,
        "warning": "Split-based YOLO export is deferred. This creates an unsplit YOLO-ready annotation pool.",
    },
    "mixed_yolo_export": {
        "label": "Real + synthetic YOLO pool export",
        "script": "export_mixed_yolo_pool.py",
        "command": lambda: [*_python3_command(), "scripts/export_mixed_yolo_pool.py"],
        "timeout": 180,
        "warning": "Builds a separate mixed YOLO pool from the real export and promoted synthetic images. COCO is not modified.",
    },
    "duplicate_audit": {
        "label": "Duplicate image audit",
        "script": "check_duplicates.py",
        "command": lambda: [*_project_python_command(), "scripts/check_duplicates.py"],
        "timeout": 240,
        "warning": "Duplicate audit is report-only. It does not delete or merge images.",
    },
    "manifest": {
        "label": "Manifest generation",
        "script": "generate_manifest.py",
        "command": lambda: [*_project_python_command(), "scripts/generate_manifest.py"],
        "timeout": 180,
    },
    "dataset_report": {
        "label": "Dataset report generation",
        "script": "generate_dataset_report.py",
        "command": lambda: [*_project_python_command(), "scripts/generate_dataset_report.py"],
        "timeout": 180,
    },
}


def _duplicate_audit_summary() -> dict[str, Any]:
    report_path = PROJECT_ROOT / "data" / "metadata" / "duplicate_report.csv"
    summary = {
        "report_path": str(report_path.relative_to(PROJECT_ROOT)),
        "total_pairs": 0,
        "source_url_duplicates": 0,
        "md5_duplicates": 0,
        "phash_near_duplicates": 0,
        "filename_collisions": 0,
        "weak_signal_warnings": 0,
        "automatic_skip_matches": 0,
        "warning_only_matches": 0,
    }
    if not report_path.exists():
        return summary

    with report_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            reasons = set((row.get("duplicate_reasons") or "").split(","))
            summary["total_pairs"] += 1
            if "source_url" in reasons:
                summary["source_url_duplicates"] += 1
            if "md5" in reasons:
                summary["md5_duplicates"] += 1
            if "phash" in reasons:
                summary["phash_near_duplicates"] += 1
            if "filename_collision" in reasons:
                summary["filename_collisions"] += 1
            if "weak_signal" in reasons:
                summary["weak_signal_warnings"] += 1
            if row.get("is_automatic_skip") == "TRUE":
                summary["automatic_skip_matches"] += 1
            else:
                summary["warning_only_matches"] += 1
    return summary


def script_availability() -> dict[str, Any]:
    scripts: dict[str, Any] = {}
    for key, config in SCRIPT_COMMANDS.items():
        script_path = PROJECT_ROOT / "scripts" / config["script"]
        scripts[key] = {
            "label": config["label"],
            "script": str(script_path.relative_to(PROJECT_ROOT)),
            "available": script_path.exists(),
            "warning": config.get("warning"),
        }
    return {"scripts": scripts}


def run_script(key: str) -> dict[str, Any]:
    if key not in SCRIPT_COMMANDS:
        raise KeyError(key)
    config = SCRIPT_COMMANDS[key]
    script_path = PROJECT_ROOT / "scripts" / config["script"]
    started_at = datetime.now(timezone.utc).isoformat()
    if not script_path.exists():
        return {
            "ok": False,
            "available": False,
            "key": key,
            "label": config["label"],
            "script": str(script_path.relative_to(PROJECT_ROOT)),
            "command": "",
            "returncode": None,
            "stdout": "",
            "stderr": f"Script not found: {script_path.relative_to(PROJECT_ROOT)}",
            "started_at": started_at,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": 0.0,
            "warning": config.get("warning"),
        }

    command = config["command"]()
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    start = time.perf_counter()
    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=config.get("timeout", 180),
        env=env,
    )
    duration = time.perf_counter() - start
    finished_at = datetime.now(timezone.utc).isoformat()
    response = {
        "ok": result.returncode == 0,
        "available": True,
        "key": key,
        "label": config["label"],
        "script": str(script_path.relative_to(PROJECT_ROOT)),
        "command": " ".join(command),
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration,
        "warning": config.get("warning"),
    }
    if key == "duplicate_audit":
        response["summary"] = _duplicate_audit_summary()
        response["artifacts"] = [_duplicate_audit_summary()["report_path"]]
    return response
