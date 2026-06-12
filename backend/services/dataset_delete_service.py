from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.metadata import load_all

from .coco_service import remove_image_and_annotations_for_filename
from .image_service import curated_dir, rejected_dir, review_dir, thumbnail_dir
from .metadata_service import metadata_log_path
from .project import PROJECT_ROOT, configured_path


def _safe_filename(filename: str) -> str:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    return filename


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp_path.replace(path)


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _move_if_exists(source: Path, destination: Path) -> str | None:
    if not source.exists() or not source.is_file():
        return None
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination = destination.with_name(f"{destination.stem}_{datetime.now().strftime('%H%M%S')}{destination.suffix}")
    shutil.move(str(source), str(destination))
    return str(destination.relative_to(PROJECT_ROOT))


def _archive_metadata_records(filename: str, archive_root: Path) -> dict[str, Any]:
    log_path = Path(metadata_log_path())
    records = load_all(str(log_path))
    removed = [record for record in records if record.get("filename") == filename]
    kept = [record for record in records if record.get("filename") != filename]
    if removed:
        _write_jsonl(log_path, kept)
        _write_jsonl(archive_root / "metadata" / "download_log_records.jsonl", removed)
    return {"records_removed": len(removed), "archive": str((archive_root / "metadata" / "download_log_records.jsonl").relative_to(PROJECT_ROOT)) if removed else None}


def archive_dataset_image(filename: str, actor: str = "react_ui") -> dict[str, Any]:
    filename = _safe_filename(filename)
    timestamp = datetime.now(timezone.utc)
    archive_root = configured_path("archived_runs_dir", "data/archived_runs") / f"manual_delete_{timestamp.strftime('%Y%m%d_%H%M%S')}_{Path(filename).stem}"
    archive_root.mkdir(parents=True, exist_ok=True)

    moved_files: list[dict[str, str]] = []
    stage_dirs = {
        "review": review_dir(),
        "curated": curated_dir(),
        "rejected": rejected_dir(),
    }
    for stage, directory in stage_dirs.items():
        moved = _move_if_exists(directory / filename, archive_root / "images" / stage / filename)
        if moved:
            moved_files.append({"source_stage": stage, "archived_path": moved})

    originals_dir = configured_path("originals_dir", "data/images/originals")
    moved_original = _move_if_exists(originals_dir / filename, archive_root / "images" / "originals" / filename)
    if moved_original:
        moved_files.append({"source_stage": "originals", "archived_path": moved_original})

    thumb_root = thumbnail_dir()
    for stage in ("review", "curated", "rejected"):
        stage_thumb_dir = thumb_root / stage
        size_dirs = stage_thumb_dir.glob("*") if stage_thumb_dir.exists() else []
        for size_dir in size_dirs:
            moved_thumb = _move_if_exists(size_dir / f"{Path(filename).stem}.jpg", archive_root / "thumbnails" / stage / size_dir.name / f"{Path(filename).stem}.jpg")
            if moved_thumb:
                moved_files.append({"source_stage": f"thumbnail:{stage}:{size_dir.name}", "archived_path": moved_thumb})

    coco_result = remove_image_and_annotations_for_filename(filename)
    metadata_result = _archive_metadata_records(filename, archive_root)

    deletion_record = {
        "filename": filename,
        "actor": actor,
        "timestamp": timestamp.isoformat(),
        "archive_root": str(archive_root.relative_to(PROJECT_ROOT)),
        "moved_files": moved_files,
        "coco": {
            "images_removed": coco_result.get("images_removed", 0),
            "annotations_removed": coco_result.get("annotations_removed", 0),
            "backup_path": coco_result.get("backup_path"),
        },
        "metadata": metadata_result,
    }
    _append_jsonl(configured_path("deleted_image_log", "data/metadata/deleted_image_log.jsonl"), deletion_record)

    if not moved_files and coco_result.get("images_removed", 0) == 0 and metadata_result.get("records_removed", 0) == 0:
        raise FileNotFoundError(filename)

    return {"ok": True, **deletion_record}
