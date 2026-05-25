"""
Streamlit Web UI for image curation.

Launch with: python scripts/curate_images.py --web
Or directly: streamlit run scripts/_curate_web_ui.py
"""

import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from PIL import Image
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
import yaml
from PIL import Image, ImageOps

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.metadata import load_all, update_records_batch
from src.scraper import scrape_images
from scripts.ingest_images import ingest_images


# ---------------------------------------------------------------------------
# Config & Paths
# ---------------------------------------------------------------------------

@st.cache_data
def load_settings():
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)



def force_ingest_image(dup_info, paths, settings):
    import shutil
    import os
    from src.cleaner import resize_image
    from src.deduplicator import compute_md5, compute_phash
    from src.metadata import create_record, append_record
    
    cand_path = dup_info["candidate_path"]
    filename = os.path.basename(cand_path)
    
    review_dest = os.path.join(paths["review_dir"], filename)
    orig_dest = os.path.join(paths["originals_dir"], filename)
    
    os.makedirs(paths["review_dir"], exist_ok=True)
    os.makedirs(paths["originals_dir"], exist_ok=True)
    
    # 1. Copy
    shutil.copy2(cand_path, review_dest)
    shutil.copy2(cand_path, orig_dest)
    
    # 2. Resize
    resize_image(review_dest, settings.get("target_size", 640))
    
    # 3. Hash
    file_size = os.path.getsize(review_dest)
    width, height = None, None
    try:
        from PIL import Image as PILImage
        with PILImage.open(review_dest) as img:
            width, height = img.size
    except Exception:
        pass
    md5_val = compute_md5(review_dest)
    phash_val = compute_phash(review_dest)
    
    # 4. Meta
    cat_dir = os.path.dirname(cand_path)
    cat = os.path.basename(cat_dir)
    
    record = create_record(
        filename=filename,
        query="forced_ingest",
        source_url=dup_info.get("candidate_url", ""),
        local_path=os.path.relpath(review_dest, PROJECT_ROOT),
        category=cat,
        image_category=cat,
        source_type="web",
        curation_stage="review",
        md5_hash=md5_val,
        phash=phash_val,
        width=width,
        height=height,
        file_size_bytes=file_size,
    )
    append_record(paths["download_log"], record)

def get_paths(settings):
    paths = settings.get("paths", {})
    return {
        "queries_file": os.path.join(PROJECT_ROOT, paths.get("queries_file", "config/queries.yaml")),
        "raw_dir": os.path.join(PROJECT_ROOT, paths.get("raw_dir", "data/images/raw")),
        "review_dir": os.path.join(PROJECT_ROOT, paths.get("review_dir", "data/images/review")),
        "curated_dir": os.path.join(PROJECT_ROOT, paths.get("curated_dir", "data/images/curated")),
        "rejected_dir": os.path.join(PROJECT_ROOT, paths.get("rejected_dir", "data/images/rejected")),
        "originals_dir": os.path.join(PROJECT_ROOT, paths.get("originals_dir", "data/images/originals")),
        "thumbnail_dir": os.path.join(PROJECT_ROOT, paths.get("thumbnail_dir", "data/images/thumbnails")),
        "download_log": os.path.join(PROJECT_ROOT, paths.get("download_log", "data/metadata/download_log.jsonl")),
        "curation_log": os.path.join(PROJECT_ROOT, paths.get("curation_log", "data/metadata/curation_log.jsonl")),
        "scrape_runs_log": os.path.join(PROJECT_ROOT, "data", "metadata", "scrape_runs.jsonl"),
        "staging_dir": os.path.join(PROJECT_ROOT, "data", "images", "staging", "last_run"),
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def get_images_from_dir(directory: str) -> list[Path]:
    dir_path = Path(directory)
    if not dir_path.exists():
        return []
    return sorted([
        f for f in dir_path.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
    ])


@st.cache_data
def load_metadata_cache(log_path: str):
    """Load and cache all metadata records for fast querying."""
    records = load_all(log_path)
    return {r["filename"]: r for r in records if "filename" in r}


def get_record(filename: str, log_path: str) -> dict:
    cache = load_metadata_cache(log_path)
    return cache.get(filename, {})


def invalidate_metadata_cache():
    """Clear metadata cache so it reloads on next interaction."""
    load_metadata_cache.clear()


@st.cache_data(show_spinner=False)
def load_coco_cache(coco_path: str, mtime: float) -> dict:
    """Load and cache COCO master by path + mtime."""
    if not os.path.exists(coco_path):
        return {"images": [], "annotations": [], "categories": [{"id": 1, "name": "vape", "supercategory": "object"}]}
    try:
        with open(coco_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {"images": [], "annotations": [], "categories": [{"id": 1, "name": "vape", "supercategory": "object"}]}
    data.setdefault("images", [])
    data.setdefault("annotations", [])
    data.setdefault("categories", [{"id": 1, "name": "vape", "supercategory": "object"}])
    return data


def invalidate_coco_cache():
    """Clear COCO cache after accepting annotations."""
    load_coco_cache.clear()


def file_mtime(path: str | Path) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


@st.cache_data(show_spinner=False, ttl=5)
def directory_signature(directory: str) -> tuple[int, float]:
    """Cheap cache key for image directory contents."""
    paths = get_images_from_dir(directory)
    mtimes = [file_mtime(p) for p in paths]
    return len(paths), max(mtimes, default=0.0)


def record_sam2_timing(label: str, start_time: float, extra: dict | None = None) -> float:
    """Append a timing entry for the SAM 2 debug expander."""
    elapsed = time.perf_counter() - start_time
    entries = st.session_state.setdefault("sam2_perf", [])
    entry = {"label": label, "seconds": elapsed}
    if extra:
        entry.update(extra)
    entries.append(entry)
    st.session_state["sam2_perf"] = entries[-40:]
    return elapsed


def record_sam2_cache_probe(name: str, key: object) -> str:
    """Track likely cache hits/misses for the SAM 2 debug panel."""
    cache_keys = st.session_state.setdefault("sam2_cache_probe_keys", {})
    key_repr = repr(key)
    status = "hit" if cache_keys.get(name) == key_repr else "miss"
    cache_keys[name] = key_repr
    st.session_state["sam2_cache_probe_keys"] = cache_keys
    st.session_state.setdefault("sam2_cache_probe_status", {})[name] = status
    return status


@st.cache_data(show_spinner=False)
def get_sam2_positive_images(curated_dir: str, log_path: str, dir_sig: tuple[int, float], metadata_mtime: float) -> list[str]:
    """Return curated positive image paths, cached by directory and metadata mtimes."""
    images = get_images_from_dir(curated_dir)
    records = load_all(log_path)
    by_filename = {r.get("filename"): r for r in records if r.get("filename")}
    positive = []
    for img_path in images:
        record = by_filename.get(img_path.name, {})
        cat = record.get("image_category", record.get("category", "unknown"))
        if cat == "positive":
            positive.append(str(img_path))
    return positive or [str(p) for p in images]


@st.cache_data(show_spinner=False)
def get_sam2_image_pools(
    curated_dir: str,
    log_path: str,
    coco_path: str,
    dir_sig: tuple[int, float],
    metadata_mtime: float,
    coco_mtime: float,
) -> dict:
    """Build annotated/unannotated curated-positive image pools from COCO as source of truth."""
    images = get_images_from_dir(curated_dir)
    records = load_all(log_path)
    by_filename = {r.get("filename"): r for r in records if r.get("filename")}

    if os.path.exists(coco_path):
        try:
            with open(coco_path, "r", encoding="utf-8") as f:
                coco_data = json.load(f)
        except Exception:
            coco_data = {"images": [], "annotations": []}
    else:
        coco_data = {"images": [], "annotations": []}

    filename_by_id = {img.get("id"): img.get("file_name") for img in coco_data.get("images", [])}
    counts_by_filename: dict[str, int] = {}
    for ann in coco_data.get("annotations", []):
        filename = filename_by_id.get(ann.get("image_id"))
        if filename:
            counts_by_filename[filename] = counts_by_filename.get(filename, 0) + 1

    positives = []
    annotated = []
    unannotated = []
    for img_path in images:
        record = by_filename.get(img_path.name, {})
        category = record.get("image_category", record.get("category", "unknown"))
        if category != "positive":
            continue
        count = counts_by_filename.get(img_path.name, 0)
        item = {"filename": img_path.name, "path": str(img_path), "count": count}
        positives.append(item)
        if count > 0:
            annotated.append(item)
        else:
            unannotated.append(item)

    return {
        "positive": positives,
        "annotated": annotated,
        "unannotated": unannotated,
        "counts": counts_by_filename,
    }


@st.cache_data(show_spinner=False)
def load_sam2_base_display(image_path: str, image_mtime: float, display_w: int) -> dict:
    """Load a selected image once and create a display-sized RGB copy."""
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        orig_w, orig_h = img.size
        actual_display_w = min(display_w, orig_w)
        scale = actual_display_w / orig_w if orig_w else 1.0
        display_h = max(1, int(orig_h * scale))
        display = img.resize((actual_display_w, display_h))
    return {
        "image": display,
        "orig_w": orig_w,
        "orig_h": orig_h,
        "display_w": actual_display_w,
        "display_h": display_h,
        "scale": scale,
    }


@st.cache_data(show_spinner=False)
def render_sam2_static_overlay(
    image_path: str,
    image_mtime: float,
    display_w: int,
    annotations_json: str,
    proposal_json: str,
    view_ann_id: int | None = None,
) -> dict:
    """Render cached base image plus accepted/proposal overlays, excluding click marker."""
    from PIL import ImageDraw, ImageFont

    base = load_sam2_base_display(image_path, image_mtime, display_w)
    display = base["image"].copy()
    draw = ImageDraw.Draw(display)
    scale = base["scale"]
    font = ImageFont.load_default()

    try:
        annotations = json.loads(annotations_json) if annotations_json else []
    except json.JSONDecodeError:
        annotations = []

    try:
        proposal = json.loads(proposal_json) if proposal_json else None
    except json.JSONDecodeError:
        proposal = None

    overlay_items = []

    # 1. Accepted annotations: high-contrast persistent overlays.
    for idx, ann in enumerate(annotations, 1):
        ann_id = ann.get("id")
        is_selected = view_ann_id is not None and ann_id == view_ann_id
        box_color = "#00ff66" if not is_selected else "#ff00ff"
        poly_color = "#00b7ff" if not is_selected else "#ff00ff"
        label_color = "#000000"
        label_bg = "#ccff00" if not is_selected else "#ffccff"
        box = ann.get("bbox")
        if box and len(box) == 4:
            x, y, w, h = [float(v) * scale for v in box]
            draw.rectangle([x, y, x + w, y + h], outline=box_color, width=7 if is_selected else 6)
            label = f"A{idx} #{ann_id}"
            label_pos = (x + 4, max(0, y - 16))
            label_box = draw.textbbox(label_pos, label, font=font)
            draw.rectangle(label_box, fill=label_bg)
            draw.text(label_pos, label, fill=label_color, font=font)
            overlay_items.append({"kind": "accepted", "ann_id": ann_id, "bbox": ann.get("bbox"), "drawn": True})
        for poly in ann.get("segmentation") or []:
            if len(poly) >= 6:
                pts = [(poly[i] * scale, poly[i + 1] * scale) for i in range(0, len(poly) - 1, 2)]
                draw.line(pts + [pts[0]], fill=poly_color, width=5)

    # 2. Current SAM 2 proposal: orange/yellow, temporary.
    if proposal:
        box = proposal.get("bbox")
        if box and len(box) == 4:
            x, y, w, h = [float(v) * scale for v in box]
            draw.rectangle([x, y, x + w, y + h], outline="#f59e0b", width=4)
            label = "Proposal"
            label_pos = (x + 4, max(0, y + h + 2))
            label_box = draw.textbbox(label_pos, label, font=font)
            draw.rectangle(label_box, fill="#fef3c7")
            draw.text(label_pos, label, fill="#92400e", font=font)
            overlay_items.append({"kind": "proposal", "ann_id": None, "bbox": proposal.get("bbox"), "drawn": True})
        for poly in proposal.get("segmentation") or []:
            if len(poly) >= 6:
                pts = [(poly[i] * scale, poly[i + 1] * scale) for i in range(0, len(poly) - 1, 2)]
                draw.line(pts + [pts[0]], fill="#f59e0b", width=3)

    return {**base, "image": display, "overlay_items": overlay_items}


def draw_sam2_point_marker(display: Image.Image, scale: float, display_w: int, point_x: int | None, point_y: int | None) -> dict:
    """Draw the temporary prompt marker on a pre-rendered display image."""
    from PIL import ImageDraw

    marker_items = []
    if point_x is not None and point_y is not None:
        draw = ImageDraw.Draw(display)
        px = int(point_x * scale)
        py = int(point_y * scale)
        r = max(display_w // 100, 3)
        draw.ellipse((px - r, py - r, px + r, py + r), fill="red", outline="white")
        draw.line((px - r * 2, py, px + r * 2, py), fill="white", width=2)
        draw.line((px, py - r * 2, px, py + r * 2), fill="white", width=2)
        marker_items.append({"kind": "point", "ann_id": None, "bbox": None, "drawn": True})
    return {"image": display, "overlay_items": marker_items}


def render_sam2_click_display(
    image_path: str,
    image_mtime: float,
    display_w: int,
    annotations_json: str,
    proposal_json: str,
    point_x: int | None,
    point_y: int | None,
    view_ann_id: int | None = None,
) -> dict:
    """Render cached accepted/proposal layers, then draw the current point cheaply."""
    static = render_sam2_static_overlay(
        image_path,
        image_mtime,
        display_w,
        annotations_json,
        proposal_json,
        view_ann_id,
    )
    marker_start = time.perf_counter()
    marked = draw_sam2_point_marker(
        static["image"].copy(),
        static["scale"],
        static["display_w"],
        point_x,
        point_y,
    )
    record_sam2_timing("marker overlay render", marker_start, {"has_point": point_x is not None and point_y is not None})
    return {**static, "image": marked["image"], "overlay_items": static["overlay_items"] + marked["overlay_items"]}


def get_coco_image_ids_for_filename(coco_data: dict, filename: str) -> list[int]:
    return [
        im.get("id")
        for im in coco_data.get("images", [])
        if im.get("file_name") == filename
    ]


def get_coco_annotations_for_filename(coco_data: dict, filename: str) -> list[dict]:
    image_ids = {
        im.get("id")
        for im in coco_data.get("images", [])
        if im.get("file_name") == filename
    }
    if not image_ids:
        return []
    return [a for a in coco_data.get("annotations", []) if a.get("image_id") in image_ids]


def describe_annotation_type(ann: dict) -> str:
    types = []
    if ann.get("bbox"):
        types.append("bbox")
    if ann.get("segmentation"):
        types.append("segmentation")
    return "+".join(types) or "unknown"


def format_bbox(bbox: list | None) -> str:
    if not bbox or len(bbox) != 4:
        return ""
    return "[" + ", ".join(f"{float(v):.1f}" for v in bbox) + "]"


def backup_coco_master(coco_path: str) -> str | None:
    if not os.path.exists(coco_path):
        return None
    backup_path = coco_path + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy2(coco_path, backup_path)
    return backup_path


def load_coco_for_write(coco_path: str) -> dict:
    if os.path.exists(coco_path):
        try:
            with open(coco_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    else:
        data = {}
    if not data:
        data = {
            "info": {"description": "UAVape COCO Dataset", "version": "1.0"},
            "images": [],
            "annotations": [],
            "categories": [{"id": 1, "name": "vape", "supercategory": "object"}],
        }
    data.setdefault("images", [])
    data.setdefault("annotations", [])
    data.setdefault("categories", [{"id": 1, "name": "vape", "supercategory": "object"}])
    return data


def save_coco_for_write(coco_path: str, coco_data: dict) -> None:
    os.makedirs(os.path.dirname(coco_path), exist_ok=True)
    with open(coco_path, "w", encoding="utf-8") as f:
        json.dump(coco_data, f, indent=2)


def canonicalize_coco_image(coco_data: dict, filename: str, width: int, height: int) -> int:
    """
    Return one canonical COCO image id for filename.

    If duplicate image rows exist for a filename, all annotations are migrated to
    the first image id and duplicate image rows are removed. This preserves all
    annotations and prevents the UI from appearing to replace/hide previous
    annotations when a later action reads a different image_id.
    """
    matches = [im for im in coco_data["images"] if im.get("file_name") == filename]
    if not matches:
        img_id = max([im.get("id", -1) for im in coco_data["images"]], default=-1) + 1
        coco_data["images"].append({
            "id": img_id,
            "file_name": filename,
            "width": width,
            "height": height,
        })
        return img_id

    canonical = matches[0]
    canonical_id = canonical["id"]
    if width and not canonical.get("width"):
        canonical["width"] = width
    if height and not canonical.get("height"):
        canonical["height"] = height

    duplicate_ids = {im["id"] for im in matches[1:] if im.get("id") != canonical_id}
    if duplicate_ids:
        for ann in coco_data.get("annotations", []):
            if ann.get("image_id") in duplicate_ids:
                ann["image_id"] = canonical_id
        coco_data["images"] = [
            im for im in coco_data["images"]
            if im.get("file_name") != filename or im.get("id") == canonical_id
        ]

    return canonical_id


def get_or_create_coco_image(coco_data: dict, filename: str, width: int, height: int) -> int:
    return canonicalize_coco_image(coco_data, filename, width, height)


def sync_annotation_metadata(filename: str, download_log: str, coco_data: dict) -> int:
    """Sync metadata count/status from accepted COCO annotations for this image."""
    record = get_record(filename, download_log)
    if not record or "image_id" not in record:
        return 0

    anns = get_coco_annotations_for_filename(coco_data, filename)
    count = len(anns)
    ann_types = []
    for ann in anns:
        if ann.get("segmentation") and "segmentation" not in ann_types:
            ann_types.append("segmentation")
        if ann.get("bbox") and "bbox" not in ann_types:
            ann_types.append("bbox")

    is_positive = record.get("image_category", record.get("category")) == "positive"
    updates = {
        "num_vapes": count,
        "label_status": "labelled" if count > 0 else ("needs_label" if is_positive else "unlabelled"),
        "has_vape": True if count > 0 or is_positive else False,
        "annotation_type": ann_types if ann_types else "none",
    }
    from src.metadata import update_record
    update_record(download_log, record["image_id"], updates)
    return count


def append_sam2_annotation(coco_path: str, download_log: str, prop: dict, selected_filename: str) -> dict:
    """Backup COCO, append a SAM 2 proposal as an accepted annotation, and sync metadata."""
    from src.sam_assist import proposal_to_coco_annotation

    backup_path = backup_coco_master(coco_path)
    coco_data = load_coco_for_write(coco_path)
    img_filename = prop.get("image_filename", selected_filename)
    img_id = get_or_create_coco_image(
        coco_data,
        img_filename,
        int(prop.get("image_width", 0)),
        int(prop.get("image_height", 0)),
    )
    ann = proposal_to_coco_annotation(prop, img_id, 1)
    ann["category_id"] = 1
    ann["status"] = "approved"
    ann["source"] = ann.get("source", "sam2")
    ann["created_at"] = datetime.now(timezone.utc).isoformat()
    coco_data["annotations"].append(ann)
    save_coco_for_write(coco_path, coco_data)
    count = sync_annotation_metadata(img_filename, download_log, coco_data)
    return {"annotation": ann, "backup_path": backup_path, "count": count}


def delete_coco_annotation(coco_path: str, download_log: str, filename: str, ann_id: int) -> dict:
    """Backup COCO, remove one annotation by id, and sync metadata."""
    backup_path = backup_coco_master(coco_path)
    coco_data = load_coco_for_write(coco_path)
    canonicalize_coco_image(coco_data, filename, 0, 0)
    before = len(coco_data["annotations"])
    coco_data["annotations"] = [a for a in coco_data["annotations"] if int(a.get("id", -1)) != int(ann_id)]
    removed = before - len(coco_data["annotations"])
    save_coco_for_write(coco_path, coco_data)
    count = sync_annotation_metadata(filename, download_log, coco_data)
    return {"removed": removed, "backup_path": backup_path, "count": count}


def replace_coco_annotation(coco_path: str, download_log: str, old_ann_id: int, prop: dict, selected_filename: str) -> dict:
    """Backup COCO, replace one existing annotation with an accepted SAM 2 proposal, and sync metadata."""
    from src.sam_assist import proposal_to_coco_annotation

    backup_path = backup_coco_master(coco_path)
    coco_data = load_coco_for_write(coco_path)
    img_filename = prop.get("image_filename", selected_filename)
    img_id = get_or_create_coco_image(
        coco_data,
        img_filename,
        int(prop.get("image_width", 0)),
        int(prop.get("image_height", 0)),
    )
    before = len(coco_data["annotations"])
    coco_data["annotations"] = [a for a in coco_data["annotations"] if int(a.get("id", -1)) != int(old_ann_id)]
    removed = before - len(coco_data["annotations"])
    ann = proposal_to_coco_annotation(prop, img_id, 1)
    ann["category_id"] = 1
    ann["status"] = "approved"
    ann["source"] = ann.get("source", "sam2")
    ann["replaces_annotation_id"] = int(old_ann_id)
    ann["created_at"] = datetime.now(timezone.utc).isoformat()
    coco_data["annotations"].append(ann)
    save_coco_for_write(coco_path, coco_data)
    count = sync_annotation_metadata(img_filename, download_log, coco_data)
    return {"annotation": ann, "removed": removed, "backup_path": backup_path, "count": count}


def clear_sam2_prompt_state() -> None:
    for key in ("sam2_px", "sam2_py", "sam2_point_x", "sam2_display_x", "sam2_display_y"):
        st.session_state.pop(key, None)


def clear_sam2_proposal_state() -> None:
    for key in ("sam2_last_result", "sam2_last_image", "sam2_overlay_preview", "sam2_current_proposal"):
        st.session_state.pop(key, None)


def log_action(curation_log: str, filename: str, action: str, reviewer: str):
    record = {
        "filename": filename,
        "action": action,
        "reviewer": reviewer,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    os.makedirs(os.path.dirname(curation_log), exist_ok=True)
    with open(curation_log, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def move_image(filepath: Path, dest_dir: str, download_log: str, curation_log: str, action: str, stage: str, updates: dict = None):
    """Move an image, update logs, and invalidate cache."""
    os.makedirs(dest_dir, exist_ok=True)
    filename = filepath.name
    dest = os.path.join(dest_dir, filename)
    shutil.move(str(filepath), dest)

    reviewer = os.environ.get("USER", "web_ui")
    log_action(curation_log, filename, action, reviewer)

    record = get_record(filename, download_log)
    if record:
        update_dict = {
            "curation_stage": stage,
            "local_path": os.path.relpath(dest, PROJECT_ROOT),
        }
        if updates:
            update_dict.update(updates)
            
        update_records_batch(download_log, {record["image_id"]: update_dict})
    
    invalidate_metadata_cache()


def update_image_metadata(filename: str, download_log: str, updates: dict):
    """Update metadata without moving the file."""
    record = get_record(filename, download_log)
    if record:
        update_records_batch(download_log, {record["image_id"]: updates})
        invalidate_metadata_cache()


def count_images(directory: str) -> int:
    if not os.path.exists(directory):
        return 0
    return sum(1 for f in Path(directory).iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS)


def safe_index(lst: list, value: Any, default: int = 0) -> int:
    try:
        return lst.index(value)
    except ValueError:
        return default


def get_or_create_thumbnail(image_path: Path, thumbnail_dir: str, max_size: int = 384) -> str:
    """Generate or retrieve a cached thumbnail for performance."""
    os.makedirs(thumbnail_dir, exist_ok=True)
    thumb_path = os.path.join(thumbnail_dir, f"thumb_{image_path.name}")
    
    if not os.path.exists(thumb_path):
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                img.thumbnail((max_size, max_size))
                img.save(thumb_path, "JPEG", quality=85)
        except Exception as e:
            # st.error(f"Error generating thumbnail for {image_path.name}: {e}")
            return str(image_path)  # fallback to original if generation fails
            
    return thumb_path


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(page_title="Vape Dataset Curation", layout="wide")

    st.title("🔍 Image Curation Studio")
    st.caption("Browse, tag, curate, and audit your dataset queues with high-performance caching.")

    settings = load_settings()
    paths = get_paths(settings)
    
    valid_surfaces = settings.get("valid_surfaces", ["unknown", "grass", "pavement", "gravel", "leaves", "soil", "curb", "indoor"])
    valid_conditions = settings.get("valid_conditions", ["unknown", "intact", "crushed", "dirty", "wet", "partial"])
    valid_scale_bands = settings.get("valid_scale_bands", ["unknown", "small", "medium", "large"])
    valid_background_clutter = settings.get("valid_background_clutter", ["unknown", "low", "medium", "high"])
    valid_categories = settings.get("valid_categories", ["positive", "negative", "hard_negative"])

    # Sidebar stats
    with st.sidebar:
        st.header("📊 Queue Statistics")
        stats = {
            "Review Queue": count_images(paths["review_dir"]),
            "Curated Dataset": count_images(paths["curated_dir"]),
            "Rejected Collection": count_images(paths["rejected_dir"]),
        }
        for label, count in stats.items():
            st.metric(label, count)

        # Category breakdown for curated images
        curated_total = count_images(paths["curated_dir"])
        if curated_total > 0:
            st.divider()
            st.subheader("📂 Curated Breakdown")
            category_counts = {"positive": 0, "negative": 0, "hard_negative": 0}
            curated_path = Path(paths["curated_dir"])
            for f in curated_path.iterdir():
                if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS:
                    record = get_record(f.name, paths["download_log"])
                    cat = record.get("image_category", record.get("category", "unknown"))
                    if cat in category_counts:
                        category_counts[cat] += 1

            for cat, count in category_counts.items():
                pct = (count / curated_total) * 100
                label = cat.replace("_", " ").title()
                st.write(f"**{label}**: {count} ({pct:.1f}%)")
                st.progress(pct / 100)

        st.divider()
        if stats["Review Queue"] > 0:
            if st.button("✅ Approve All Remaining (w/ default tags)", type="primary"):
                images = get_images_from_dir(paths["review_dir"])
                for img_path in images:
                    move_image(img_path, paths["curated_dir"], paths["download_log"], paths["curation_log"], "approved", "curated")
                st.success(f"Approved {len(images)} images")
                st.rerun()

    # Create the Tabs interface
    tab_review, tab_curated, tab_rejected, tab_collection, tab_sam2 = st.tabs([
        "📥 Review Queue", 
        "✅ Curated Images", 
        "❌ Rejected Images",
        "🌐 Image Collection",
        "🎯 SAM 2 Annotate"
    ])

    # 📥 REVIEW QUEUE TAB
    with tab_review:
        review_images = get_images_from_dir(paths["review_dir"])
        if not review_images:
            st.success("🎉 All caught up! The review queue is empty.")
        else:
            st.write(f"**{len(review_images)} images** awaiting review in this batch.")
            
            col_page1, col_page2, col_page3 = st.columns([1, 1, 2])
            with col_page1:
                page_size = st.selectbox("Images per page", [12, 24, 48, 96], index=1)
            
            total_pages = max(1, (len(review_images) + page_size - 1) // page_size)
            if "review_page" not in st.session_state:
                st.session_state.review_page = 1
            if st.session_state.review_page > total_pages:
                st.session_state.review_page = total_pages
            
            with col_page2:
                st.write("")
                st.write("")
                st.write(f"Page **{st.session_state.review_page}** of **{total_pages}**")
                
            with col_page3:
                st.write("")
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("⬅️ Previous", disabled=(st.session_state.review_page <= 1)):
                        st.session_state.review_page -= 1
                        st.rerun()
                with col_btn2:
                    if st.button("Next ➡️", disabled=(st.session_state.review_page >= total_pages)):
                        st.session_state.review_page += 1
                        st.rerun()
            
            start_idx = (st.session_state.review_page - 1) * page_size
            end_idx = start_idx + page_size
            page_images = review_images[start_idx:end_idx]
            
            cols_per_row = 4
            for row_start in range(0, len(page_images), cols_per_row):
                cols = st.columns(cols_per_row)
                for col_idx, col in enumerate(cols):
                    img_idx = row_start + col_idx
                    if img_idx >= len(page_images):
                        break

                    img_path = page_images[img_idx]
                    filename = img_path.name
                    record = get_record(filename, paths["download_log"])
                    
                    existing_cat = record.get("image_category", record.get("category", "positive"))
                    if existing_cat not in valid_categories:
                        existing_cat = valid_categories[0]

                    existing_surface = record.get("surface", "unknown")
                    existing_condition = record.get("condition", "unknown")
                    existing_scale = record.get("scale_band", "unknown")
                    existing_clutter = record.get("background_clutter", "unknown")

                    with col:
                        st.markdown(f"**{filename[:25]}...**" if len(filename) > 25 else f"**{filename}**")
                        
                        thumb_path = get_or_create_thumbnail(img_path, paths["thumbnail_dir"])
                        try:
                            img = Image.open(thumb_path)
                            img = ImageOps.fit(img, (384, 384))
                            st.image(img, use_container_width=True)
                        except Exception as e:
                            st.error("Cannot load image.")

                        with st.expander("🏷️ Tag & Curate Image"):
                            with st.form(key=f"form_review_{start_idx + img_idx}"):
                                category = st.selectbox(
                                    "Category", 
                                    valid_categories, 
                                    index=safe_index(valid_categories, existing_cat)
                                )
                                surface = st.selectbox(
                                    "Surface", 
                                    valid_surfaces, 
                                    index=safe_index(valid_surfaces, existing_surface)
                                )
                                condition = st.selectbox(
                                    "Condition", 
                                    valid_conditions, 
                                    index=safe_index(valid_conditions, existing_condition)
                                )
                                scale = st.selectbox(
                                    "Scale Band", 
                                    valid_scale_bands, 
                                    index=safe_index(valid_scale_bands, existing_scale)
                                )
                                clutter = st.selectbox(
                                    "Background Clutter", 
                                    valid_background_clutter, 
                                    index=safe_index(valid_background_clutter, existing_clutter)
                                )
                                
                                submit = st.form_submit_button("✅ Approve (Curate)")
                                if submit:
                                    updates = {
                                        "image_category": category,
                                        "category": category,
                                        "surface": surface,
                                        "condition": condition,
                                        "scale_band": scale,
                                        "background_clutter": clutter
                                    }
                                    move_image(img_path, paths["curated_dir"], paths["download_log"], paths["curation_log"], "approved", "curated", updates)
                                    st.rerun()

                        if st.button("❌ Reject", key=f"reject_review_{start_idx + img_idx}"):
                            move_image(img_path, paths["rejected_dir"], paths["download_log"], paths["curation_log"], "rejected", "rejected")
                            st.rerun()

    # ✅ CURATED IMAGES TAB
    with tab_curated:
        curated_images = get_images_from_dir(paths["curated_dir"])
        if not curated_images:
            st.info("No curated images in the dataset yet.")
        else:
            col_filter1, col_filter2 = st.columns([1, 2])
            with col_filter1:
                cat_filter = st.selectbox("Category Filter", ["All"] + valid_categories, key="curated_cat_filter")
            with col_filter2:
                search_query = st.text_input("🔍 Filename Search", "", key="curated_search")
                
            curated_data = []
            img_path_map = {}
            for img_path in curated_images:
                filename = img_path.name
                record = get_record(filename, paths["download_log"])
                
                rec_cat = record.get("image_category", record.get("category", "unknown"))
                if cat_filter != "All" and rec_cat != cat_filter:
                    continue
                if search_query and search_query.lower() not in filename.lower():
                    continue
                    
                curated_data.append({
                    "Filename": filename,
                    "Category": rec_cat,
                    "Surface": record.get("surface", "unknown"),
                    "Condition": record.get("condition", "unknown"),
                    "Scale": record.get("scale_band", "unknown"),
                    "Clutter": record.get("background_clutter", "unknown"),
                    "Source": record.get("source_type", "unknown"),
                })
                img_path_map[filename] = img_path
                
            st.write(f"Showing **{len(curated_data)}** curated dataset records.")
            
            if curated_data:
                view_mode = st.radio("View Mode", ["Table", "Grid"], horizontal=True, key="curated_view_mode")
                
                if view_mode == "Table":
                    df = pd.DataFrame(curated_data)
                    event = st.dataframe(
                        df,
                        use_container_width=True,
                        hide_index=True,
                        on_select="rerun",
                        selection_mode="single-row"
                    )
                    
                    selected_rows = event.selection.rows
                    if selected_rows:
                        selected_idx = selected_rows[0]
                        selected_filename = df.iloc[selected_idx]["Filename"]
                        img_path = img_path_map[selected_filename]
                        record = get_record(selected_filename, paths["download_log"])
                        
                        st.divider()
                        st.subheader(f"Preview: {selected_filename}")
                        
                        col_prev1, col_prev2 = st.columns([1, 2])
                        with col_prev1:
                            thumb_path = get_or_create_thumbnail(img_path, paths["thumbnail_dir"])
                            try:
                                img = Image.open(thumb_path)
                                st.image(img, use_container_width=True)
                            except Exception as e:
                                st.error("Cannot load image file.")
                                
                            col_action1, col_action2 = st.columns(2)
                            with col_action1:
                                if st.button("🔄 Return to Review", key="curated_ret_rev"):
                                    move_image(img_path, paths["review_dir"], paths["download_log"], paths["curation_log"], "returned_to_review", "review")
                                    st.rerun()
                            with col_action2:
                                if st.button("❌ Reject Image", key="curated_rej"):
                                    move_image(img_path, paths["rejected_dir"], paths["download_log"], paths["curation_log"], "rejected", "rejected")
                                    st.rerun()

                        with col_prev2:
                            with st.form(key=f"form_edit_curated"):
                                st.write("✏️ **Re-tag / Edit Metadata**")
                                new_category = st.selectbox("Category", valid_categories, index=safe_index(valid_categories, record.get("image_category", "unknown")))
                                new_surface = st.selectbox("Surface", valid_surfaces, index=safe_index(valid_surfaces, record.get("surface", "unknown")))
                                new_condition = st.selectbox("Condition", valid_conditions, index=safe_index(valid_conditions, record.get("condition", "unknown")))
                                new_scale = st.selectbox("Scale Band", valid_scale_bands, index=safe_index(valid_scale_bands, record.get("scale_band", "unknown")))
                                new_clutter = st.selectbox("Background Clutter", valid_background_clutter, index=safe_index(valid_background_clutter, record.get("background_clutter", "unknown")))
                                
                                if st.form_submit_button("💾 Save Changes"):
                                    updates = {
                                        "image_category": new_category,
                                        "category": new_category,
                                        "surface": new_surface,
                                        "condition": new_condition,
                                        "scale_band": new_scale,
                                        "background_clutter": new_clutter
                                    }
                                    update_image_metadata(selected_filename, paths["download_log"], updates)
                                    st.success("Metadata updated!")
                                    st.rerun()
                else:
                    # GRID VIEW
                    col_page1, col_page2, col_page3 = st.columns([1, 1, 2])
                    with col_page1:
                        c_page_size = st.selectbox("Images per page", [24, 48, 96, 200], index=1, key="curated_pg_size")
                    
                    c_total_pages = max(1, (len(curated_data) + c_page_size - 1) // c_page_size)
                    if "curated_page" not in st.session_state:
                        st.session_state.curated_page = 1
                    if st.session_state.curated_page > c_total_pages:
                        st.session_state.curated_page = c_total_pages
                    
                    with col_page2:
                        st.write("")
                        st.write("")
                        st.write(f"Page **{st.session_state.curated_page}** of **{c_total_pages}**")
                        
                    with col_page3:
                        st.write("")
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("⬅️ Previous", disabled=(st.session_state.curated_page <= 1), key="cur_prev"):
                                st.session_state.curated_page -= 1
                                st.rerun()
                        with col_btn2:
                            if st.button("Next ➡️", disabled=(st.session_state.curated_page >= c_total_pages), key="cur_next"):
                                st.session_state.curated_page += 1
                                st.rerun()
                                
                    start_idx = (st.session_state.curated_page - 1) * c_page_size
                    end_idx = start_idx + c_page_size
                    page_data = curated_data[start_idx:end_idx]
                    
                    cols_per_row = 6
                    for row_start in range(0, len(page_data), cols_per_row):
                        cols = st.columns(cols_per_row)
                        for col_idx, col in enumerate(cols):
                            img_idx = row_start + col_idx
                            if img_idx >= len(page_data):
                                break
                                
                            item = page_data[img_idx]
                            filename = item["Filename"]
                            img_path = img_path_map[filename]
                            
                            with col:
                                thumb_path = get_or_create_thumbnail(img_path, paths["thumbnail_dir"])
                                try:
                                    img = Image.open(thumb_path)
                                    img = ImageOps.fit(img, (256, 256))
                                    st.image(img, use_container_width=True)
                                except Exception:
                                    st.error("No image")
                                    
                                with st.popover("Details & Actions"):
                                    st.write(f"**{filename}**")
                                    st.write(f"Category: {item['Category']}")
                                    
                                    c1, c2 = st.columns(2)
                                    with c1:
                                        if st.button("🔄 Review", key=f"grid_rev_{filename}"):
                                            move_image(img_path, paths["review_dir"], paths["download_log"], paths["curation_log"], "returned_to_review", "review")
                                            st.rerun()
                                    with c2:
                                        if st.button("❌ Reject", key=f"grid_rej_{filename}"):
                                            move_image(img_path, paths["rejected_dir"], paths["download_log"], paths["curation_log"], "rejected", "rejected")
                                            st.rerun()


    # ❌ REJECTED IMAGES TAB
    with tab_rejected:
        rejected_images = get_images_from_dir(paths["rejected_dir"])
        if not rejected_images:
            st.info("No rejected images currently.")
        else:
            search_rejected = st.text_input("🔍 Filename Search", "", key="rejected_search")
            
            rej_data = []
            rej_path_map = {}
            for img_path in rejected_images:
                filename = img_path.name
                if search_rejected and search_rejected.lower() not in filename.lower():
                    continue
                record = get_record(filename, paths["download_log"])
                rej_data.append({
                    "Filename": filename,
                    "Category": record.get("image_category", "unknown"),
                })
                rej_path_map[filename] = img_path
                
            st.write(f"Showing **{len(rej_data)}** rejected image records.")
            
            if rej_data:
                df_rej = pd.DataFrame(rej_data)
                event_rej = st.dataframe(
                    df_rej,
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row"
                )
                
                selected_rows_rej = event_rej.selection.rows
                if selected_rows_rej:
                    selected_idx = selected_rows_rej[0]
                    selected_filename = df_rej.iloc[selected_idx]["Filename"]
                    img_path = rej_path_map[selected_filename]
                    
                    st.divider()
                    st.subheader(f"Preview: {selected_filename}")
                    
                    col_prev1, col_prev2 = st.columns([1, 2])
                    with col_prev1:
                        thumb_path = get_or_create_thumbnail(img_path, paths["thumbnail_dir"])
                        try:
                            img = Image.open(thumb_path)
                            st.image(img, use_container_width=True)
                        except Exception as e:
                            st.error("Cannot load image file.")
                            
                    with col_prev2:
                        st.write("### Actions")
                        if st.button("🔄 Restore to Review", key="rej_restore"):
                            move_image(img_path, paths["review_dir"], paths["download_log"], paths["curation_log"], "returned_to_review", "review")
                            st.rerun()
                        if st.button("✅ Approve (Curate)", key="rej_approve"):
                            move_image(img_path, paths["curated_dir"], paths["download_log"], paths["curation_log"], "approved", "curated")
                            st.rerun()

    # 🌐 IMAGE COLLECTION TAB
    with tab_collection:
        st.header("🌐 Image Collection & Scraping")
        st.write("Scrape images directly into a staging directory and ingest them into your Review Queue safely.")

        # Configuration Section
        st.subheader("1. Scraper Configuration")
        col_c1, col_c2, col_c3 = st.columns(3)
        with col_c1:
            backend = st.selectbox("Backend", ["Bing", "DuckDuckGo (Not Implemented)"], index=0)
            if backend != "Bing":
                st.warning("Only Bing is currently supported.")
        with col_c2:
            cat_choice = st.selectbox("Category to Scrape", ["All Categories"] + valid_categories, index=0)
        with col_c3:
            default_max = settings.get("max_images_per_query", 50)
            max_per_q = st.number_input("Max Images per Query", min_value=1, max_value=200, value=default_max)
            
        col_c4, col_c5 = st.columns(2)
        with col_c4:
            slow_mode = st.checkbox("Slow Mode (Extra Cautious Pacing)", value=True)
        with col_c5:
            default_delay = settings.get("rate_limit_delay", 3.0)
            delay_val = st.number_input("Base Delay Between Queries (s)", min_value=0.0, max_value=60.0, value=default_delay if not slow_mode else max(default_delay*2, 6.0))

        st.divider()

        col_qe1, col_qe2 = st.columns([1, 1])
        with col_qe1:
            # Query Editor Section
            st.subheader("2. Query Editor")
            try:
                with open(paths["queries_file"], "r") as f:
                    queries_yaml = yaml.safe_load(f) or {}
            except Exception as e:
                st.error(f"Failed to load {paths['queries_file']}: {e}")
                queries_yaml = {"positive": [], "negative": [], "hard_negative": []}

            # Initialize session state values from config if not present
            for cat in valid_categories:
                state_key = f"qa_{cat}"
                if state_key not in st.session_state:
                    qs = queries_yaml.get(cat, [])
                    st.session_state[state_key] = "\n".join(qs)

            # Process any pending queries queued to be added from LLM assistant
            if "should_add_queries" in st.session_state:
                to_add = st.session_state.pop("should_add_queries")
                added_count = 0
                for cat, new_qs in to_add.items():
                    state_key = f"qa_{cat}"
                    curr_text = st.session_state.get(state_key, "")
                    curr_list = [l.strip() for l in curr_text.split("\n") if l.strip()]
                    for new_q in new_qs:
                        if new_q not in curr_list:
                            curr_list.append(new_q)
                            added_count += 1
                    st.session_state[state_key] = "\n".join(curr_list)
                if added_count > 0:
                    st.toast(f"🔌 Added {added_count} queries to editor!")

            edited_queries = {}
            for cat in valid_categories:
                with st.expander(f"📝 Edit {cat.replace('_', ' ').title()} Queries", expanded=(cat_choice == cat or cat_choice == "All Categories")):
                    edited_text = st.text_area(f"{cat} queries (one per line)", height=150, key=f"qa_{cat}")
                    edited_queries[cat] = [line.strip() for line in edited_text.split("\n") if line.strip()]

            if st.button("💾 Save queries to config"):
                try:
                    with open(paths["queries_file"], "w") as f:
                        yaml.dump(edited_queries, f)
                    st.success("Saved queries to config/queries.yaml!")
                except Exception as e:
                    st.error(f"Failed to save queries: {e}")

        with col_qe2:
            # 💡 LLM Query Assistant & Fallback Panel
            st.subheader("💡 LLM Query Assistant")
            with st.expander("✨ Generate Search Queries using LLM / combinatorial rules", expanded=False):
                st.write("Need better queries? Generate precise terms that search engines love.")
            
                # Provider selector
                col_llm1, col_llm2 = st.columns(2)
                with col_llm1:
                    llm_provider = st.selectbox(
                        "API Provider",
                        ["None (Rule-based Fallback)", "OpenAI", "Gemini", "Local"],
                        index=0,
                        key="llm_provider"
                    )
                with col_llm2:
                    # Show key statuses
                    if llm_provider == "OpenAI":
                        key_exists = "OPENAI_API_KEY" in os.environ
                        st.info("Using env `OPENAI_API_KEY`" if key_exists else "⚠️ `OPENAI_API_KEY` missing (will fallback to rules)")
                    elif llm_provider == "Gemini":
                        key_exists = "GEMINI_API_KEY" in os.environ
                        st.info("Using env `GEMINI_API_KEY`" if key_exists else "⚠️ `GEMINI_API_KEY` missing (will fallback to rules)")
                    elif llm_provider == "Local":
                        st.info(f"Using local server at: `{os.environ.get('LOCAL_API_BASE', 'http://localhost:11434/v1')}`")
                    else:
                        st.write("Using rule-based combinatorial query compiler.")

                # Input description
                desc_target = st.text_area(
                    "Describe what you want more of",
                    placeholder="e.g., discarded vapes littered outdoors on grass, pavement, mud, near roads, not product photos",
                    key="llm_target"
                )
            
                target_cat = st.selectbox(
                    "Target Category for Suggestions",
                    ["positive", "negative", "hard_negative", "all"],
                    index=0,
                    key="llm_target_cat"
                )
            
                if st.button("Suggest queries"):
                    # Call LLM helper
                    from src.llm import generate_queries
                    with st.spinner("Generating queries..."):
                        suggestions, mode = generate_queries(
                            provider=llm_provider.split()[0], # strip comments
                            category=target_cat,
                            user_prompt=desc_target,
                            existing_queries=edited_queries
                        )
                        st.session_state["llm_suggestions"] = suggestions
                        st.session_state["llm_mode"] = mode
                    
                if "llm_suggestions" in st.session_state:
                    st.success(f"Generated suggestions using **{st.session_state['llm_mode']}**:")
                
                    # Checkbox for each suggestion
                    sugs = st.session_state["llm_suggestions"]
                    selected_queries = {cat: [] for cat in valid_categories}
                
                    for group_key, qs in sugs.items():
                        mapped_cat = target_cat
                        if mapped_cat == "all":
                            if "hard_negative" in group_key:
                                mapped_cat = "hard_negative"
                            elif "negative" in group_key:
                                mapped_cat = "negative"
                            else:
                                mapped_cat = "positive"
                        elif "hard_negative" in group_key:
                            mapped_cat = "hard_negative"
                        
                        if not qs:
                            continue
                        
                        st.write(f"**{group_key.replace('_', ' ').title()}** (maps to *{mapped_cat}*)")
                        for q in qs:
                            # Display checkbox
                            if st.checkbox(q, value=True, key=f"sug_cb_{q}"):
                                selected_queries[mapped_cat].append(q)
                            
                    # Merge button
                    if st.button("🔌 Add selected queries to editor"):
                        has_selection = any(len(new_qs) > 0 for new_qs in selected_queries.values())
                        if has_selection:
                            st.session_state["should_add_queries"] = selected_queries
                            st.rerun()
                        else:
                            st.warning("No queries were selected.")

        st.divider()

        st.divider()

        # Run Section
        st.subheader("3. Run Image Collection")
        st.info("Images will be staged, deduplicated, resized, and preserved (if configured) before entering the Review Queue.")
        
        # If user interrupted, show prompt
        if st.session_state.get("cancel_requested", False):
            st.warning("⚠️ Scraping was interrupted!")
            st.write("You have files in the staging directory. Do you want to ingest what was downloaded so far, or discard them?")
            c1, c2 = st.columns(2)
            if c1.button("📥 Ingest Staged Files"):
                st.session_state.cancel_requested = False
                st.session_state.ingest_only = True
                st.rerun()
            if c2.button("🗑️ Discard and Clear"):
                import shutil
                if os.path.exists(paths["staging_dir"]):
                    shutil.rmtree(paths["staging_dir"])
                st.session_state.cancel_requested = False
                st.success("Staging cleared.")
                st.rerun()
            st.stop() # Stop further execution until they decide
        
        col_btn1, col_btn2 = st.columns([1, 1])
        with col_btn1:
            if st.button("🚀 Start Image Collection", type="primary"):
                st.session_state.scraping = True
                st.session_state.ingest_only = False
                st.session_state.cancel_requested = False
                import shutil
                if os.path.exists(paths["staging_dir"]):
                    shutil.rmtree(paths["staging_dir"])
                os.makedirs(paths["staging_dir"], exist_ok=True)
        
        with col_btn2:
            if st.session_state.get("scraping", False) and not st.session_state.get("ingest_only", False):
                st.button("🛑 Cancel Scraping", on_click=lambda: st.session_state.update({"cancel_requested": True}))

        if st.session_state.get("scraping", False) or st.session_state.get("ingest_only", False):
            # Prepare queries
            run_queries = {}
            if cat_choice == "All Categories":
                run_queries = edited_queries
            else:
                run_queries = {cat_choice: edited_queries[cat_choice]}

            # UI Elements for progress
            progress_bar = st.progress(0)
            status_text = st.empty()
            metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
            with metric_col1:
                met_down = st.empty()
            with metric_col2:
                met_dup = st.empty()
            with metric_col3:
                met_fail = st.empty()
            with metric_col4:
                met_total = st.empty()
                
            log_container = st.empty()
            log_messages = []

            def update_logs(msg: str):
                log_messages.append(msg)
                # Show last 10 logs
                log_container.code("\n".join(log_messages[-10:]), language="text")

            # Scraper Stats
            scrape_stats = {"downloaded": 0, "duplicate_skipped": 0, "failed": 0, "queries_done": 0, "total_queries": 0}

            def progress_callback(event: dict):
                # Update UI based on event
                if event["type"] == "run_started":
                    scrape_stats["total_queries"] = event["total_queries"]
                    update_logs("🚀 Run started...")
                elif event["type"] == "query_started":
                    update_logs(f"🔍 Searching: '{event['query']}'")
                    status_text.write(f"**Current Query:** {event['query']} ({event['query_num']}/{event['total_queries']})")
                    progress_bar.progress((event['query_num'] - 1) / event['total_queries'])
                elif event["type"] == "image_downloaded":
                    scrape_stats["downloaded"] += 1
                    met_down.metric("Downloaded", scrape_stats["downloaded"])
                elif event["type"] == "duplicate_skipped":
                    scrape_stats["duplicate_skipped"] += 1
                    met_dup.metric("Dupes (Filename)", scrape_stats["duplicate_skipped"])
                elif event["type"] == "image_failed":
                    scrape_stats["failed"] += 1
                    met_fail.metric("Failed", scrape_stats["failed"])
                elif event["type"] == "waiting":
                    update_logs(f"⏳ Waiting {event['delay']:.1f}s...")
                elif event["type"] == "query_finished":
                    scrape_stats["queries_done"] += 1
                    progress_bar.progress(scrape_stats["queries_done"] / scrape_stats["total_queries"])

            try:
                run_start = datetime.now(timezone.utc)
                if not st.session_state.get("ingest_only", False):
                    # 1. Scrape into staging
                    with st.spinner("Scraping images..."):
                        from src.scraper import scrape_images
                        scrape_results = scrape_images(
                            queries=run_queries,
                            output_dir=paths["staging_dir"],
                            log_path=None, # Ingest will handle logging
                            max_per_query=max_per_q,
                            rate_limit_delay=delay_val,
                            backend="bing",
                            progress_callback=progress_callback
                        )
                    progress_bar.progress(1.0)
                    status_text.write("✅ Scraping complete. Starting ingestion...")
                else:
                    status_text.write("✅ Skipping scrape. Ingesting staged files...")
                
                # 2. Ingest
                ingest_settings = settings.get("ingest", {})
                preserve_original = ingest_settings.get("preserve_original", True)
                
                ingest_stats = {
                    "found": 0,
                    "ingested": 0,
                    "corrupt": 0,
                    "too_small": 0,
                    "exact_duplicates": 0,
                    "near_duplicates": 0,
                    "source_url_duplicates": 0,
                    "filename_collisions": 0,
                    "weak_signal_duplicates": 0,
                }
                
                all_duplicates = []
                
                with st.spinner("Ingesting, validating, and deduplicating..."):
                    for cat in run_queries.keys():
                        cat_dir = os.path.join(paths["staging_dir"], cat)
                        if os.path.exists(cat_dir):
                            update_logs(f"📦 Ingesting {cat} images...")
                            from scripts.ingest_images import ingest_images
                            stats, duplicate_runs = ingest_images(
                                source_dir=cat_dir,
                                review_dir=paths["review_dir"],
                                log_path=paths["download_log"],
                                category=cat,
                                source_type="web",
                                recursive=False,
                                min_resolution=settings.get("min_resolution", [150, 150]),
                                target_size=settings.get("target_size", 640),
                                do_resize=True,
                                hash_threshold=settings.get("hash_threshold", 8),
                                preserve_original=preserve_original,
                                originals_dir=paths["originals_dir"],
                                return_details=True
                            )
                            for k, v in stats.items():
                                ingest_stats[k] = ingest_stats.get(k, 0) + v
                            all_duplicates.extend(duplicate_runs)
                
                # 3. Log run
                run_record = {
                    "run_id": f"run_{int(time.time())}",
                    "timestamp_start": run_start.isoformat(),
                    "timestamp_end": datetime.now(timezone.utc).isoformat(),
                    "backend": "bing",
                    "categories_run": list(run_queries.keys()),
                    "queries_used": run_queries,
                    "max_images_per_query": max_per_q,
                    "slow_mode": slow_mode,
                    "delay_settings": delay_val,
                    "scraper_stats": scrape_stats,
                    "ingest_stats": ingest_stats
                }
                
                os.makedirs(os.path.dirname(paths["scrape_runs_log"]), exist_ok=True)
                with open(paths["scrape_runs_log"], "a", encoding="utf-8") as f:
                    f.write(json.dumps(run_record, ensure_ascii=False) + "\n")
                    
                invalidate_metadata_cache()
                
                st.session_state.last_run_summary = {
                    "scrape_stats": scrape_stats,
                    "ingest_stats": ingest_stats,
                    "all_duplicates": all_duplicates
                }
                
                st.success(f"🎉 Run Complete! Added {ingest_stats['ingested']} new images to the Review Queue.")
            except Exception as e:
                st.error(f"Error during collection: {e}")
            finally:
                st.session_state.scraping = False
                st.session_state.ingest_only = False

        # --- Run Summary Rendering ---
        if st.session_state.get("last_run_summary"):
            summary = st.session_state.last_run_summary
            scrape_stats = summary["scrape_stats"]
            ingest_stats = summary["ingest_stats"]
            all_duplicates = summary["all_duplicates"]
            
            st.subheader("Run Summary")
            
            # Metric Cards
            m_col1, m_col2, m_col3, m_col4 = st.columns(4)
            with m_col1:
                st.metric("Total Staged", ingest_stats.get("found", 0))
            with m_col2:
                st.metric("Ingested (Review)", ingest_stats.get("ingested", 0), delta=f"+{ingest_stats.get('ingested', 0)}" if ingest_stats.get('ingested', 0) else None)
            with m_col3:
                skips = (ingest_stats.get("exact_duplicates", 0) + 
                         ingest_stats.get("near_duplicates", 0) + 
                         ingest_stats.get("source_url_duplicates", 0) +
                         ingest_stats.get("filename_collisions", 0))
                st.metric("Duplicates Skipped", skips)
            with m_col4:
                st.metric("Weak-Signal Warnings", ingest_stats.get("weak_signal_duplicates", 0))

            sum_col1, sum_col2 = st.columns(2)
            with sum_col1:
                st.write("**Scraper Stats**")
                st.json(scrape_stats)
            with sum_col2:
                st.write("**Ingest Stats**")
                st.json(ingest_stats)
                
            if all_duplicates:
                with st.expander("🔍 View duplicate examples", expanded=True):
                    skips_list = [d for d in all_duplicates if not d.get("is_warning_only")]
                    warns_list = [d for d in all_duplicates if d.get("is_warning_only")]
                    
                    if skips_list:
                        st.write("### 🛑 Automatically Skipped Duplicates")
                        for idx, skip in enumerate(skips_list):
                            cand_path = skip["candidate_path"]
                            matched_filename = skip["matched_filename"]
                            matched_stage = skip["matched_stage"]
                            reason = skip["duplicate_reason"]
                            
                            st.write("---")
                            c1, c2 = st.columns(2)
                            try:
                                c1.image(cand_path, caption=f"New (Candidate)\nReason: {reason}")
                            except Exception:
                                c1.error(f"Image deleted or inaccessible: {os.path.basename(cand_path)}")
                                
                            existing_path = os.path.join(paths.get(f"{matched_stage}_dir", ""), matched_filename)
                            if os.path.exists(existing_path):
                                c2.image(existing_path, caption=f"Existing Match ({matched_stage})")
                            else:
                                c2.error(f"Existing image not found: {matched_filename}")
                                
                            if c1.button(f"🚀 Force Ingest", key=f"force_ingest_{idx}_{hash(cand_path)}"):
                                try:
                                    force_ingest_image(skip, paths, settings)
                                    st.session_state.last_run_summary["all_duplicates"].remove(skip)
                                    st.session_state.last_run_summary["ingest_stats"]["ingested"] += 1
                                    # Decrease skipped metric
                                    st.success("Forced ingest successful!")
                                    invalidate_metadata_cache()
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Failed to force ingest: {e}")
                                    
                    if warns_list:
                        st.write("### ⚠️ Weak-Signal & Borderline Warnings (Ingested)")
                        for idx, warn in enumerate(warns_list):
                            cand_path = warn["candidate_path"]
                            matched_filename = warn["matched_filename"]
                            matched_stage = warn["matched_stage"]
                            reason = warn["duplicate_reason"]
                            
                            st.write("---")
                            c1, c2 = st.columns(2)
                            
                            cand_review_path = os.path.join(paths["review_dir"], os.path.basename(cand_path))
                            
                            if os.path.exists(cand_review_path):
                                c1.image(cand_review_path, caption=f"New (Ingested)\nReason: {reason}")
                            else:
                                c1.warning("Candidate image moved or unavailable")
                                
                            existing_path = os.path.join(paths.get(f"{matched_stage}_dir", ""), matched_filename)
                            if os.path.exists(existing_path):
                                c2.image(existing_path, caption=f"Existing Match ({matched_stage})")
                            else:
                                c2.error(f"Existing image not found: {matched_filename}")

        st.divider()
        st.subheader("4. Manual Ingest")
        st.write("For uploading ground capture or local datasets, place them in a folder and run `python scripts/ingest_images.py` from the terminal.")

        st.divider()
        st.subheader("5. SAM 3 Annotation Assistant (Optional)")
        sam3_config = settings.get("sam3", {})
        
        with st.expander("🤖 SAM 3 Proposals & Review", expanded=False):
            from src.sam3_assist import check_sam3_available
            is_avail, msg = check_sam3_available(settings)
            
            if not sam3_config.get("enabled"):
                st.warning("SAM 3 is disabled in settings.yaml.")
            elif not is_avail:
                st.error(f"SAM 3 is unavailable: {msg}")
            else:
                st.success("✅ SAM 3 is available and ready!")
                
                # --- Generate Proposals ---
                st.write("### Generate Proposals")
                c1, c2 = st.columns(2)
                with c1:
                    default_prompts = sam3_config.get("default_prompts", ["vape"])
                    prompts_str = st.text_input("Prompts (comma-separated)", ", ".join(default_prompts))
                with c2:
                    limit = st.number_input("Limit (0 = all)", min_value=0, value=10)
                    
                if st.button("🚀 Generate Proposals (Curated)"):
                    with st.spinner("Running SAM 3 generation script..."):
                        import subprocess
                        prompts_list = [p.strip() for p in prompts_str.split(",") if p.strip()]
                        cmd = [
                            sys.executable, "scripts/generate_sam3_proposals.py",
                            "--images-dir", paths["curated_dir"],
                            "--output", os.path.join(sam3_config.get("proposal_output_dir", "data/annotations/sam3_proposals"), "sam3_proposals.json"),
                            "--prompts"
                        ] + prompts_list + ["--limit", str(limit)]
                        
                        result = subprocess.run(cmd, capture_output=True, text=True)
                        if result.returncode == 0:
                            st.success("Proposals generated successfully!")
                            with st.expander("Show Logs"):
                                st.code(result.stdout)
                        else:
                            st.error("Error generating proposals.")
                            with st.expander("Show Error Logs"):
                                st.code(result.stderr + "\n" + result.stdout)
                                
                st.divider()
                # --- Review Proposals ---
                st.write("### Review Proposals")
                proposals_file = os.path.join(PROJECT_ROOT, sam3_config.get("proposal_output_dir", "data/annotations/sam3_proposals"), "sam3_proposals.json")
                
                if os.path.exists(proposals_file):
                    with open(proposals_file, "r", encoding="utf-8") as f:
                        prop_data = json.load(f)
                        
                    anns = prop_data.get("annotations", [])
                    images = prop_data.get("images", [])
                    img_map = {img["id"]: img["file_name"] for img in images}
                    
                    unreviewed = [a for a in anns if a.get("status") == "proposal"]
                    accepted = [a for a in anns if a.get("status") == "accepted"]
                    rejected = [a for a in anns if a.get("status") == "rejected"]
                    needs_edit = [a for a in anns if a.get("status") == "needs_edit"]
                    
                    st.write(f"**Total Proposals:** {len(anns)} | **Unreviewed:** {len(unreviewed)} | **Accepted:** {len(accepted)} | **Needs Edit:** {len(needs_edit)}")
                    
                    if unreviewed:
                        ann = unreviewed[0]
                        filename = img_map.get(ann["image_id"], "")
                        img_path = os.path.join(PROJECT_ROOT, paths["curated_dir"], filename)
                        
                        st.write(f"**Previewing:** {filename}")
                        st.write(f"Prompt: '{ann.get('prompt')}' | Score: {ann.get('score'):.2f}")
                        
                        # Visual preview with box
                        if os.path.exists(img_path):
                            from PIL import ImageDraw
                            try:
                                im = Image.open(img_path).convert("RGB")
                                draw = ImageDraw.Draw(im)
                                box = ann["bbox"] # [x, y, w, h]
                                draw.rectangle([box[0], box[1], box[0]+box[2], box[1]+box[3]], outline="red", width=3)
                                # Simple mask overlay if segmentation exists
                                seg = ann.get("segmentation")
                                if seg and len(seg) > 0:
                                    for poly in seg:
                                        if len(poly) >= 6:
                                            draw.polygon(poly, outline="blue")
                                st.image(im, use_container_width=True)
                            except Exception as e:
                                st.error(f"Could not render image preview: {e}")
                                
                        col1, col2, col3 = st.columns(3)
                        
                        def update_status(ann_id, new_status):
                            for a in prop_data["annotations"]:
                                if a["id"] == ann_id:
                                    a["status"] = new_status
                                    break
                            with open(proposals_file, "w", encoding="utf-8") as f:
                                json.dump(prop_data, f, indent=2)
                                
                        if col1.button("✅ Accept"):
                            update_status(ann["id"], "accepted")
                            st.rerun()
                        if col2.button("❌ Reject"):
                            update_status(ann["id"], "rejected")
                            st.rerun()
                        if col3.button("✏️ Flag for Edit"):
                            update_status(ann["id"], "needs_edit")
                            st.rerun()
                            
                    st.divider()
                    if st.button("📦 Merge Accepted Proposals"):
                        with st.spinner("Merging..."):
                            import subprocess
                            cmd = [sys.executable, "scripts/merge_sam3_proposals.py", "--proposals", proposals_file]
                            result = subprocess.run(cmd, capture_output=True, text=True)
                            if result.returncode == 0:
                                st.success("Merged successfully!")
                                invalidate_metadata_cache()
                                with st.expander("Merge Logs"):
                                    st.code(result.stdout)
                            else:
                                st.error("Merge failed.")
                                with st.expander("Error Logs"):
                                    st.code(result.stderr)
                else:
                    st.info("No proposals file found. Run generation first.")

    # 🎯 SAM 2 ANNOTATION ASSISTANT TAB
    with tab_sam2:
        sam2_tab_start = time.perf_counter()
        st.header("🎯 SAM 2 Annotation Assistant")

        from src.sam_assist import check_sam2_available, run_sam2_subprocess
        sam_assist_config = settings.get("sam_assist", {})
        sam2_avail, sam2_msg = check_sam2_available(settings)

        if not sam_assist_config.get("enabled", False):
            st.warning("SAM 2 is disabled in settings.yaml (sam_assist.enabled = false).")
        elif not sam2_avail:
            st.error(f"SAM 2 is unavailable: {sam2_msg}")
            st.info("Run `bash scripts/setup_sam2_mac.sh` to set up the SAM 2 environment.")
        else:
            st.success(f"SAM 2 is available: {sam2_msg}")

            debug_enabled = st.checkbox(
                "Show SAM 2 timing/debug",
                value=st.session_state.get("sam2_debug_enabled", False),
                key="sam2_debug_enabled",
            )

            coco_path = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("coco_master", "data/annotations/coco_master.json"))
            pool_start = time.perf_counter()
            metadata_mtime = file_mtime(paths["download_log"])
            coco_mtime = file_mtime(coco_path)
            dir_sig = directory_signature(paths["curated_dir"])
            metadata_cache_status = record_sam2_cache_probe("metadata", (paths["download_log"], metadata_mtime))
            coco_cache_status = record_sam2_cache_probe("coco", (coco_path, coco_mtime))
            pool_cache_status = record_sam2_cache_probe("image_pools", (paths["curated_dir"], paths["download_log"], coco_path, dir_sig, metadata_mtime, coco_mtime))
            pools = get_sam2_image_pools(
                paths["curated_dir"],
                paths["download_log"],
                coco_path,
                dir_sig,
                metadata_mtime,
                coco_mtime,
            )
            record_sam2_timing("image pool generation", pool_start, {
                "cache": pool_cache_status,
                "total_positive": len(pools["positive"]),
                "unannotated": len(pools["unannotated"]),
                "annotated": len(pools["annotated"]),
            })

            if not pools["positive"]:
                st.info("No curated positive images found.")
            else:
                active_filename = st.session_state.get("sam2_selected_filename")
                if active_filename not in {item["filename"] for item in pools["positive"]}:
                    default_pool = pools["unannotated"] or pools["annotated"]
                    active_filename = default_pool[0]["filename"]
                    st.session_state["sam2_selected_filename"] = active_filename

                by_filename = {item["filename"]: item for item in pools["positive"]}

                metric_a, metric_b, metric_c, metric_d = st.columns(4)
                metric_a.metric("Curated positives", len(pools["positive"]))
                metric_b.metric("Unannotated", len(pools["unannotated"]))
                metric_c.metric("Annotated", len(pools["annotated"]))
                metric_d.metric("Selected annotations", pools["counts"].get(active_filename, 0))

                st.subheader("Image pools")
                pool_a, pool_b = st.columns(2)
                with pool_a:
                    unannotated_names = [item["filename"] for item in pools["unannotated"]]
                    if unannotated_names:
                        selected_unannotated = st.selectbox("Unannotated images", unannotated_names, key="sam2_unannotated_select")
                        if st.button("Select unannotated image", key="sam2_select_unannotated"):
                            st.session_state["sam2_selected_filename"] = selected_unannotated
                            st.session_state["sam2_selected_pool"] = "unannotated"
                            st.session_state.pop("sam2_selected_ann_id", None)
                            st.session_state.pop("sam2_replace_ann_id", None)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()
                    else:
                        st.info("No unannotated positives.")
                with pool_b:
                    annotated_names = [item["filename"] for item in pools["annotated"]]
                    if annotated_names:
                        selected_annotated = st.selectbox("Annotated images", annotated_names, key="sam2_annotated_select")
                        if st.button("Select annotated image", key="sam2_select_annotated"):
                            st.session_state["sam2_selected_filename"] = selected_annotated
                            st.session_state["sam2_selected_pool"] = "annotated"
                            st.session_state.pop("sam2_selected_ann_id", None)
                            st.session_state.pop("sam2_replace_ann_id", None)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()
                    else:
                        st.info("No annotated positives yet.")

                selected_filename = st.session_state["sam2_selected_filename"]
                selected_item = by_filename[selected_filename]
                selected_path_str = selected_item["path"]

                if st.session_state.get("sam2_active_filename") != selected_filename:
                    st.session_state["sam2_active_filename"] = selected_filename
                    st.session_state["sam2_active_path"] = selected_path_str
                    st.session_state.pop("sam2_selected_ann_id", None)
                    st.session_state.pop("sam2_replace_ann_id", None)
                    clear_sam2_prompt_state()
                clear_sam2_proposal_state()

                coco_start = time.perf_counter()
                coco_data = load_coco_cache(coco_path, coco_mtime)
                record_sam2_timing("coco_master.json read", coco_start, {"cache": coco_cache_status})

                ann_lookup_start = time.perf_counter()
                existing_anns = get_coco_annotations_for_filename(coco_data, selected_filename)
                current_annotation_count = len(existing_anns)
                annotations_json = json.dumps(existing_anns, sort_keys=True)
                record_sam2_timing("existing annotation lookup", ann_lookup_start, {"count": current_annotation_count})
                matching_image_ids = get_coco_image_ids_for_filename(coco_data, selected_filename)
                canonical_image_id = matching_image_ids[0] if matching_image_ids else None

                selected_ann_id = st.session_state.get("sam2_selected_ann_id")
                if selected_ann_id not in {ann.get("id") for ann in existing_anns}:
                    st.session_state.pop("sam2_selected_ann_id", None)
                    selected_ann_id = None
                replace_ann_id = st.session_state.get("sam2_replace_ann_id")
                if replace_ann_id not in {ann.get("id") for ann in existing_anns}:
                    st.session_state.pop("sam2_replace_ann_id", None)
                    replace_ann_id = None

                result = st.session_state.get("sam2_last_result") if st.session_state.get("sam2_last_image") == selected_path_str else None
                proposals = result.get("proposals", []) if result else []
                best_prop = proposals[0] if proposals else None
                proposal_json = json.dumps(best_prop, sort_keys=True) if best_prop else ""
                last_overlay_items = []

                st.divider()
                st.subheader(f"Selected image: {selected_filename}")
                status_label = "Annotated" if current_annotation_count > 0 else "Unannotated"
                st.caption(f"{status_label} | {current_annotation_count} accepted annotation(s)")

                prompt_mode = st.radio(
                    "Prompt mode",
                    ["Click point", "Bounding box"],
                    horizontal=True,
                    key="sam2_prompt_mode_simple",
                )

                canvas_col, control_col = st.columns([2, 1])
                with canvas_col:
                    try:
                        if prompt_mode == "Click point":
                            from streamlit_image_coordinates import streamlit_image_coordinates
                            image_start = time.perf_counter()
                            selected_image_mtime = file_mtime(selected_path_str)
                            point_x = st.session_state.get("sam2_px") if "sam2_point_x" in st.session_state else None
                            point_y = st.session_state.get("sam2_py") if "sam2_point_x" in st.session_state else None
                            image_cache_status = record_sam2_cache_probe("image_display", (selected_path_str, selected_image_mtime, 640))
                            overlay_cache_status = record_sam2_cache_probe(
                                "accepted_overlay",
                                (selected_path_str, selected_image_mtime, 640, annotations_json, proposal_json, selected_ann_id or replace_ann_id),
                            )
                            click_display = render_sam2_click_display(
                                selected_path_str,
                                selected_image_mtime,
                                640,
                                annotations_json,
                                proposal_json,
                                point_x,
                                point_y,
                                selected_ann_id or replace_ann_id,
                            )
                            last_overlay_items = click_display.get("overlay_items", [])
                            record_sam2_timing("selected image load/render", image_start, {
                                "original": f"{click_display['orig_w']}x{click_display['orig_h']}",
                                "display": f"{click_display['display_w']}x{click_display['display_h']}",
                                "image_cache": image_cache_status,
                                "accepted_overlay_cache": overlay_cache_status,
                            })

                            marker_preview = st.empty()
                            if debug_enabled and (current_annotation_count > 0 or (point_x is not None and point_y is not None)):
                                marker_preview.image(
                                    click_display["image"],
                                    width="stretch",
                                    caption="Debug latency preview: accepted overlays plus current marker",
                                )

                            widget_start = time.perf_counter()
                            widget_key = f"sam2_click_{canonical_image_id or selected_filename}"
                            coords = streamlit_image_coordinates(click_display["image"], key=widget_key)
                            record_sam2_timing("image/click widget render", widget_start, {"widget_key": widget_key})

                            if coords:
                                click_event_start = time.perf_counter()
                                scale = click_display["scale"]
                                click_x = int(coords["x"] / scale)
                                click_y = int(coords["y"] / scale)
                                if st.session_state.get("sam2_px") != click_x or st.session_state.get("sam2_py") != click_y:
                                    click_state_start = time.perf_counter()
                                    st.session_state["sam2_display_x"] = int(coords["x"])
                                    st.session_state["sam2_display_y"] = int(coords["y"])
                                    st.session_state["sam2_px"] = click_x
                                    st.session_state["sam2_py"] = click_y
                                    st.session_state["sam2_point_x"] = click_x
                                    record_sam2_timing("click state update", click_state_start, {
                                        "selected_image_unchanged": st.session_state.get("sam2_active_filename") == selected_filename,
                                        "manual_rerun_called": False,
                                    })
                                    preview_start = time.perf_counter()
                                    updated_display = render_sam2_click_display(
                                        selected_path_str,
                                        selected_image_mtime,
                                        640,
                                        annotations_json,
                                        proposal_json,
                                        click_x,
                                        click_y,
                                        selected_ann_id or replace_ann_id,
                                    )
                                    if debug_enabled:
                                        marker_preview.image(
                                            updated_display["image"],
                                            width="stretch",
                                            caption="Debug latency preview: accepted overlays plus current marker",
                                        )
                                    last_overlay_items = updated_display.get("overlay_items", [])
                                    record_sam2_timing("click marker preview update", preview_start)
                                record_sam2_timing("total click event handling", click_event_start, {
                                    "manual_rerun_called": False,
                                    "widget_key": widget_key,
                                })
                            if "sam2_point_x" in st.session_state:
                                st.caption(
                                    f"Point: display ({st.session_state.get('sam2_display_x')}, {st.session_state.get('sam2_display_y')}) "
                                    f"-> original ({st.session_state.get('sam2_px')}, {st.session_state.get('sam2_py')})"
                                )
                        else:
                            image_start = time.perf_counter()
                            display = render_sam2_click_display(
                                selected_path_str,
                                file_mtime(selected_path_str),
                                640,
                                annotations_json,
                                proposal_json,
                                None,
                                None,
                                selected_ann_id or replace_ann_id,
                            )
                            last_overlay_items = display.get("overlay_items", [])
                            record_sam2_timing("selected image load/render", image_start, {
                                "original": f"{display['orig_w']}x{display['orig_h']}",
                                "display": f"{display['display_w']}x{display['display_h']}",
                            })
                            st.image(display["image"], width="stretch", caption=f"{display['orig_w']}x{display['orig_h']}")
                    except ImportError:
                        st.warning("streamlit-image-coordinates is not installed. Use bounding box mode or install the package.")

                with control_col:
                    st.subheader("Add new annotation")
                    if prompt_mode == "Click point":
                        can_run = "sam2_px" in st.session_state and "sam2_py" in st.session_state
                        if can_run:
                            st.write(f"Point: ({st.session_state['sam2_px']}, {st.session_state['sam2_py']})")
                        else:
                            st.caption("Click the image to set one point.")
                    else:
                        dims = load_sam2_base_display(selected_path_str, file_mtime(selected_path_str), 640)
                        bx1 = st.number_input("x1", min_value=0, max_value=dims["orig_w"], value=dims["orig_w"] // 4, key="sam2_bx1")
                        by1 = st.number_input("y1", min_value=0, max_value=dims["orig_h"], value=dims["orig_h"] // 4, key="sam2_by1")
                        bx2 = st.number_input("x2", min_value=0, max_value=dims["orig_w"], value=3 * dims["orig_w"] // 4, key="sam2_bx2")
                        by2 = st.number_input("y2", min_value=0, max_value=dims["orig_h"], value=3 * dims["orig_h"] // 4, key="sam2_by2")
                        can_run = True

                    run_sam2 = st.button("Run SAM 2", type="primary", disabled=not can_run, key="sam2_run_simple")
                    if st.button("Clear", key="sam2_clear_all_simple"):
                        clear_sam2_prompt_state()
                        clear_sam2_proposal_state()
                        st.rerun()

                    if replace_ann_id:
                        st.warning(f"Replace mode: annotation #{replace_ann_id}")

                if run_sam2:
                    sam_start = time.perf_counter()
                    with st.spinner("Running SAM 2..."):
                        if prompt_mode == "Click point":
                            result = run_sam2_subprocess(
                                image_path=selected_path_str,
                                prompt_type="point",
                                point_xy=(int(st.session_state.get("sam2_px", 0)), int(st.session_state.get("sam2_py", 0))),
                            )
                        else:
                            result = run_sam2_subprocess(
                                image_path=selected_path_str,
                                prompt_type="box",
                                box_xyxy=[bx1, by1, bx2, by2],
                            )
                    record_sam2_timing("SAM 2 worker runtime", sam_start, result.get("timings", {}) if isinstance(result, dict) else None)
                    if "error" in result:
                        st.error(f"SAM 2 error: {result['error']}")
                        if "traceback" in result:
                            with st.expander("Full traceback"):
                                st.code(result["traceback"])
                    else:
                        st.session_state["sam2_last_result"] = result
                        st.session_state["sam2_last_image"] = selected_path_str
                        st.session_state["sam2_overlay_preview"] = result.get("overlay_path")
                        st.rerun()

                if result:
                    st.divider()
                    st.subheader("Current SAM 2 proposal")
                    overlay_path = result.get("overlay_path")
                    if overlay_path and os.path.exists(overlay_path):
                        st.caption("Proposal is drawn in orange on the main image above.")
                    if best_prop:
                        st.json({
                            "score": best_prop.get("score"),
                            "bbox": best_prop.get("bbox"),
                            "prompt_type": best_prop.get("prompt_type"),
                            "mask_contains_prompt": best_prop.get("mask_contains_prompt"),
                        })
                        if best_prop.get("prompt_type") == "point" and best_prop.get("mask_contains_prompt") is False:
                            st.warning("Mask does not contain the clicked point. Try a different point or use box mode.")
                    else:
                        st.warning("SAM 2 returned no proposal above the configured threshold.")

                    prop_a, prop_b, prop_c = st.columns(3)
                    with prop_a:
                        if st.button("Accept as new annotation", disabled=best_prop is None, key="sam2_accept_new_simple"):
                            accept_start = time.perf_counter()
                            with st.spinner("Appending accepted annotation..."):
                                result_info = append_sam2_annotation(coco_path, paths["download_log"], best_prop, selected_filename)
                                invalidate_metadata_cache()
                                invalidate_coco_cache()
                                get_sam2_image_pools.clear()
                            record_sam2_timing("accept runtime", accept_start, {
                                "annotation_id": result_info["annotation"]["id"],
                                "count": result_info["count"],
                            })
                            st.session_state["sam2_selected_filename"] = selected_filename
                            st.session_state["sam2_selected_pool"] = "annotated"
                            st.session_state["sam2_last_accepted_ann_id"] = result_info["annotation"]["id"]
                            st.session_state.pop("sam2_replace_ann_id", None)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()
                    with prop_b:
                        if st.button("Confirm Replace", disabled=best_prop is None or not replace_ann_id, key="sam2_confirm_replace_simple"):
                            replace_start = time.perf_counter()
                            with st.spinner(f"Replacing annotation #{replace_ann_id}..."):
                                result_info = replace_coco_annotation(coco_path, paths["download_log"], int(replace_ann_id), best_prop, selected_filename)
                                invalidate_metadata_cache()
                                invalidate_coco_cache()
                                get_sam2_image_pools.clear()
                            record_sam2_timing("replace runtime", replace_start, {
                                "old_annotation_id": replace_ann_id,
                                "new_annotation_id": result_info["annotation"]["id"],
                                "count": result_info["count"],
                            })
                            st.session_state["sam2_selected_filename"] = selected_filename
                            st.session_state["sam2_selected_pool"] = "annotated" if result_info["count"] > 0 else "unannotated"
                            st.session_state.pop("sam2_replace_ann_id", None)
                            st.session_state.pop("sam2_selected_ann_id", None)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()
                    with prop_c:
                        if st.button("Reject / Clear proposal", key="sam2_reject_proposal_simple"):
                            clear_sam2_proposal_state()
                            st.rerun()

                st.divider()
                st.subheader("Existing annotations")
                if current_annotation_count == 0:
                    st.info("No accepted annotations for this image.")
                else:
                    ann_rows = [{
                        "ann_id": ann.get("id"),
                        "category_id": ann.get("category_id"),
                        "bbox": format_bbox(ann.get("bbox")),
                        "source": ann.get("source", "manual"),
                        "annotation_type": describe_annotation_type(ann),
                        "created_at": ann.get("created_at", ""),
                    } for ann in existing_anns]
                    st.dataframe(pd.DataFrame(ann_rows), use_container_width=True, hide_index=True)

                    ann_ids = [int(ann["id"]) for ann in existing_anns if ann.get("id") is not None]
                    selected_ann = st.selectbox("Selected annotation", ann_ids, key="sam2_selected_ann_picker")
                    st.session_state["sam2_selected_ann_id"] = selected_ann
                    selected_ann_data = next((ann for ann in existing_anns if int(ann.get("id")) == int(selected_ann)), None)
                    if selected_ann_data:
                        st.json({
                            "ann_id": selected_ann_data.get("id"),
                            "category_id": selected_ann_data.get("category_id"),
                            "bbox": selected_ann_data.get("bbox"),
                            "source": selected_ann_data.get("source", "manual"),
                            "annotation_type": describe_annotation_type(selected_ann_data),
                            "created_at": selected_ann_data.get("created_at", ""),
                        })

                    ann_a, ann_b = st.columns(2)
                    with ann_a:
                        if st.button("Delete selected annotation", key="sam2_delete_selected_simple"):
                            delete_start = time.perf_counter()
                            with st.spinner(f"Deleting annotation #{selected_ann}..."):
                                result_info = delete_coco_annotation(coco_path, paths["download_log"], selected_filename, int(selected_ann))
                                invalidate_metadata_cache()
                                invalidate_coco_cache()
                                get_sam2_image_pools.clear()
                            record_sam2_timing("delete runtime", delete_start, {
                                "annotation_id": selected_ann,
                                "removed": result_info["removed"],
                                "count": result_info["count"],
                            })
                            st.session_state["sam2_selected_filename"] = selected_filename
                            st.session_state["sam2_selected_pool"] = "annotated" if result_info["count"] > 0 else "unannotated"
                            st.session_state.pop("sam2_selected_ann_id", None)
                            if st.session_state.get("sam2_replace_ann_id") == selected_ann:
                                st.session_state.pop("sam2_replace_ann_id", None)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()
                    with ann_b:
                        if st.button("Replace selected annotation", key="sam2_start_replace_simple"):
                            st.session_state["sam2_replace_ann_id"] = int(selected_ann)
                            st.session_state["sam2_selected_ann_id"] = int(selected_ann)
                            clear_sam2_prompt_state()
                            clear_sam2_proposal_state()
                            st.rerun()

                with st.expander("Visual overlay debug", expanded=True):
                    st.write({
                        "selected_filename": selected_filename,
                        "selected_canonical_image_id": canonical_image_id,
                        "all_matching_coco_image_ids": matching_image_ids,
                        "accepted_annotations_found": current_annotation_count,
                        "accepted_annotation_ids": [ann.get("id") for ann in existing_anns],
                        "accepted_bboxes": {str(ann.get("id")): ann.get("bbox") for ann in existing_anns},
                        "overlay_render_list": last_overlay_items,
                        "current_proposal_bbox": best_prop.get("bbox") if best_prop else None,
                        "current_point": [st.session_state.get("sam2_px"), st.session_state.get("sam2_py")],
                    })

                record_sam2_timing("full SAM 2 tab render", sam2_tab_start, {
                    "metadata_cache": metadata_cache_status,
                    "coco_cache": coco_cache_status,
                    "image_pool_cache": pool_cache_status,
                    "manual_rerun_after_click": False,
                })

                if debug_enabled:
                    with st.expander("SAM 2 timing/debug", expanded=True):
                        st.write({
                            "selected_filename": selected_filename,
                            "selected_path": selected_path_str,
                            "selected_pool": st.session_state.get("sam2_selected_pool"),
                            "selected_annotation_count_from_coco": current_annotation_count,
                            "matching_coco_image_ids": matching_image_ids,
                            "overlay_render_list": last_overlay_items,
                            "selected_annotation_id": st.session_state.get("sam2_selected_ann_id"),
                            "replace_annotation_id": st.session_state.get("sam2_replace_ann_id"),
                            "display_coords": [st.session_state.get("sam2_display_x"), st.session_state.get("sam2_display_y")],
                            "original_coords": [st.session_state.get("sam2_px"), st.session_state.get("sam2_py")],
                            "overlay_preview": st.session_state.get("sam2_overlay_preview"),
                            "cache_probe_status": st.session_state.get("sam2_cache_probe_status", {}),
                            "manual_rerun_after_click": False,
                        })
                        timings_df = pd.DataFrame(st.session_state.get("sam2_perf", []))
                        if not timings_df.empty:
                            st.dataframe(timings_df, use_container_width=True, hide_index=True)
                        if st.button("Clear timing log", key="sam2_clear_perf"):
                            st.session_state["sam2_perf"] = []
                            st.rerun()

        # Video support TODO
        st.divider()
        with st.expander("📹 Video Support (Planned)", expanded=False):
            st.write("""
            **TODO — Future video annotation support:**
            - Video frame prompt with SAM2VideoPredictor
            - Propagate mask through video frames
            - Produce object_id across frames
            - Use for temporal consolidation dataset

            This will use `SAM2VideoPredictor` from the official repo.
            Not implemented yet — image annotation first.
            """)


if __name__ == "__main__":
    main()
