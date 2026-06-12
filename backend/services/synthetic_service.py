from __future__ import annotations

import json
import random
import shutil
import uuid
import csv
import base64
import hashlib
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .project import PROJECT_ROOT, project_path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
BACKGROUND_CATEGORIES = {"any", "pavement", "grass", "curb_road", "far_uav"}
FOREGROUND_SOURCES = {"all", "uploaded"}
BACKGROUND_SOURCES = {"all", "uploaded", "uavvaste"}
UAVVASTE_IMAGES_DIR = Path("/Users/zainahmad/Downloads/UAVVasteDataset/images")
SCALE_PRESETS = {
    "uav_high": (0.01, 0.04),
    "uav_medium": (0.03, 0.08),
    "close_inspection": (0.08, 0.18),
    "custom": None,
}


def synthetic_root() -> Path:
    return PROJECT_ROOT / "data" / "synthetic"


def foreground_dir() -> Path:
    return synthetic_root() / "foregrounds" / "vape_cutouts"


def cleaned_foreground_dir() -> Path:
    return synthetic_root() / "foregrounds" / "vape_cutouts_cleaned"


def accepted_annotation_foreground_dir() -> Path:
    return synthetic_root() / "foregrounds" / "from_accepted_annotations"


def background_dir() -> Path:
    return synthetic_root() / "backgrounds"


def uploaded_background_dir() -> Path:
    return background_dir() / "uploaded"


def uavvaste_background_dir() -> Path:
    return background_dir() / "uavvaste"


def generated_root() -> Path:
    return synthetic_root() / "generated"


def generated_images_dir() -> Path:
    return generated_root() / "images"


def generated_labels_dir() -> Path:
    return generated_root() / "labels"


def runs_dir() -> Path:
    return synthetic_root() / "runs"


def promoted_root() -> Path:
    return synthetic_root() / "promoted"


def promoted_images_dir() -> Path:
    return promoted_root() / "images"


def promoted_labels_dir() -> Path:
    return promoted_root() / "labels"


def promotion_manifest_path() -> Path:
    return promoted_root() / "synthetic_promotion_manifest.csv"


def metadata_log_path() -> Path:
    return generated_root() / "synthetic_metadata.jsonl"


def review_log_path() -> Path:
    return generated_root() / "synthetic_review_log.jsonl"


def asset_manifest_path() -> Path:
    return synthetic_root() / "asset_manifest.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _list_images(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(path for path in directory.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def _list_images_recursive(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(path for path in directory.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def _project_relative(path: Path) -> str:
    return str(path.resolve().relative_to(PROJECT_ROOT))


def _ensure_dirs() -> None:
    for directory in [
        foreground_dir(),
        cleaned_foreground_dir(),
        accepted_annotation_foreground_dir(),
        background_dir(),
        uploaded_background_dir(),
        uavvaste_background_dir(),
        generated_images_dir(),
        generated_labels_dir(),
        runs_dir(),
        promoted_images_dir(),
        promoted_labels_dir(),
    ]:
        directory.mkdir(parents=True, exist_ok=True)


def synthetic_status(limit: int = 250) -> dict[str, Any]:
    _ensure_dirs()
    foregrounds = _list_images(foreground_dir())
    cleaned_foregrounds = _list_images(cleaned_foreground_dir())
    accepted_foregrounds = _list_images(accepted_annotation_foreground_dir())
    uploaded_backgrounds = _list_images(uploaded_background_dir())
    uavvaste_backgrounds = _list_images(uavvaste_background_dir())
    backgrounds = _backgrounds_for_source("all")
    generated = _list_images(generated_images_dir())
    generated = sorted(generated, key=lambda path: path.stat().st_mtime, reverse=True)
    latest_run = _latest_run_summary()
    decisions = _latest_synthetic_decisions()
    pending_generated = [path for path in generated if decisions.get(path.name, "generated") == "generated"]
    preview_limit = max(1, min(limit, 250))
    return {
        "ok": True,
        "paths": {
            "foregrounds": _project_relative(foreground_dir()),
            "cleaned_foregrounds": _project_relative(cleaned_foreground_dir()),
            "accepted_annotation_foregrounds": _project_relative(accepted_annotation_foreground_dir()),
            "backgrounds": _project_relative(background_dir()),
            "uploaded_backgrounds": _project_relative(uploaded_background_dir()),
            "uavvaste_backgrounds": _project_relative(uavvaste_background_dir()),
            "generated_images": _project_relative(generated_images_dir()),
            "generated_labels": _project_relative(generated_labels_dir()),
            "metadata_log": _project_relative(metadata_log_path()),
            "review_log": _project_relative(review_log_path()),
            "promoted_images": _project_relative(promoted_images_dir()),
            "promoted_labels": _project_relative(promoted_labels_dir()),
            "promotion_manifest": _project_relative(promotion_manifest_path()),
        },
        "counts": {
            "foregrounds": len(foregrounds),
            "cleaned_foregrounds": len(cleaned_foregrounds),
            "accepted_annotation_foregrounds": len(accepted_foregrounds),
            "backgrounds": len(backgrounds),
            "uploaded_backgrounds": len(uploaded_backgrounds),
            "uavvaste_backgrounds": len(uavvaste_backgrounds),
            "generated_images": len(generated),
            "pending_generated_images": len(pending_generated),
            "promoted_images": len(_list_images(promoted_images_dir())),
        },
        "foreground_quality": analyze_foregrounds(),
        "ready": len(foregrounds) > 0 and len(backgrounds) > 0,
        "latest_run": latest_run,
        "recent_images": [_image_preview_item(path) for path in generated[:preview_limit]],
        "pending_images": [_image_preview_item(path) for path in pending_generated[:preview_limit]],
        "pending_preview_limit": preview_limit,
        "foreground_previews": _foreground_previews(),
        "assets": synthetic_assets(),
    }


def synthetic_assets() -> dict[str, Any]:
    _ensure_dirs()
    manifest = _latest_asset_manifest()
    foregrounds = _asset_items(_foregrounds_for_source("all"), manifest)
    uploaded_foregrounds = _foregrounds_for_source("uploaded")
    uploaded_backgrounds = _asset_items(_list_images(uploaded_background_dir()), manifest, source="uploaded")
    uavvaste_backgrounds = _asset_items(_list_images(uavvaste_background_dir()), manifest, source="uavvaste")
    legacy_backgrounds = _asset_items(_list_images(background_dir()), manifest, source="legacy")
    return {
        "ok": True,
        "counts": {
            "foregrounds": len(foregrounds),
            "uploaded_foregrounds": len(uploaded_foregrounds),
            "cleaned_foregrounds": len(_list_images(cleaned_foreground_dir())),
            "accepted_annotation_foregrounds": len(_list_images(accepted_annotation_foreground_dir())),
            "uploaded_backgrounds": len(uploaded_backgrounds),
            "uavvaste_backgrounds": len(uavvaste_backgrounds),
            "legacy_backgrounds": len(legacy_backgrounds),
        },
        "foregrounds": foregrounds[:80],
        "uploaded_backgrounds": uploaded_backgrounds[:80],
        "uavvaste_backgrounds": uavvaste_backgrounds[:80],
        "legacy_backgrounds": legacy_backgrounds[:40],
        "manifest_path": _project_relative(asset_manifest_path()),
        "sam2_cutout_feedback": {
            "available": False,
            "planned_source": _project_relative(accepted_annotation_foreground_dir()),
            "message": "Accepted SAM2/COCO mask cutout extraction is reserved for the next implementation step.",
        },
    }


def _latest_run_summary() -> dict[str, Any] | None:
    summaries = sorted(runs_dir().glob("*/summary.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    if not summaries:
        return None
    try:
        return json.loads(summaries[0].read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _image_preview_item(path: Path) -> dict[str, Any]:
    label_path = generated_labels_dir() / f"{path.stem}.txt"
    metadata = _metadata_for_filename(path.name)
    decision = _latest_synthetic_decisions().get(path.name, "generated")
    width = metadata.get("image_width")
    height = metadata.get("image_height")
    if not width or not height:
        try:
            with Image.open(path) as image:
                width, height = image.size
        except Exception:
            width, height = None, None
    return {
        "filename": path.name,
        "path": _project_relative(path),
        "label_path": _project_relative(label_path) if label_path.exists() else None,
        "file_url": f"/api/synthetic/generated/{path.name}/file",
        "width": width,
        "height": height,
        "review_status": decision,
        "run_id": metadata.get("run_id"),
        "foreground_asset": metadata.get("foreground_asset"),
        "background_asset": metadata.get("background_asset"),
        "settings": metadata.get("settings", {}),
        "objects": metadata.get("objects", []),
        "bbox_xyxy": metadata.get("bbox_xyxy"),
        "yolo_bbox": metadata.get("yolo_bbox"),
    }


def resolve_generated_image(filename: str) -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    path = generated_images_dir() / filename
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def resolve_foreground_image(filename: str, cleaned: bool = False) -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    directory = cleaned_foreground_dir() if cleaned else foreground_dir()
    path = directory / filename
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def resolve_background_image(source: str, filename: str) -> Path:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise FileNotFoundError(filename)
    source = _clean_background_source(source)
    directories = {
        "uploaded": [uploaded_background_dir()],
        "uavvaste": [uavvaste_background_dir()],
        "all": [background_dir(), uploaded_background_dir(), uavvaste_background_dir()],
    }.get(source, [background_dir()])
    for directory in directories:
        path = directory / filename
        if path.exists() and path.is_file():
            return path
    raise FileNotFoundError(filename)


def upload_foreground_assets(files: list[tuple[str, bytes]]) -> dict[str, Any]:
    _ensure_dirs()
    items = []
    skipped = []
    existing_hashes = _hashes_for_paths(_list_images(foreground_dir()))
    for original_name, content in files:
        try:
            item = _store_asset_file(
                original_name,
                content,
                foreground_dir(),
                source_type="uploaded_cutout",
                existing_hashes=existing_hashes,
            )
            items.append(item)
            existing_hashes.add(item["sha256"])
        except ValueError as exc:
            skipped.append({"filename": original_name, "reason": str(exc)})
    return {"ok": True, "uploaded": len(items), "skipped": skipped, "items": items, "assets": synthetic_assets()}


def upload_background_assets(files: list[tuple[str, bytes]]) -> dict[str, Any]:
    _ensure_dirs()
    items = []
    skipped = []
    existing_hashes = _hashes_for_paths(_list_images_recursive(background_dir()))
    for original_name, content in files:
        try:
            item = _store_asset_file(
                original_name,
                content,
                uploaded_background_dir(),
                source_type="uploaded_background",
                existing_hashes=existing_hashes,
            )
            items.append(item)
            existing_hashes.add(item["sha256"])
        except ValueError as exc:
            skipped.append({"filename": original_name, "reason": str(exc)})
    return {"ok": True, "uploaded": len(items), "skipped": skipped, "items": items, "assets": synthetic_assets()}


def import_uavvaste_backgrounds(source_dir: str | None = None) -> dict[str, Any]:
    _ensure_dirs()
    source = Path(source_dir).expanduser() if source_dir else UAVVASTE_IMAGES_DIR
    if not source.exists() or not source.is_dir():
        raise ValueError(f"UAVVaste images folder not found: {source}")
    existing_hashes = _hashes_for_paths(_list_images(uavvaste_background_dir()))
    imported = []
    skipped = []
    for path in _list_images(source):
        content = path.read_bytes()
        digest = _sha256(content)
        if digest in existing_hashes:
            skipped.append({"filename": path.name, "reason": "duplicate_hash"})
            continue
        safe_name = _safe_asset_filename(path.name)
        output = _unique_path(uavvaste_background_dir() / safe_name)
        shutil.copy2(path, output)
        existing_hashes.add(digest)
        row = _write_asset_manifest_row(
            filename=output.name,
            path=output,
            source_type="uavvaste_background",
            original_filename=path.name,
            sha256=digest,
            source_dataset="UAVVasteDataset",
            source_path=str(path),
        )
        imported.append(row)
    return {
        "ok": True,
        "source_dir": str(source),
        "imported": len(imported),
        "skipped": len(skipped),
        "items": imported[:80],
        "skipped_items": skipped[:80],
        "assets": synthetic_assets(),
    }


def _foreground_previews() -> list[dict[str, Any]]:
    quality_by_name = {
        item.get("filename"): item
        for item in analyze_foregrounds().get("items", [])
        if item.get("filename")
    }
    cleaned_names = {path.name for path in _list_images(cleaned_foreground_dir())}
    previews = []
    for path in _list_images(foreground_dir()):
        previews.append({
            "filename": path.name,
            "file_url": f"/api/synthetic/foregrounds/{path.name}/file",
            "cleaned_file_url": f"/api/synthetic/foregrounds/{path.name}/file?cleaned=true" if path.name in cleaned_names else None,
            "has_cleaned": path.name in cleaned_names,
            "quality": quality_by_name.get(path.name, {}),
        })
    return previews


def _asset_items(paths: list[Path], manifest: dict[str, dict[str, Any]], source: str | None = None) -> list[dict[str, Any]]:
    items = []
    for path in paths:
        row = manifest.get(_project_relative(path), {})
        inferred_source = source or row.get("source_type") or ("uploaded" if path.parent == foreground_dir() else "legacy")
        if path.is_relative_to(background_dir()):
            if path.parent == uploaded_background_dir():
                inferred_source = "uploaded"
            elif path.parent == uavvaste_background_dir():
                inferred_source = "uavvaste"
        file_url = None
        if path.is_relative_to(foreground_dir()):
            file_url = f"/api/synthetic/foregrounds/{path.name}/file"
        elif path.is_relative_to(background_dir()):
            source_key = "uploaded" if path.parent == uploaded_background_dir() else ("uavvaste" if path.parent == uavvaste_background_dir() else "all")
            file_url = f"/api/synthetic/backgrounds/{source_key}/{path.name}/file"
        items.append({
            "filename": path.name,
            "path": _project_relative(path),
            "file_url": file_url,
            "source": inferred_source,
            "source_type": row.get("source_type"),
            "source_dataset": row.get("source_dataset"),
            "created_at": row.get("created_at"),
        })
    return items


def _latest_asset_manifest() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    if not asset_manifest_path().exists():
        return rows
    with asset_manifest_path().open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            path = row.get("path")
            if path:
                rows[path] = row
    return rows


def _store_asset_file(
    original_name: str,
    content: bytes,
    target_dir: Path,
    *,
    source_type: str,
    existing_hashes: set[str],
) -> dict[str, Any]:
    if not content:
        raise ValueError("empty_file")
    digest = _sha256(content)
    if digest in existing_hashes:
        raise ValueError("duplicate_hash")
    safe_name = _safe_asset_filename(original_name)
    output = _unique_path(target_dir / safe_name)
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
    except Exception as exc:
        raise ValueError(f"invalid_image: {exc}") from exc
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(content)
    return _write_asset_manifest_row(
        filename=output.name,
        path=output,
        source_type=source_type,
        original_filename=original_name,
        sha256=digest,
    )


def _write_asset_manifest_row(
    *,
    filename: str,
    path: Path,
    source_type: str,
    original_filename: str,
    sha256: str,
    source_dataset: str | None = None,
    source_path: str | None = None,
) -> dict[str, Any]:
    row = {
        "filename": filename,
        "path": _project_relative(path),
        "source_type": source_type,
        "source_dataset": source_dataset,
        "source_path": source_path,
        "original_filename": original_filename,
        "sha256": sha256,
        "created_at": _now(),
    }
    asset_manifest_path().parent.mkdir(parents=True, exist_ok=True)
    with asset_manifest_path().open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _safe_asset_filename(name: str) -> str:
    path = Path(name)
    suffix = path.suffix.lower()
    if suffix not in IMAGE_EXTENSIONS:
        suffix = ".png"
    stem = path.stem.strip().lower()
    safe = "".join(char if char.isalnum() else "_" for char in stem).strip("_")
    return f"{safe or 'asset'}{suffix}"


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(1, 10000):
        candidate = path.with_name(f"{path.stem}_{index:03d}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise ValueError(f"could_not_create_unique_name: {path.name}")


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _hashes_for_paths(paths: list[Path]) -> set[str]:
    hashes = set()
    for path in paths:
        try:
            hashes.add(_sha256(path.read_bytes()))
        except OSError:
            continue
    return hashes


def foreground_cleanup_preview(alpha_threshold: int = 16, padding: int = 8) -> dict[str, Any]:
    _ensure_dirs()
    alpha_threshold = _clean_alpha_threshold(alpha_threshold)
    padding = _clean_padding(padding)
    quality_by_name = {
        item.get("filename"): item
        for item in analyze_foregrounds().get("items", [])
        if item.get("filename")
    }
    cleaned_names = {path.name for path in _list_images(cleaned_foreground_dir())}
    items = []
    for path in _list_images(foreground_dir()):
        quality = quality_by_name.get(path.name, {})
        try:
            with Image.open(path) as image:
                rgba = image.convert("RGBA")
            cleaned, cleanup = _clean_cutout_image(rgba, alpha_threshold, padding)
            has_cleaned = path.name in cleaned_names
            is_flagged = bool(quality.get("padding_risk"))
            status = "cleaned" if has_cleaned else ("flagged" if is_flagged else "good")
            items.append({
                "filename": path.name,
                "status": status,
                "has_cleaned": has_cleaned,
                "is_flagged": is_flagged and not has_cleaned,
                "qa_flagged": is_flagged,
                "quality": quality,
                "original": {
                    "width": rgba.width,
                    "height": rgba.height,
                    "bbox": cleanup["original_bbox"],
                    "file_url": f"/api/synthetic/foregrounds/{path.name}/file",
                },
                "preview": {
                    "width": cleaned.width,
                    "height": cleaned.height,
                    "bbox": cleanup["cleaned_bbox"],
                    "file_url": (
                        f"/api/synthetic/foregrounds/{path.name}/clean-preview/file"
                        f"?alpha_threshold={alpha_threshold}&padding={padding}"
                    ),
                },
                "cleaned": {
                    "file_url": f"/api/synthetic/foregrounds/{path.name}/file?cleaned=true" if has_cleaned else None,
                },
            })
        except Exception as exc:
            items.append({
                "filename": path.name,
                "status": "flagged",
                "has_cleaned": path.name in cleaned_names,
                "is_flagged": True,
                "error": str(exc),
                "quality": quality,
            })
    return {
        "ok": True,
        "settings": {
            "alpha_threshold": alpha_threshold,
            "padding": padding,
        },
        "counts": {
            "total": len(items),
            "good": sum(1 for item in items if item.get("status") == "good"),
            "flagged": sum(1 for item in items if item.get("status") == "flagged"),
            "cleaned": sum(1 for item in items if item.get("has_cleaned")),
        },
        "items": items,
        "generation_preference": "Synthetic generation uses the cleaned copy for a cutout when it exists, otherwise the original.",
    }


def render_clean_foreground_preview(filename: str, alpha_threshold: int = 16, padding: int = 8) -> bytes:
    path = resolve_foreground_image(filename, cleaned=False)
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
    cleaned, _ = _clean_cutout_image(rgba, alpha_threshold, padding)
    output = BytesIO()
    cleaned.save(output, format="PNG")
    return output.getvalue()


def synthetic_transform_preview(
    *,
    limit: int = 8,
    rotation_min: float = -180,
    rotation_max: float = 180,
    blur_max: float = 1.2,
    noise: bool = True,
    shadow: bool = True,
    perspective_warp: bool = True,
    noise_strength: int = 7,
    shadow_strength: int = 65,
    shadow_blur_max: float = 8.0,
    perspective_strength: float = 8.0,
    color_jitter: float = 0.12,
    hue_jitter: float = 8.0,
) -> dict[str, Any]:
    _ensure_dirs()
    originals = _list_images(foreground_dir())
    if not originals:
        raise ValueError(f"No foreground cutouts found in {_project_relative(foreground_dir())}")
    limit = max(1, min(int(limit), 24))
    blur_max = max(0.0, min(float(blur_max), 8.0))
    noise_strength = max(0, min(int(noise_strength), 20))
    shadow_strength = max(0, min(int(shadow_strength), 100))
    shadow_blur_max = max(0.0, min(float(shadow_blur_max), 20.0))
    perspective_strength = max(0.0, min(float(perspective_strength), 20.0))
    color_jitter = max(0.0, min(float(color_jitter), 0.5))
    hue_jitter = max(0.0, min(float(hue_jitter), 45.0))
    rng = random.Random("synthetic-transform-preview")
    items = []
    for original in originals[:limit]:
        preferred = _preferred_foreground_path(original)
        with Image.open(preferred) as image:
            source = _trim_alpha(image.convert("RGBA"))
        baseline = _render_transform_preview_plate(source, rng=random.Random(f"baseline:{original.name}"))
        transformed = _render_transform_preview_plate(
            source,
            rng=random.Random(f"current:{original.name}"),
            rotation_min=rotation_min,
            rotation_max=rotation_max,
            blur_max=blur_max,
            noise=noise,
            shadow=shadow,
            perspective_warp=perspective_warp,
            noise_strength=noise_strength,
            shadow_strength=shadow_strength,
            shadow_blur_max=shadow_blur_max,
            perspective_strength=perspective_strength,
            color_jitter=color_jitter,
            hue_jitter=hue_jitter,
            apply_transforms=True,
        )
        items.append({
            "filename": original.name,
            "uses_cleaned_copy": preferred != original,
            "baseline": baseline,
            "current": transformed,
        })
    return {
        "ok": True,
        "items": items,
        "settings": {
            "rotation_min": rotation_min,
            "rotation_max": rotation_max,
            "blur_max": blur_max,
            "noise": noise,
            "shadow": shadow,
            "perspective_warp": perspective_warp,
            "noise_strength": noise_strength,
            "shadow_strength": shadow_strength,
            "shadow_blur_max": shadow_blur_max,
            "perspective_strength": perspective_strength,
            "color_jitter": color_jitter,
            "hue_jitter": hue_jitter,
        },
    }


def generate_synthetic_dataset(
    *,
    count: int = 25,
    scale_min: float = 0.04,
    scale_max: float = 0.18,
    rotation_min: float = -180,
    rotation_max: float = 180,
    blur_max: float = 1.2,
    noise: bool = True,
    scale_preset: str = "custom",
    shadow: bool = True,
    perspective_warp: bool = True,
    partial_occlusion: bool = False,
    background_category: str = "any",
    objects_per_image: int = 1,
    noise_strength: int = 7,
    shadow_strength: int = 65,
    shadow_blur_max: float = 8.0,
    perspective_strength: float = 8.0,
    color_jitter: float = 0.12,
    hue_jitter: float = 8.0,
    foreground_source: str = "all",
    background_source: str = "all",
) -> dict[str, Any]:
    _ensure_dirs()
    foreground_source = _clean_foreground_source(foreground_source)
    background_source = _clean_background_source(background_source)
    originals = _foregrounds_for_source(foreground_source)
    foregrounds = [_preferred_foreground_path(path) for path in originals]
    backgrounds = _filter_backgrounds(_backgrounds_for_source(background_source), background_category)
    if not foregrounds:
        raise ValueError(f"No foreground cutouts found for source {foreground_source}")
    if not backgrounds:
        raise ValueError(f"No backgrounds found for source {background_source} and category {background_category}")

    count = max(1, min(int(count), 500))
    scale_preset = _clean_scale_preset(scale_preset)
    if scale_preset != "custom":
        scale_min, scale_max = SCALE_PRESETS[scale_preset]
    scale_min = max(0.005, min(float(scale_min), 0.8))
    scale_max = max(scale_min, min(float(scale_max), 0.95))
    blur_max = max(0.0, min(float(blur_max), 8.0))
    objects_per_image = max(1, min(int(objects_per_image), 3))
    noise_strength = max(0, min(int(noise_strength), 20))
    shadow_strength = max(0, min(int(shadow_strength), 100))
    shadow_blur_max = max(0.0, min(float(shadow_blur_max), 20.0))
    perspective_strength = max(0.0, min(float(perspective_strength), 20.0))
    color_jitter = max(0.0, min(float(color_jitter), 0.5))
    hue_jitter = max(0.0, min(float(hue_jitter), 45.0))
    background_category = _clean_background_category(background_category)
    run_id = _run_id()
    run_path = runs_dir() / run_id
    run_path.mkdir(parents=True, exist_ok=True)
    rng = random.Random(run_id)

    generated: list[dict[str, Any]] = []
    for index in range(count):
        foreground_path = rng.choice(foregrounds)
        background_path = rng.choice(backgrounds)
        item = _generate_one(
            run_id=run_id,
            index=index,
            foreground_path=foreground_path,
            background_path=background_path,
            rng=rng,
            scale_min=scale_min,
            scale_max=scale_max,
            rotation_min=rotation_min,
            rotation_max=rotation_max,
            blur_max=blur_max,
            noise=noise,
            shadow=shadow,
            perspective_warp=perspective_warp,
            partial_occlusion=partial_occlusion,
            noise_strength=noise_strength,
            shadow_strength=shadow_strength,
            shadow_blur_max=shadow_blur_max,
            perspective_strength=perspective_strength,
            color_jitter=color_jitter,
            hue_jitter=hue_jitter,
            objects_per_image=objects_per_image,
            foregrounds=foregrounds,
            settings={
                "scale_preset": scale_preset,
                "scale_min": scale_min,
                "scale_max": scale_max,
                "rotation_min": rotation_min,
                "rotation_max": rotation_max,
                "blur_max": blur_max,
                "noise": noise,
                "shadow": shadow,
                "perspective_warp": perspective_warp,
                "partial_occlusion": partial_occlusion,
                "background_category": background_category,
                "foreground_source": foreground_source,
                "background_source": background_source,
                "objects_per_image": objects_per_image,
                "noise_strength": noise_strength,
                "shadow_strength": shadow_strength,
                "shadow_blur_max": shadow_blur_max,
                "perspective_strength": perspective_strength,
                "color_jitter": color_jitter,
                "hue_jitter": hue_jitter,
            },
        )
        generated.append(item)

    summary = {
        "ok": True,
        "run_id": run_id,
        "created_at": _now(),
        "requested": count,
        "generated": len(generated),
        "foreground_count": len(foregrounds),
        "background_count": len(backgrounds),
        "settings": {
            "scale_preset": scale_preset,
            "scale_min": scale_min,
            "scale_max": scale_max,
            "rotation_min": rotation_min,
            "rotation_max": rotation_max,
            "blur_max": blur_max,
            "noise": noise,
            "shadow": shadow,
            "perspective_warp": perspective_warp,
            "partial_occlusion": partial_occlusion,
            "background_category": background_category,
            "foreground_source": foreground_source,
            "background_source": background_source,
            "objects_per_image": objects_per_image,
            "noise_strength": noise_strength,
            "shadow_strength": shadow_strength,
            "shadow_blur_max": shadow_blur_max,
            "perspective_strength": perspective_strength,
            "color_jitter": color_jitter,
            "hue_jitter": hue_jitter,
        },
        "items": generated,
        "message": "Synthetic images generated separately from real curated data.",
    }
    (run_path / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _generate_one(
    *,
    run_id: str,
    index: int,
    foreground_path: Path,
    background_path: Path,
    rng: random.Random,
    scale_min: float,
    scale_max: float,
    rotation_min: float,
    rotation_max: float,
    blur_max: float,
    noise: bool,
    shadow: bool,
    perspective_warp: bool,
    partial_occlusion: bool,
    noise_strength: int,
    shadow_strength: int,
    shadow_blur_max: float,
    perspective_strength: float,
    color_jitter: float,
    hue_jitter: float,
    objects_per_image: int,
    foregrounds: list[Path],
    settings: dict[str, Any],
) -> dict[str, Any]:
    with Image.open(background_path) as bg_src:
        background = bg_src.convert("RGB")
    with Image.open(foreground_path) as fg_src:
        foreground = fg_src.convert("RGBA")

    composed = background.convert("RGBA")
    bg_w, bg_h = background.size
    yolo_lines: list[str] = []
    object_records: list[dict[str, Any]] = []
    foreground_assets: list[str] = []
    rotations: list[float] = []

    for object_index in range(objects_per_image):
        current_foreground_path = foreground_path if object_index == 0 else rng.choice(foregrounds)
        foreground_assets.append(_project_relative(current_foreground_path))
        with Image.open(current_foreground_path) as fg_src:
            foreground = fg_src.convert("RGBA")

        target_ratio = rng.uniform(scale_min, scale_max)
        target_long_side = max(4, int(bg_w * target_ratio))
        scale = target_long_side / max(1, max(foreground.width, foreground.height))
        target_width = max(4, int(foreground.width * scale))
        target_height = max(4, int(foreground.height * scale))
        foreground = foreground.resize((target_width, target_height), Image.Resampling.LANCZOS)

        rotation = rng.uniform(rotation_min, rotation_max)
        rotations.append(rotation)
        foreground = foreground.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
        foreground = _trim_alpha(foreground)
        if perspective_warp:
            foreground = _perspective_warp(foreground, rng, perspective_strength)
            foreground = _trim_alpha(foreground)
        foreground = _augment_foreground(foreground, rng, blur_max, noise, noise_strength, color_jitter, hue_jitter)

        fg_w, fg_h = foreground.size
        if fg_w >= bg_w or fg_h >= bg_h:
            fit_scale = min((bg_w * 0.7) / max(1, fg_w), (bg_h * 0.7) / max(1, fg_h))
            foreground = foreground.resize((max(4, int(fg_w * fit_scale)), max(4, int(fg_h * fit_scale))), Image.Resampling.LANCZOS)
            fg_w, fg_h = foreground.size

        x = rng.randint(0, max(0, bg_w - fg_w))
        y = rng.randint(0, max(0, bg_h - fg_h))
        alpha = foreground.getchannel("A")
        if shadow:
            _composite_shadow(composed, alpha, x, y, rng, shadow_strength, shadow_blur_max)
        composed.alpha_composite(foreground, (x, y))

        bbox = alpha.getbbox() or (0, 0, fg_w, fg_h)
        x1 = x + bbox[0]
        y1 = y + bbox[1]
        x2 = x + bbox[2]
        y2 = y + bbox[3]
        if partial_occlusion:
            _draw_partial_occlusion(composed, [x1, y1, x2, y2], rng)
        yolo = _yolo_bbox(x1, y1, x2, y2, bg_w, bg_h)
        yolo_lines.append(f"0 {yolo[0]:.6f} {yolo[1]:.6f} {yolo[2]:.6f} {yolo[3]:.6f}")
        object_records.append({
            "foreground_asset": _project_relative(current_foreground_path),
            "bbox_xyxy": [x1, y1, x2, y2],
            "yolo_bbox": yolo,
            "rotation_deg": rotation,
            "target_long_side_to_background_width": target_ratio,
        })
    composed_rgb = composed.convert("RGB")

    stem = f"synthetic_vape_{run_id}_{index:04d}_{uuid.uuid4().hex[:8]}"
    image_path = generated_images_dir() / f"{stem}.jpg"
    label_path = generated_labels_dir() / f"{stem}.txt"
    composed_rgb.save(image_path, "JPEG", quality=92, optimize=True)
    label_path.write_text("\n".join(yolo_lines) + "\n", encoding="utf-8")

    record = {
        "image_id": str(uuid.uuid4()),
        "filename": image_path.name,
        "label_filename": label_path.name,
        "source_type": "synthetic",
        "synthetic_method": "object_paste",
        "image_category": "positive",
        "object_class": "vape",
        "foreground_asset": foreground_assets[0] if foreground_assets else _project_relative(foreground_path),
        "foreground_assets": foreground_assets,
        "background_asset": _project_relative(background_path),
        "foreground_source": settings.get("foreground_source", "all"),
        "background_source": settings.get("background_source", "all"),
        "source_dataset": "UAVVasteDataset" if settings.get("background_source") == "uavvaste" else None,
        "local_path": _project_relative(image_path),
        "label_path": _project_relative(label_path),
        "bbox_xyxy": object_records[0]["bbox_xyxy"] if object_records else None,
        "yolo_bbox": object_records[0]["yolo_bbox"] if object_records else None,
        "objects": object_records,
        "transform": {
            "target_long_side_to_background_width": object_records[0]["target_long_side_to_background_width"] if object_records else None,
            "rotation_deg": rotations[0] if rotations else None,
        },
        "settings": settings,
        "run_id": run_id,
        "created_at": _now(),
        "promotion_status": "generated",
    }
    metadata_log_path().parent.mkdir(parents=True, exist_ok=True)
    with metadata_log_path().open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {**record, "file_url": f"/api/synthetic/generated/{image_path.name}/file"}


def _trim_alpha(image: Image.Image) -> Image.Image:
    bbox = image.getchannel("A").getbbox()
    return image.crop(bbox) if bbox else image


def _render_transform_preview_plate(
    image: Image.Image,
    *,
    rng: random.Random,
    rotation_min: float = 0.0,
    rotation_max: float = 0.0,
    blur_max: float = 0.0,
    noise: bool = False,
    shadow: bool = False,
    perspective_warp: bool = False,
    noise_strength: int = 0,
    shadow_strength: int = 0,
    shadow_blur_max: float = 0.0,
    perspective_strength: float = 0.0,
    color_jitter: float = 0.0,
    hue_jitter: float = 0.0,
    apply_transforms: bool = False,
) -> dict[str, Any]:
    foreground = _trim_alpha(image.convert("RGBA"))
    target_long_side = 260
    scale = target_long_side / max(1, max(foreground.width, foreground.height))
    foreground = foreground.resize(
        (max(4, int(foreground.width * scale)), max(4, int(foreground.height * scale))),
        Image.Resampling.LANCZOS,
    )
    rotation = 0.0
    if apply_transforms:
        rotation = rng.uniform(float(rotation_min), float(rotation_max))
        foreground = foreground.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
        foreground = _trim_alpha(foreground)
        if perspective_warp:
            foreground = _perspective_warp(foreground, rng, perspective_strength)
            foreground = _trim_alpha(foreground)
        foreground = _augment_foreground(foreground, rng, blur_max, noise, noise_strength, color_jitter, hue_jitter)

    margin = 34
    canvas = Image.new("RGBA", (foreground.width + margin * 2, foreground.height + margin * 2), (0, 0, 0, 0))
    x = margin
    y = margin
    if shadow and apply_transforms:
        _composite_shadow(canvas, foreground.getchannel("A"), x, y, rng, shadow_strength, shadow_blur_max)
    canvas.alpha_composite(foreground, (x, y))
    bbox = foreground.getchannel("A").getbbox()
    bbox_xyxy = [x + bbox[0], y + bbox[1], x + bbox[2], y + bbox[3]] if bbox else None
    output = BytesIO()
    canvas.save(output, format="PNG")
    return {
        "image_data_url": "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii"),
        "width": canvas.width,
        "height": canvas.height,
        "bbox_xyxy": bbox_xyxy,
        "rotation_deg": rotation,
    }


def analyze_foregrounds() -> dict[str, Any]:
    _ensure_dirs()
    items = []
    for path in _list_images(foreground_dir()):
        try:
            with Image.open(path) as image:
                rgba = image.convert("RGBA")
            alpha = rgba.getchannel("A")
            bbox = alpha.getbbox()
            if bbox:
                visible_w = bbox[2] - bbox[0]
                visible_h = bbox[3] - bbox[1]
                visible_area_ratio = (visible_w * visible_h) / max(1, rgba.width * rgba.height)
                edge_alpha = _edge_alpha_score(alpha)
                padding_risk = visible_area_ratio > 0.92 or edge_alpha > 2
            else:
                visible_area_ratio = 0
                edge_alpha = 0
                padding_risk = True
            items.append({
                "filename": path.name,
                "width": rgba.width,
                "height": rgba.height,
                "visible_area_ratio": visible_area_ratio,
                "edge_alpha_score": edge_alpha,
                "padding_risk": padding_risk,
            })
        except Exception as exc:
            items.append({"filename": path.name, "error": str(exc), "padding_risk": True})
    return {
        "count": len(items),
        "risk_count": sum(1 for item in items if item.get("padding_risk")),
        "items": items,
    }


def clean_foreground_cutouts(alpha_threshold: int = 16, padding: int = 8, flagged_only: bool = False) -> dict[str, Any]:
    _ensure_dirs()
    alpha_threshold = _clean_alpha_threshold(alpha_threshold)
    padding = _clean_padding(padding)
    flagged_names = {
        item["filename"]
        for item in analyze_foregrounds().get("items", [])
        if item.get("padding_risk") and item.get("filename")
    }
    cleaned = []
    for path in _list_images(foreground_dir()):
        if flagged_only and path.name not in flagged_names:
            continue
        cleaned.append(_write_clean_foreground(path, alpha_threshold, padding))
    return {
        "ok": True,
        "cleaned": len(cleaned),
        "output_dir": _project_relative(cleaned_foreground_dir()),
        "items": cleaned,
        "message": "Cleaned cutouts will be preferred for future synthetic generation runs.",
    }


def clean_foreground_cutout(filename: str, alpha_threshold: int = 16, padding: int = 8) -> dict[str, Any]:
    path = resolve_foreground_image(filename, cleaned=False)
    item = _write_clean_foreground(path, _clean_alpha_threshold(alpha_threshold), _clean_padding(padding))
    return {
        "ok": True,
        "cleaned": 1,
        "item": item,
        "message": "Cleaned copy written. Original cutout was not changed.",
    }


def reset_clean_foreground(filename: str) -> dict[str, Any]:
    path = resolve_foreground_image(filename, cleaned=True)
    path.unlink()
    return {
        "ok": True,
        "reset": filename,
        "message": "Cleaned copy removed. Synthetic generation will use the original cutout.",
    }


def promote_generated_image(filename: str) -> dict[str, Any]:
    image_path = resolve_generated_image(filename)
    label_path = generated_labels_dir() / f"{image_path.stem}.txt"
    if not label_path.exists():
        raise FileNotFoundError(label_path.name)
    promoted_image = promoted_images_dir() / image_path.name
    promoted_label = promoted_labels_dir() / label_path.name
    decisions = _latest_synthetic_decisions()
    if decisions.get(filename) == "promoted" and promoted_image.exists() and promoted_label.exists():
        return {
            "ok": True,
            "filename": filename,
            "status": "promoted",
            "already_promoted": True,
            "image_output": _project_relative(promoted_image),
            "label_output": _project_relative(promoted_label),
        }
    promoted_image.parent.mkdir(parents=True, exist_ok=True)
    promoted_label.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(image_path, promoted_image)
    shutil.copy2(label_path, promoted_label)
    row = _write_review_decision(filename, "promoted")
    _write_promotion_manifest()
    return {
        "ok": True,
        "filename": filename,
        "status": "promoted",
        "image_output": _project_relative(promoted_image),
        "label_output": _project_relative(promoted_label),
        "decision": row,
    }


def reject_generated_image(filename: str) -> dict[str, Any]:
    resolve_generated_image(filename)
    _remove_promoted_copy(filename)
    row = _write_review_decision(filename, "rejected")
    _write_promotion_manifest()
    return {"ok": True, "filename": filename, "status": "rejected", "decision": row}


def reset_generated_decision(filename: str) -> dict[str, Any]:
    resolve_generated_image(filename)
    _remove_promoted_copy(filename)
    row = _write_review_decision(filename, "generated")
    _write_promotion_manifest()
    return {"ok": True, "filename": filename, "status": "generated", "decision": row}


def promote_visible_generated_images(filenames: list[str] | None = None) -> dict[str, Any]:
    candidates = filenames or [path.name for path in _list_images(generated_images_dir())]
    decisions = _latest_synthetic_decisions()
    promoted = []
    skipped = []
    failed = []
    for filename in candidates:
        if decisions.get(filename) == "promoted":
            skipped.append({"filename": filename, "reason": "already_promoted"})
            continue
        if decisions.get(filename) == "rejected":
            skipped.append({"filename": filename, "reason": "rejected"})
            continue
        try:
            promoted.append(promote_generated_image(filename))
        except FileNotFoundError as exc:
            failed.append({"filename": filename, "error": str(exc)})
    return {"ok": not failed, "promoted": len(promoted), "skipped": skipped, "failed": failed, "items": promoted}


def _write_clean_foreground(path: Path, alpha_threshold: int, padding: int) -> dict[str, Any]:
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
    cropped, cleanup = _clean_cutout_image(rgba, alpha_threshold, padding)
    out_path = cleaned_foreground_dir() / path.name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(out_path)
    return {
        "source": _project_relative(path),
        "output": _project_relative(out_path),
        "original_size": [rgba.width, rgba.height],
        "cleaned_size": [cropped.width, cropped.height],
        "original_bbox": cleanup["original_bbox"],
        "cleaned_bbox": cleanup["cleaned_bbox"],
    }


def _clean_cutout_image(rgba: Image.Image, alpha_threshold: int = 16, padding: int = 8) -> tuple[Image.Image, dict[str, Any]]:
    alpha_threshold = _clean_alpha_threshold(alpha_threshold)
    padding = _clean_padding(padding)
    alpha = rgba.getchannel("A")
    original_bbox = alpha.getbbox()
    mask = alpha.point(lambda value: 255 if value > alpha_threshold else 0)
    bbox = mask.getbbox()
    if not bbox:
        transparent = Image.new("RGBA", (max(1, rgba.width), max(1, rgba.height)), (0, 0, 0, 0))
        return transparent, {
            "original_bbox": _bbox_list(original_bbox),
            "cleaned_bbox": None,
            "crop_box": None,
        }

    x1 = max(0, bbox[0] - padding)
    y1 = max(0, bbox[1] - padding)
    x2 = min(rgba.width, bbox[2] + padding)
    y2 = min(rgba.height, bbox[3] + padding)
    next_rgba = rgba.copy()
    next_rgba.putalpha(mask)
    cropped = next_rgba.crop((x1, y1, x2, y2))
    cleaned_bbox = [bbox[0] - x1, bbox[1] - y1, bbox[2] - x1, bbox[3] - y1]
    return cropped, {
        "original_bbox": _bbox_list(original_bbox),
        "cleaned_bbox": cleaned_bbox,
        "crop_box": [x1, y1, x2, y2],
    }


def _preferred_foreground_path(original_path: Path) -> Path:
    cleaned_path = cleaned_foreground_dir() / original_path.name
    return cleaned_path if cleaned_path.exists() else original_path


def _clean_alpha_threshold(value: int) -> int:
    return max(0, min(int(value), 254))


def _clean_padding(value: int) -> int:
    return max(0, min(int(value), 80))


def _bbox_list(bbox: tuple[int, int, int, int] | None) -> list[int] | None:
    return [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])] if bbox else None


def _clean_scale_preset(value: str) -> str:
    value = (value or "custom").strip().lower().replace("-", "_").replace(" ", "_")
    return value if value in SCALE_PRESETS else "custom"


def _clean_foreground_source(value: str) -> str:
    value = (value or "all").strip().lower().replace("-", "_").replace(" ", "_")
    return value if value in FOREGROUND_SOURCES else "all"


def _clean_background_source(value: str) -> str:
    value = (value or "all").strip().lower().replace("-", "_").replace(" ", "_")
    if value in {"uav", "drone", "uav_drone", "uavvaste_drone_frames"}:
        value = "uavvaste"
    return value if value in BACKGROUND_SOURCES else "all"


def _clean_background_category(value: str) -> str:
    value = (value or "any").strip().lower().replace("-", "_").replace("/", "_")
    if value in {"curb", "road", "roadside"}:
        value = "curb_road"
    if value in {"far", "uav", "high"}:
        value = "far_uav"
    return value if value in BACKGROUND_CATEGORIES else "any"


def _foregrounds_for_source(source: str) -> list[Path]:
    source = _clean_foreground_source(source)
    if source == "uploaded":
        manifest = _latest_asset_manifest()
        uploaded_paths = [
            PROJECT_ROOT / row["path"]
            for row in manifest.values()
            if row.get("source_type") == "uploaded_cutout" and row.get("path")
        ]
        uploaded_paths = [path for path in uploaded_paths if path.exists() and path.is_file()]
        return sorted(uploaded_paths) or _list_images(foreground_dir())
    return _list_images(foreground_dir()) + _list_images(accepted_annotation_foreground_dir())


def _backgrounds_for_source(source: str) -> list[Path]:
    source = _clean_background_source(source)
    if source == "uploaded":
        return _list_images(uploaded_background_dir())
    if source == "uavvaste":
        return _list_images(uavvaste_background_dir())
    legacy = _list_images(background_dir())
    return legacy + _list_images(uploaded_background_dir()) + _list_images(uavvaste_background_dir())


def _filter_backgrounds(paths: list[Path], category: str) -> list[Path]:
    category = _clean_background_category(category)
    if category == "any":
        return paths
    tokens = {
        "pavement": ["pavement", "road", "concrete", "asphalt"],
        "grass": ["grass", "park"],
        "curb_road": ["curb", "road", "roadside"],
        "far_uav": ["far", "uav", "overhead", "aerial"],
    }[category]
    filtered = [path for path in paths if any(token in path.stem.lower() for token in tokens)]
    return filtered or paths


def _perspective_warp(image: Image.Image, rng: random.Random, strength_percent: float = 8.0) -> Image.Image:
    width, height = image.size
    strength = max(0.0, min(float(strength_percent), 20.0)) / 100.0
    if width < 8 or height < 8 or strength <= 0:
        return image
    skew_x = int(width * rng.uniform(-strength, strength))
    skew_y = int(height * rng.uniform(-strength / 2, strength / 2))
    return image.transform(
        (width + abs(skew_x), height + abs(skew_y)),
        Image.Transform.AFFINE,
        (1, skew_x / max(1, height), min(0, skew_x), skew_y / max(1, width), 1, min(0, skew_y)),
        resample=Image.Resampling.BICUBIC,
        fillcolor=(0, 0, 0, 0),
    )


def _composite_shadow(canvas: Image.Image, alpha: Image.Image, x: int, y: int, rng: random.Random, strength: int = 65, blur_max: float = 8.0) -> None:
    strength = max(0, min(int(strength), 100))
    blur_max = max(0.0, min(float(blur_max), 20.0))
    if strength <= 0:
        return
    shadow_alpha = alpha.filter(ImageFilter.GaussianBlur(radius=rng.uniform(2.0, max(2.0, blur_max))))
    opacity = rng.randint(max(10, strength - 20), min(120, strength + 20))
    shadow_alpha = shadow_alpha.point(lambda value: int(value * opacity / 255))
    shadow = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    canvas.alpha_composite(shadow, (x + rng.randint(2, 10), y + rng.randint(2, 10)))


def _draw_partial_occlusion(canvas: Image.Image, bbox: list[int], rng: random.Random) -> None:
    x1, y1, x2, y2 = bbox
    draw = ImageDraw.Draw(canvas, "RGBA")
    for _ in range(rng.randint(1, 3)):
        start_x = rng.randint(max(0, x1 - 10), min(canvas.width, x2 + 10))
        start_y = rng.randint(max(0, y1 - 10), min(canvas.height, y2 + 10))
        end_x = start_x + rng.randint(-40, 40)
        end_y = start_y + rng.randint(-40, 40)
        color = rng.choice([(70, 95, 42, 110), (97, 84, 59, 100), (130, 120, 94, 90)])
        draw.line((start_x, start_y, end_x, end_y), fill=color, width=rng.randint(2, 6))


def _metadata_for_filename(filename: str) -> dict[str, Any]:
    if not metadata_log_path().exists():
        return {}
    latest = {}
    with metadata_log_path().open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("filename") == filename:
                latest = row
    return latest


def _latest_synthetic_decisions() -> dict[str, str]:
    decisions: dict[str, str] = {}
    if not review_log_path().exists():
        return decisions
    with review_log_path().open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            filename = row.get("filename")
            decision = row.get("decision")
            if filename and decision:
                decisions[filename] = decision
    return decisions


def _write_review_decision(filename: str, decision: str) -> dict[str, Any]:
    metadata = _metadata_for_filename(filename)
    label_path = generated_labels_dir() / f"{Path(filename).stem}.txt"
    row = {
        "filename": filename,
        "label_path": _project_relative(label_path) if label_path.exists() else None,
        "run_id": metadata.get("run_id"),
        "decision": decision,
        "timestamp": _now(),
        "settings": metadata.get("settings", {}),
        "foreground_asset": metadata.get("foreground_asset"),
        "foreground_assets": metadata.get("foreground_assets"),
        "background_asset": metadata.get("background_asset"),
        "foreground_source": metadata.get("foreground_source"),
        "background_source": metadata.get("background_source"),
        "source_dataset": metadata.get("source_dataset"),
    }
    review_log_path().parent.mkdir(parents=True, exist_ok=True)
    with review_log_path().open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _remove_promoted_copy(filename: str) -> None:
    for path in [promoted_images_dir() / filename, promoted_labels_dir() / f"{Path(filename).stem}.txt"]:
        if path.exists():
            path.unlink()


def _write_promotion_manifest() -> None:
    decisions = _latest_synthetic_decisions()
    rows = []
    for image_path in _list_images(promoted_images_dir()):
        label_path = promoted_labels_dir() / f"{image_path.stem}.txt"
        metadata = _metadata_for_filename(image_path.name)
        rows.append({
            "filename": image_path.name,
            "label_filename": label_path.name,
            "source_type": "synthetic",
            "decision": decisions.get(image_path.name, "promoted"),
            "run_id": metadata.get("run_id", ""),
            "image_output": _project_relative(image_path),
            "label_output": _project_relative(label_path) if label_path.exists() else "",
            "foreground_asset": metadata.get("foreground_asset", ""),
            "background_asset": metadata.get("background_asset", ""),
            "foreground_source": metadata.get("foreground_source", ""),
            "background_source": metadata.get("background_source", ""),
            "source_dataset": metadata.get("source_dataset", ""),
        })
    promotion_manifest_path().parent.mkdir(parents=True, exist_ok=True)
    with promotion_manifest_path().open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "filename",
            "label_filename",
            "source_type",
            "decision",
            "run_id",
            "image_output",
            "label_output",
            "foreground_asset",
            "background_asset",
            "foreground_source",
            "background_source",
            "source_dataset",
        ])
        writer.writeheader()
        writer.writerows(rows)


def _edge_alpha_score(alpha: Image.Image) -> float:
    width, height = alpha.size
    if width == 0 or height == 0:
        return 0
    pixels = alpha.load()
    values = []
    for x in range(width):
        values.append(pixels[x, 0])
        values.append(pixels[x, height - 1])
    for y in range(height):
        values.append(pixels[0, y])
        values.append(pixels[width - 1, y])
    return sum(values) / max(1, len(values))


def _augment_foreground(
    image: Image.Image,
    rng: random.Random,
    blur_max: float,
    noise: bool,
    noise_strength: int = 7,
    color_jitter: float = 0.12,
    hue_jitter: float = 8.0,
) -> Image.Image:
    rgb = image.convert("RGBA")
    color_jitter = max(0.0, min(float(color_jitter), 0.5))
    hue_jitter = max(0.0, min(float(hue_jitter), 45.0))
    rgb = ImageEnhance.Brightness(rgb).enhance(rng.uniform(1 - color_jitter, 1 + color_jitter))
    rgb = ImageEnhance.Contrast(rgb).enhance(rng.uniform(1 - color_jitter, 1 + color_jitter))
    rgb = ImageEnhance.Color(rgb).enhance(rng.uniform(1 - color_jitter, 1 + color_jitter))
    if hue_jitter > 0:
        rgb = _shift_hue(rgb, rng.uniform(-hue_jitter, hue_jitter))
    if blur_max > 0:
        rgb = rgb.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0, blur_max)))
    if noise:
        rgb = _add_light_noise(rgb, rng, noise_strength)
    return rgb


def _shift_hue(image: Image.Image, degrees: float) -> Image.Image:
    if degrees == 0:
        return image
    rgb = image.convert("RGBA")
    alpha = rgb.getchannel("A")
    hsv = rgb.convert("RGB").convert("HSV")
    h, s, v = hsv.split()
    shift = int((degrees / 360.0) * 255)
    h = h.point(lambda value: (value + shift) % 255)
    shifted = Image.merge("HSV", (h, s, v)).convert("RGBA")
    shifted.putalpha(alpha)
    return shifted


def _add_light_noise(image: Image.Image, rng: random.Random, max_strength: int = 7) -> Image.Image:
    pixels = image.load()
    max_strength = max(0, min(int(max_strength), 20))
    strength = rng.randint(0, max_strength)
    if strength <= 0:
        return image
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            delta = rng.randint(-strength, strength)
            pixels[x, y] = (
                max(0, min(255, r + delta)),
                max(0, min(255, g + delta)),
                max(0, min(255, b + delta)),
                a,
            )
    return image


def _yolo_bbox(x1: int, y1: int, x2: int, y2: int, width: int, height: int) -> list[float]:
    bbox_w = max(1, x2 - x1)
    bbox_h = max(1, y2 - y1)
    center_x = x1 + bbox_w / 2
    center_y = y1 + bbox_h / 2
    return [
        center_x / width,
        center_y / height,
        bbox_w / width,
        bbox_h / height,
    ]
