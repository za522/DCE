from __future__ import annotations

import os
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
        "label": "COCO to YOLO export",
        "script": "convert_coco_to_yolo.py",
        "command": lambda: [*_project_python_command(), "scripts/convert_coco_to_yolo.py"],
        "timeout": 180,
        "warning": "YOLO export currently may produce 0 labels / 0 boxes until the split/export workflow is finalised.",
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
    return {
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
