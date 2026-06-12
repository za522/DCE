#!/usr/bin/env python3
"""Import a folder of real images directly into the annotation pool.

This is for V4 field-capture batches that should skip the Review tab and appear
as curated/needs-label images in Annotate -> Unannotated.
"""

from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

PROJECT_ROOT_PATH = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_PATH))

from backend.services.image_service import curated_dir, originals_dir
from backend.services.metadata_service import metadata_log_path
from backend.services.project import PROJECT_ROOT, load_settings
from src.cleaner import resize_image, validate_image
from src.deduplicator import compute_md5, compute_phash
from src.metadata import append_record, create_record, load_all


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}
HEIC_EXTENSIONS = {".heic", ".heif"}


def safe_stem(filename: str) -> str:
    stem = Path(filename).stem.lower()
    safe = "".join(ch if ch.isalnum() else "_" for ch in stem).strip("_")
    return safe[:70] or "image"


def unique_target_name(directory: Path, batch_id: str, index: int, source_name: str) -> str:
    stem = f"{safe_stem(batch_id)}_{index:04d}_{safe_stem(source_name)}"
    candidate = f"{stem}.jpg"
    counter = 1
    while (directory / candidate).exists() or (originals_dir() / candidate).exists():
        candidate = f"{stem}_{counter:02d}.jpg"
        counter += 1
    return candidate


def image_dimensions(path: Path) -> tuple[int | None, int | None]:
    try:
        with Image.open(path) as img:
            return img.size
    except Exception:
        return None, None


def convert_heic_with_sips(source: Path, target: Path) -> str:
    if not Path("/usr/bin/sips").exists():
        raise RuntimeError("HEIC input requires /usr/bin/sips or pillow-heif.")
    with tempfile.TemporaryDirectory(prefix="uavape_import_heic_") as tmpdir:
        converted = Path(tmpdir) / "converted.jpg"
        result = subprocess.run(
            ["/usr/bin/sips", "-s", "format", "jpeg", str(source), "--out", str(converted)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode != 0 or not converted.exists():
            detail = (result.stderr or result.stdout or "sips did not produce a JPEG").strip()
            raise RuntimeError(detail)
        normalize_to_jpeg(converted, target)
    return "sips"


def normalize_to_jpeg(source: Path, target: Path) -> None:
    with Image.open(source) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in {"RGB", "L"}:
            img = img.convert("RGB")
        img.save(target, format="JPEG", quality=95, subsampling=0, optimize=True)


def existing_md5s() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for record in load_all(metadata_log_path()):
        md5_hash = record.get("md5_hash")
        if md5_hash:
            out[md5_hash] = record
    return out


def collect_images(source_dir: Path) -> list[Path]:
    return sorted(
        p for p in source_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )


def import_folder(source_dir: Path, batch_id: str, expected_count: int | None, apply: bool) -> dict[str, Any]:
    source_dir = source_dir.expanduser().resolve()
    if not source_dir.exists() or not source_dir.is_dir():
        raise FileNotFoundError(source_dir)

    files = collect_images(source_dir)
    if expected_count is not None and len(files) != expected_count:
        raise RuntimeError(f"Expected {expected_count} image(s), found {len(files)} in {source_dir}")

    if not apply:
        return {
            "mode": "dry-run",
            "source_dir": str(source_dir),
            "batch_id": batch_id,
            "found": len(files),
            "first": [p.name for p in files[:5]],
            "last": [p.name for p in files[-5:]],
        }

    settings = load_settings()
    target_size = int(settings.get("target_size", 640))
    curated_dir().mkdir(parents=True, exist_ok=True)
    originals_dir().mkdir(parents=True, exist_ok=True)
    manifest_path = PROJECT_ROOT / "data" / "metadata" / f"{safe_stem(batch_id)}_import_manifest.csv"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    known_md5 = existing_md5s()
    imported: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for index, source in enumerate(files, start=1):
        target_name = unique_target_name(curated_dir(), batch_id, index, source.name)
        original_target = originals_dir() / target_name
        curated_target = curated_dir() / target_name
        heic_converter = None
        try:
            if source.suffix.lower() in HEIC_EXTENSIONS:
                heic_converter = convert_heic_with_sips(source, original_target)
            else:
                normalize_to_jpeg(source, original_target)

            if not validate_image(str(original_target)):
                original_target.unlink(missing_ok=True)
                skipped.append({"source": str(source), "reason": "corrupt_or_unreadable"})
                continue

            original_width, original_height = image_dimensions(original_target)
            shutil.copy2(original_target, curated_target)
            resize_image(str(curated_target), target_size)
            width, height = image_dimensions(curated_target)
            md5_hash = compute_md5(str(curated_target))
            phash = compute_phash(str(curated_target))

            duplicate = known_md5.get(md5_hash or "")
            if duplicate:
                curated_target.unlink(missing_ok=True)
                original_target.unlink(missing_ok=True)
                skipped.append({
                    "source": str(source),
                    "reason": "duplicate_md5",
                    "matched_filename": duplicate.get("filename"),
                })
                continue

            record = create_record(
                filename=target_name,
                query=batch_id,
                source_url=f"file://{source}",
                local_path=os.path.relpath(curated_target, PROJECT_ROOT),
                category="positive",
                image_category="positive",
                object_class="vape",
                source_type="ground_capture",
                capture_type="ground_context",
                curation_stage="curated",
                label_status="needs_label",
                annotation_type="none",
                has_vape=True,
                num_vapes=0,
                width=width,
                height=height,
                file_size_bytes=curated_target.stat().st_size,
                md5_hash=md5_hash,
                phash=phash,
                notes="V4 real daylight expansion imported directly to Annotation; final label/reject/class decisions are made during annotation audit.",
            )
            record.update({
                "batch_id": batch_id,
                "upload_batch_id": batch_id,
                "source_pool": "v4_real_daylight_expansion",
                "direct_to_annotation": True,
                "original_filename": source.name,
                "original_width": original_width,
                "original_height": original_height,
                "original_path": os.path.relpath(original_target, PROJECT_ROOT),
                "resized_longest_edge": target_size,
                "heic_converter": heic_converter,
                "imported_at": datetime.now(timezone.utc).isoformat(),
            })
            append_record(metadata_log_path(), record)
            if md5_hash:
                known_md5[md5_hash] = record
            imported.append({
                "source": str(source),
                "filename": target_name,
                "original_width": original_width,
                "original_height": original_height,
                "width": width,
                "height": height,
            })
        except Exception as exc:
            curated_target.unlink(missing_ok=True)
            original_target.unlink(missing_ok=True)
            skipped.append({"source": str(source), "reason": "import_failed", "detail": str(exc)})

    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["source", "filename", "original_width", "original_height", "width", "height"],
        )
        writer.writeheader()
        writer.writerows(imported)

    return {
        "mode": "apply",
        "source_dir": str(source_dir),
        "batch_id": batch_id,
        "found": len(files),
        "imported": len(imported),
        "skipped": skipped,
        "manifest": str(manifest_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("--batch-id", default="v4_real_daylight_expansion_20260610")
    parser.add_argument("--expected-count", type=int, default=None)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    result = import_folder(args.source_dir, args.batch_id, args.expected_count, args.apply)
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
