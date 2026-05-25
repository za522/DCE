from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def load_settings() -> dict[str, Any]:
    with open(PROJECT_ROOT / "config" / "settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def project_path(relative_path: str | os.PathLike[str]) -> Path:
    path = Path(relative_path)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def configured_path(name: str, default: str) -> Path:
    settings = load_settings()
    return project_path(settings.get("paths", {}).get(name, default))
