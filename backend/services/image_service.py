from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image

from .metadata_service import records_by_filename
from .project import configured_path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def curated_dir() -> Path:
    return configured_path("curated_dir", "data/images/curated")


def review_dir() -> Path:
    return configured_path("review_dir", "data/images/review")


def rejected_dir() -> Path:
    return configured_path("rejected_dir", "data/images/rejected")


def stage_dir(stage: str) -> Path:
    if stage == "review":
        return review_dir()
    if stage == "curated":
        return curated_dir()
    if stage == "rejected":
        return rejected_dir()
    raise FileNotFoundError(stage)


def thumbnail_dir() -> Path:
    return configured_path("thumbnail_dir", "data/images/thumbnails")


def list_image_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)


def get_curated_positive_images() -> list[dict[str, Any]]:
    records = records_by_filename()
    items: list[dict[str, Any]] = []
    for path in list_image_files(curated_dir()):
        record = records.get(path.name, {})
        category = record.get("image_category", record.get("category"))
        if category != "positive":
            continue
        width = record.get("width")
        height = record.get("height")
        if not width or not height:
            try:
                with Image.open(path) as img:
                    width, height = img.size
            except Exception:
                width, height = None, None
        items.append({
            "id": path.name,
            "filename": path.name,
            "path": str(path),
            "category": category,
            "label_status": record.get("label_status"),
            "num_vapes": record.get("num_vapes", 0),
            "width": width,
            "height": height,
            "metadata": record,
        })
    return items


def get_stage_images(stage: str) -> list[dict[str, Any]]:
    directory = stage_dir(stage)
    records = records_by_filename()
    items: list[dict[str, Any]] = []
    for path in list_image_files(directory):
        record = records.get(path.name, {})
        width = record.get("width")
        height = record.get("height")
        if not width or not height:
            try:
                with Image.open(path) as img:
                    width, height = img.size
            except Exception:
                width, height = None, None
        items.append({
            "id": path.name,
            "filename": path.name,
            "path": str(path),
            "stage": stage,
            "category": record.get("image_category", record.get("category")),
            "image_category": record.get("image_category", record.get("category")),
            "label_status": record.get("label_status"),
            "width": width,
            "height": height,
            "metadata": record,
        })
    return items


def resolve_image(filename: str, stage: str = "curated") -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    path = stage_dir(stage) / filename
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def resolve_curated_image(filename: str) -> Path:
    return resolve_image(filename, "curated")


def resolve_thumbnail(filename: str, size: int = 160, stage: str = "curated") -> Path:
    source = resolve_image(filename, stage)
    thumbs = thumbnail_dir() / stage / f"{size}"
    thumbs.mkdir(parents=True, exist_ok=True)
    thumb_path = thumbs / f"{source.stem}.jpg"
    if thumb_path.exists() and thumb_path.stat().st_mtime >= source.stat().st_mtime:
        return thumb_path
    with Image.open(source) as img:
        img = img.convert("RGB")
        img.thumbnail((size, size))
        img.save(thumb_path, "JPEG", quality=82, optimize=True)
    return thumb_path
