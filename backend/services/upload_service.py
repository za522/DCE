from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import uuid
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from src.cleaner import resize_image, validate_image
from src.deduplicator import compute_md5, compute_phash
from src.metadata import append_record, create_record, load_all

from .image_service import review_dir
from .metadata_service import metadata_log_path
from .project import PROJECT_ROOT, configured_path, load_settings


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}
HEIC_EXTENSIONS = {".heic", ".heif"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


def _register_heif_opener() -> bool:
    try:
        from pillow_heif import register_heif_opener
    except Exception:
        return False
    register_heif_opener()
    return True


def _convert_heic_with_pillow(data: bytes, target: Path) -> None:
    _register_heif_opener()
    with Image.open(BytesIO(data)) as img:
        img.convert("RGB").save(target, format="JPEG", quality=95)


def _convert_heic_with_sips(data: bytes, suffix: str, target: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="uavape_heic_") as tmpdir:
        source = Path(tmpdir) / f"upload{suffix}"
        converted = Path(tmpdir) / "converted.jpg"
        source.write_bytes(data)
        result = subprocess.run(
            ["/usr/bin/sips", "-s", "format", "jpeg", str(source), "--out", str(converted)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if result.returncode != 0 or not converted.exists():
            detail = (result.stderr or result.stdout or "sips did not produce a JPEG").strip()
            raise RuntimeError(detail)
        shutil.copy2(converted, target)


def _convert_heic_to_jpeg(data: bytes, suffix: str, target: Path) -> str:
    errors: list[str] = []
    try:
        _convert_heic_with_pillow(data, target)
        return "pillow_heif"
    except Exception as exc:
        target.unlink(missing_ok=True)
        errors.append(f"pillow_heif/Pillow: {exc}")

    if Path("/usr/bin/sips").exists():
        try:
            _convert_heic_with_sips(data, suffix, target)
            return "sips"
        except Exception as exc:
            target.unlink(missing_ok=True)
            errors.append(f"sips: {exc}")

    raise RuntimeError("; ".join(errors) or "No HEIC decoder available")


def uploaded_video_dir() -> Path:
    return configured_path("uploaded_video_dir", "data/images/uploaded_videos")


def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem.lower()
    safe = "".join(ch if ch.isalnum() else "_" for ch in stem).strip("_")
    return safe[:80] or "upload"


def _unique_filename(directory: Path, filename: str, prefix: str = "upload") -> str:
    suffix = Path(filename).suffix.lower() or ".jpg"
    stem = f"{prefix}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{_safe_stem(filename)}"
    candidate = f"{stem}{suffix}"
    counter = 1
    while (directory / candidate).exists():
        candidate = f"{stem}_{counter:02d}{suffix}"
        counter += 1
    return candidate


def _metadata_duplicate(md5_hash: str | None) -> dict[str, Any] | None:
    if not md5_hash:
        return None
    for record in load_all(metadata_log_path()):
        if record.get("md5_hash") == md5_hash:
            return record
    return None


def _image_dimensions(path: Path) -> tuple[int | None, int | None]:
    try:
        with Image.open(path) as img:
            return img.size
    except Exception:
        return None, None


def ingest_uploaded_images(files: list[tuple[str, bytes]], batch_id: str | None = None) -> dict[str, Any]:
    settings = load_settings()
    paths = settings.get("paths", {})
    ingest_settings = settings.get("ingest", {})
    target_size = int(settings.get("target_size", 640))
    batch_id = batch_id or f"upload_photo_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    originals_dir = PROJECT_ROOT / paths.get("originals_dir", "data/images/originals")
    review_dir().mkdir(parents=True, exist_ok=True)
    originals_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for filename, data in files:
        suffix = Path(filename).suffix.lower()
        if suffix not in IMAGE_EXTENSIONS:
            skipped.append({"filename": filename, "reason": "unsupported_image_type"})
            continue
        target_filename = f"{Path(filename).stem}.jpg" if suffix in HEIC_EXTENSIONS else filename
        target_name = _unique_filename(review_dir(), target_filename, "upload_image")
        target = review_dir() / target_name
        if suffix in HEIC_EXTENSIONS:
            try:
                heic_converter = _convert_heic_to_jpeg(data, suffix, target)
            except Exception as exc:
                skipped.append({"filename": filename, "reason": "heic_decode_failed", "detail": str(exc)})
                continue
        else:
            heic_converter = None
            target.write_bytes(data)
        if not validate_image(str(target)):
            target.unlink(missing_ok=True)
            skipped.append({"filename": filename, "reason": "corrupt_or_unreadable"})
            continue
        original_width, original_height = _image_dimensions(target)
        if ingest_settings.get("preserve_original", True):
            shutil.copy2(target, originals_dir / target_name)
        resize_image(str(target), target_size)
        width, height = _image_dimensions(target)
        md5_hash = compute_md5(str(target))
        phash = compute_phash(str(target))
        duplicate = _metadata_duplicate(md5_hash)
        if duplicate:
            target.unlink(missing_ok=True)
            skipped.append({
                "filename": filename,
                "reason": "duplicate_md5",
                "matched_filename": duplicate.get("filename"),
                "matched_stage": duplicate.get("curation_stage"),
            })
            continue
        record = create_record(
            filename=target_name,
            query="manual upload",
            source_url=f"upload://{filename}",
            local_path=os.path.relpath(target, PROJECT_ROOT),
            category="positive",
            image_category="positive",
            object_class="vape",
            source_type="ground_capture",
            capture_type="ground_context",
            curation_stage="review",
            label_status="unlabelled",
            annotation_type="none",
            has_vape=True,
            num_vapes=0,
            width=width,
            height=height,
            file_size_bytes=target.stat().st_size,
            md5_hash=md5_hash,
            phash=phash,
            notes="Uploaded photo. Final positive/hard-negative/reject decision is made in Review.",
        )
        record.update({
            "upload_source_type": "uploaded_photo",
            "batch_id": batch_id,
            "upload_batch_id": batch_id,
            "original_width": original_width,
            "original_height": original_height,
            "original_path": os.path.relpath(originals_dir / target_name, PROJECT_ROOT) if ingest_settings.get("preserve_original", True) else None,
            "resized_longest_edge": target_size,
            "heic_converter": heic_converter,
        })
        append_record(metadata_log_path(), record)
        items.append({"filename": target_name, "path": os.path.relpath(target, PROJECT_ROOT), "metadata": record})

    return {"ok": True, "batch_id": batch_id, "uploaded": len(items), "skipped": skipped, "items": items}


def probe_video(path: Path) -> dict[str, Any]:
    try:
        import cv2  # type: ignore
    except Exception as exc:
        return {"ok": False, "error": f"OpenCV unavailable: {exc}"}

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"ok": False, "error": "Could not open video."}
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()
    duration = frame_count / fps if fps else 0
    return {
        "ok": True,
        "fps": fps,
        "frame_count": frame_count,
        "duration_seconds": duration,
        "width": width,
        "height": height,
    }


def ingest_uploaded_videos(
    files: list[tuple[str, bytes]],
    frame_interval_seconds: float = 1.0,
    max_frames: int = 100,
    skip_near_duplicates: bool = False,
    similarity_threshold: float = 0.96,
) -> dict[str, Any]:
    try:
        import cv2  # type: ignore
    except Exception as exc:
        raise RuntimeError(f"Video extraction requires OpenCV, but it is unavailable: {exc}") from exc

    video_dir = uploaded_video_dir()
    settings = load_settings()
    paths = settings.get("paths", {})
    ingest_settings = settings.get("ingest", {})
    originals_dir = PROJECT_ROOT / paths.get("originals_dir", "data/images/originals")
    video_dir.mkdir(parents=True, exist_ok=True)
    originals_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[dict[str, Any]] = []
    videos: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    batch_id = f"upload_video_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    interval = max(0.1, float(frame_interval_seconds or 1.0))
    frame_limit = max(1, min(1000, int(max_frames or 100)))
    threshold = max(0.0, min(1.0, float(similarity_threshold or 0.96)))

    for filename, data in files:
        suffix = Path(filename).suffix.lower()
        if suffix not in VIDEO_EXTENSIONS:
            skipped.append({"filename": filename, "reason": "unsupported_video_type"})
            continue
        video_name = _unique_filename(video_dir, filename, "upload_video")
        video_path = video_dir / video_name
        video_path.write_bytes(data)
        video_id = str(uuid.uuid4())
        video_info = probe_video(video_path)
        video_info.update({"filename": video_name, "path": os.path.relpath(video_path, PROJECT_ROOT), "video_id": video_id})
        videos.append(video_info)
        if not video_info.get("ok"):
            continue

        cap = cv2.VideoCapture(str(video_path))
        fps = float(video_info.get("fps") or 0) or 30.0
        step = max(1, round(fps * interval))
        last_small = None
        kept = 0
        frame_number = 0
        while kept < frame_limit:
            ok, frame = cap.read()
            if not ok:
                break
            if frame_number % step != 0:
                frame_number += 1
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(gray, (32, 32))
            if skip_near_duplicates and last_small is not None:
                diff = abs(small.astype("float32") - last_small.astype("float32")).mean() / 255.0
                similarity = 1.0 - diff
                if similarity >= threshold:
                    skipped.append({
                        "filename": filename,
                        "video": video_name,
                        "frame_number": frame_number,
                        "reason": "near_duplicate_frame",
                        "similarity": round(similarity, 4),
                    })
                    frame_number += 1
                    continue
            last_small = small
            target_name = _unique_filename(review_dir(), f"{Path(filename).stem}_frame_{frame_number:06d}.jpg", "video_frame")
            target = review_dir() / target_name
            cv2.imwrite(str(target), frame)
            original_width, original_height = _image_dimensions(target)
            if ingest_settings.get("preserve_original", True):
                shutil.copy2(target, originals_dir / target_name)
            target_size = int(settings.get("target_size", 640))
            resize_image(str(target), target_size)
            width, height = _image_dimensions(target)
            md5_hash = compute_md5(str(target))
            phash = compute_phash(str(target))
            duplicate = _metadata_duplicate(md5_hash)
            if duplicate:
                target.unlink(missing_ok=True)
                frame_number += 1
                continue
            record = create_record(
                filename=target_name,
                query=f"video upload frame extraction every {interval}s",
                source_url=f"upload-video://{video_name}#frame={frame_number}",
                local_path=os.path.relpath(target, PROJECT_ROOT),
                category="positive",
                image_category="positive",
                object_class="vape",
                source_type="ground_capture",
                capture_type="video_frame",
                curation_stage="review",
                label_status="unlabelled",
                annotation_type="none",
                has_vape=True,
                num_vapes=0,
                video_id=video_id,
                frame_number=frame_number,
                frame_timestamp_ms=(frame_number / fps) * 1000,
                width=width,
                height=height,
                file_size_bytes=target.stat().st_size,
                md5_hash=md5_hash,
                phash=phash,
                notes="Uploaded video frame. Near-duplicate frame skipping was enabled." if skip_near_duplicates else "Uploaded video frame. Frame interval and max-frame controls were applied.",
            )
            record.update({
                "upload_source_type": "uploaded_video_frame",
                "batch_id": batch_id,
                "upload_batch_id": batch_id,
                "original_width": original_width,
                "original_height": original_height,
                "original_path": os.path.relpath(originals_dir / target_name, PROJECT_ROOT) if ingest_settings.get("preserve_original", True) else None,
                "resized_longest_edge": target_size,
            })
            append_record(metadata_log_path(), record)
            extracted.append({"filename": target_name, "video": video_name, "frame_number": frame_number, "metadata": record})
            kept += 1
            frame_number += 1
        cap.release()

    return {
        "ok": True,
        "batch_id": batch_id,
        "videos": videos,
        "extracted": len(extracted),
        "items": extracted,
        "skipped": skipped,
        "settings": {
            "frame_interval_seconds": interval,
            "max_frames": frame_limit,
            "skip_near_duplicates": skip_near_duplicates,
            "similarity_threshold": threshold,
        },
    }
