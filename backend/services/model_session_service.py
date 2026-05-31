from __future__ import annotations

import json
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Any

from src.sam_assist import get_sam2_venv_python

from .project import PROJECT_ROOT, load_settings


class JsonLineWorker:
    def __init__(self, command: list[str], cwd: Path):
        self.command = command
        self.cwd = cwd
        self.process: subprocess.Popen[str] | None = None
        self.lock = threading.Lock()

    def start(self) -> dict[str, Any]:
        if self.process and self.process.poll() is None:
            return {"ok": True, "already_running": True}
        self.process = subprocess.Popen(
            self.command,
            cwd=self.cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        ready = self.process.stdout.readline() if self.process.stdout else ""
        try:
            payload = json.loads(ready)
        except json.JSONDecodeError:
            payload = {"ok": False, "error": f"Worker did not send ready JSON: {ready[:300]}"}
        return payload

    def request(self, payload: dict[str, Any], timeout: float = 180.0) -> dict[str, Any]:
        if not self.process or self.process.poll() is not None:
            return {"ok": False, "error": "Worker is not running."}
        request_id = payload.get("request_id") or str(uuid.uuid4())
        payload = {**payload, "request_id": request_id}
        with self.lock:
            assert self.process.stdin is not None
            assert self.process.stdout is not None
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
            line = self.process.stdout.readline()
        try:
            response = json.loads(line)
        except json.JSONDecodeError:
            return {"ok": False, "error": f"Worker returned invalid JSON: {line[:500]}"}
        return response

    def stop(self) -> None:
        if not self.process:
            return
        if self.process.poll() is None:
            try:
                self.request({"cmd": "shutdown"}, timeout=5)
                self.process.wait(timeout=5)
            except Exception:
                self.process.terminate()
                try:
                    self.process.wait(timeout=3)
                except Exception:
                    self.process.kill()
        self.process = None

    def running(self) -> bool:
        return bool(self.process and self.process.poll() is None)


_sam_worker: JsonLineWorker | None = None
_dino_worker: JsonLineWorker | None = None
_active_mode = "off"


def _sam_command() -> list[str]:
    python = get_sam2_venv_python()
    if not python:
        raise FileNotFoundError("SAM2 venv Python not found.")
    return [python, str(PROJECT_ROOT / "scripts" / "_sam2_session_worker.py")]


def _dino_command() -> list[str]:
    config = load_settings().get("ai_proposals", {})
    python = config.get("dino_python")
    if not python:
        raise FileNotFoundError("GroundingDINO Python is not configured.")
    return [str(python), str(PROJECT_ROOT / "scripts" / "_groundingdino_session_worker.py")]


def session_status() -> dict[str, Any]:
    return {
        "ok": True,
        "active_mode": _active_mode,
        "sam2": {"running": bool(_sam_worker and _sam_worker.running())},
        "groundingdino": {"running": bool(_dino_worker and _dino_worker.running())},
    }


def start_session(mode: str) -> dict[str, Any]:
    global _sam_worker, _dino_worker, _active_mode
    if mode not in {"sam2", "grounded_sam2"}:
        raise ValueError("mode must be sam2 or grounded_sam2")

    if _sam_worker is None or not _sam_worker.running():
        _sam_worker = JsonLineWorker(_sam_command(), PROJECT_ROOT)
        sam_started = _sam_worker.start()
    else:
        sam_started = {"ok": True, "already_running": True}
    sam_preload = _sam_worker.request({"cmd": "preload"}, timeout=180)

    dino_started: dict[str, Any] | None = None
    dino_preload: dict[str, Any] | None = None
    if mode == "grounded_sam2":
        if _dino_worker is None or not _dino_worker.running():
            _dino_worker = JsonLineWorker(_dino_command(), PROJECT_ROOT)
            dino_started = _dino_worker.start()
        else:
            dino_started = {"ok": True, "already_running": True}
        config = load_settings().get("ai_proposals", {})
        dino_preload = _dino_worker.request({
            "cmd": "preload",
            "model": config.get("model", "IDEA-Research/grounding-dino-tiny"),
            "device": config.get("device", "cpu"),
        }, timeout=180)

    _active_mode = mode
    return {
        "ok": True,
        "active_mode": _active_mode,
        "sam2": {"start": sam_started, "preload": sam_preload},
        "groundingdino": {"start": dino_started, "preload": dino_preload},
    }


def end_session() -> dict[str, Any]:
    global _sam_worker, _dino_worker, _active_mode
    if _sam_worker:
        _sam_worker.stop()
    if _dino_worker:
        _dino_worker.stop()
    _sam_worker = None
    _dino_worker = None
    _active_mode = "off"
    return session_status()


def run_sam2_warm(payload: dict[str, Any]) -> dict[str, Any] | None:
    if not _sam_worker or not _sam_worker.running():
        return None
    return _sam_worker.request({"cmd": "propose", **payload}, timeout=180)


def run_dino_warm(payload: dict[str, Any]) -> dict[str, Any] | None:
    if not _dino_worker or not _dino_worker.running():
        return None
    return _dino_worker.request({"cmd": "boxes", **payload}, timeout=180)
