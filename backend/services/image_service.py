from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image

from .metadata_service import records_by_filename
from .project import configured_path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def curated_dir() -> Path:
    return configured_path("curated_dir", "data/images/curated")


def originals_dir() -> Path:
    return configured_path("originals_dir", "data/images/originals")


def display_originals_dir() -> Path:
    return configured_path("display_originals_dir", "data/images/originals_display")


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
    return get_curated_images_by_category("positive")


def get_curated_images_by_category(category_filter: str) -> list[dict[str, Any]]:
    records = records_by_filename()
    items: list[dict[str, Any]] = []
    for path in list_image_files(curated_dir()):
        record = records.get(path.name, {})
        category = record.get("image_category", record.get("category"))
        if category != category_filter:
            continue
        try:
            with Image.open(resolve_curated_image(path.name)) as img:
                width, height = img.size
        except Exception:
            width = record.get("width")
            height = record.get("height")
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
        image_path = resolve_curated_image(path.name) if stage == "curated" else path
        try:
            with Image.open(image_path) as img:
                width, height = img.size
        except Exception:
            width = record.get("width")
            height = record.get("height")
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
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    original = originals_dir() / filename
    if original.exists() and original.is_file():
        return resolve_display_original(original, filename)
    return resolve_image(filename, "curated")


def resolve_display_original(original: Path, filename: str) -> Path:
    """Return a browser/SAM-safe original with EXIF orientation stripped.

    COCO coordinates are stored in the raw pixel coordinate space used by PIL and
    SAM2. Some iPhone originals carry an EXIF orientation tag that browsers apply
    visually, which rotates the displayed image away from those coordinates. The
    cached display copy preserves the raw pixels but strips EXIF metadata.
    """
    target = display_originals_dir() / filename
    if target.exists() and target.stat().st_mtime >= original.stat().st_mtime:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(original) as img:
        save_kwargs: dict[str, Any] = {}
        suffix = target.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            save_kwargs.update({"quality": 95, "subsampling": 0, "optimize": True})
            if img.mode not in {"RGB", "L"}:
                img = img.convert("RGB")
        img.save(target, **save_kwargs)
    return target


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
