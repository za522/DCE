from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from typing import Any
import re

from PIL import Image

from src.coco import create_coco_skeleton, save_coco
from src.sam_assist import proposal_to_coco_annotation

from .image_service import resolve_curated_image
from .metadata_service import sync_from_annotation_count
from .project import configured_path

DEFAULT_CATEGORY_COLORS = [
    "#19e17a",
    "#f59e0b",
    "#3b82f6",
    "#db2777",
    "#8b5cf6",
    "#14b8a6",
    "#ef4444",
    "#84cc16",
]
DEFAULT_COCO_CATEGORIES = [
    {"id": 1, "name": "vape", "supercategory": "litter", "color": DEFAULT_CATEGORY_COLORS[0]},
    {"id": 2, "name": "lighter", "supercategory": "litter", "color": DEFAULT_CATEGORY_COLORS[1]},
]
DEFAULT_CATEGORY_NAME = "vape"


def coco_path() -> Path:
    return configured_path("coco_master", "data/annotations/coco_master.json")


def load_coco_master() -> dict[str, Any]:
    path = coco_path()
    if not path.exists() or path.stat().st_size == 0:
        return create_coco_skeleton()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("images", [])
    data.setdefault("annotations", [])
    data["categories"] = normalise_categories(data.get("categories", []))
    return data


def normalise_category_name(category_name: str | None) -> str:
    normalised = re.sub(r"[^a-z0-9]+", "_", (category_name or DEFAULT_CATEGORY_NAME).strip().lower()).strip("_")
    if not normalised:
        raise ValueError("Annotation class name cannot be empty")
    return normalised


def normalise_categories(categories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    categories_by_id = {int(category.get("id", -1)): dict(category) for category in categories}
    for category in DEFAULT_COCO_CATEGORIES:
        categories_by_id.setdefault(category["id"], dict(category))
    ordered = []
    for index, category_id in enumerate(sorted(key for key in categories_by_id if key >= 0)):
        category = categories_by_id[category_id]
        category["id"] = int(category.get("id", category_id))
        category["name"] = normalise_category_name(category.get("name"))
        category.setdefault("supercategory", "litter")
        category.setdefault("color", DEFAULT_CATEGORY_COLORS[index % len(DEFAULT_CATEGORY_COLORS)])
        ordered.append(category)
    return ordered


def annotation_categories(coco_data: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    data = coco_data or load_coco_master()
    return normalise_categories(data.get("categories", []))


def category_id_for_name(category_name: str | None, coco_data: dict[str, Any] | None = None) -> int:
    normalised = normalise_category_name(category_name)
    categories = annotation_categories(coco_data)
    category_name_to_id = {category["name"]: category["id"] for category in categories}
    if normalised not in category_name_to_id:
        raise ValueError(f"Unsupported annotation class: {category_name}")
    return category_name_to_id[normalised]


def category_name_for_id(category_id: int | None, coco_data: dict[str, Any] | None = None) -> str:
    for category in annotation_categories(coco_data):
        if category["id"] == category_id:
            return category["name"]
    return DEFAULT_CATEGORY_NAME


def category_for_id(category_id: int | None, coco_data: dict[str, Any] | None = None) -> dict[str, Any]:
    for category in annotation_categories(coco_data):
        if category["id"] == category_id:
            return category
    return annotation_categories(coco_data)[0]


def add_annotation_category(category_name: str) -> dict[str, Any]:
    normalised = normalise_category_name(category_name)
    backup = backup_coco_master()
    coco_data = load_coco_master()
    categories = annotation_categories(coco_data)
    existing = next((category for category in categories if category["name"] == normalised), None)
    if existing:
        coco_data["categories"] = categories
        save_coco_master(coco_data)
        return {"category": existing, "created": False, "backup_path": backup}
    next_id = max([int(category.get("id", 0)) for category in categories], default=0) + 1
    category = {
        "id": next_id,
        "name": normalised,
        "supercategory": "litter",
        "color": DEFAULT_CATEGORY_COLORS[(next_id - 1) % len(DEFAULT_CATEGORY_COLORS)],
    }
    coco_data["categories"] = normalise_categories([*categories, category])
    save_coco_master(coco_data)
    return {"category": category, "created": True, "backup_path": backup}


def save_coco_master(coco_data: dict[str, Any]) -> None:
    save_coco(coco_data, str(coco_path()))


def backup_coco_master() -> str | None:
    path = coco_path()
    if not path.exists():
        return None
    backup = path.with_name(path.name + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    shutil.copy2(path, backup)
    return str(backup)


def image_ids_for_filename(coco_data: dict[str, Any], filename: str) -> list[int]:
    return [im.get("id") for im in coco_data.get("images", []) if im.get("file_name") == filename]


def annotations_for_filename(coco_data: dict[str, Any], filename: str) -> list[dict[str, Any]]:
    ids = set(image_ids_for_filename(coco_data, filename))
    annotations = [ann for ann in coco_data.get("annotations", []) if ann.get("image_id") in ids]
    for ann in annotations:
        category = category_for_id(ann.get("category_id"), coco_data)
        ann.setdefault("category_name", category["name"])
        ann.setdefault("category_color", category.get("color"))
    return annotations


def annotation_types_for_filename(coco_data: dict[str, Any], filename: str) -> list[str]:
    types: list[str] = []
    for ann in annotations_for_filename(coco_data, filename):
        if ann.get("bbox") and "bbox" not in types:
            types.append("bbox")
        if ann.get("segmentation") and "segmentation" not in types:
            types.append("segmentation")
    return types


def canonicalize_image(coco_data: dict[str, Any], filename: str, width: int, height: int) -> int:
    matches = [im for im in coco_data["images"] if im.get("file_name") == filename]
    if not matches:
        next_id = max([int(im.get("id", -1)) for im in coco_data["images"]], default=-1) + 1
        coco_data["images"].append({
            "id": next_id,
            "file_name": filename,
            "width": width,
            "height": height,
        })
        return next_id

    canonical = matches[0]
    canonical_id = int(canonical["id"])
    canonical["width"] = canonical.get("width") or width
    canonical["height"] = canonical.get("height") or height

    duplicate_ids = {int(im["id"]) for im in matches[1:] if int(im.get("id")) != canonical_id}
    if duplicate_ids:
        for ann in coco_data.get("annotations", []):
            if int(ann.get("image_id", -1)) in duplicate_ids:
                ann["image_id"] = canonical_id
        coco_data["images"] = [
            im for im in coco_data["images"]
            if im.get("file_name") != filename or int(im.get("id")) == canonical_id
        ]
    return canonical_id


def split_images_by_annotation() -> dict[str, Any]:
    from .image_service import get_curated_positive_images

    coco_data = load_coco_master()
    counts: dict[str, int] = {}
    filename_by_id = {im.get("id"): im.get("file_name") for im in coco_data.get("images", [])}
    for ann in coco_data.get("annotations", []):
        filename = filename_by_id.get(ann.get("image_id"))
        if filename:
            counts[filename] = counts.get(filename, 0) + 1

    all_items = []
    annotated = []
    unannotated = []
    for item in get_curated_positive_images():
        count = counts.get(item["filename"], 0)
        enriched = {**item, "annotation_count": count}
        all_items.append(enriched)
        if count > 0:
            annotated.append(enriched)
        else:
            unannotated.append(enriched)

    return {
        "all": all_items,
        "annotated": annotated,
        "unannotated": unannotated,
        "counts": counts,
        "coco_annotation_count": len(coco_data.get("annotations", [])),
    }


def append_annotation(filename: str, proposal: dict[str, Any], category_name: str | None = None) -> dict[str, Any]:
    image_path = resolve_curated_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_id = canonicalize_image(coco_data, filename, width, height)
    category_id = category_id_for_name(category_name or proposal.get("category_name") or proposal.get("class_name"), coco_data)
    ann = proposal_to_coco_annotation({**proposal, "image_filename": filename}, image_id, category_id)
    ann["category_id"] = category_id
    category = category_for_id(category_id, coco_data)
    ann["category_name"] = category["name"]
    ann["category_color"] = category.get("color")
    ann["status"] = "approved"
    ann["source"] = proposal.get("source", ann.get("source", "sam2"))
    if proposal.get("ai_proposal_id"):
        ann["ai_proposal_id"] = proposal["ai_proposal_id"]
    if proposal.get("grounding_prompt"):
        ann["grounding_prompt"] = proposal["grounding_prompt"]
    if proposal.get("prompt_source"):
        ann["prompt_source"] = proposal["prompt_source"]
    ann["created_at"] = datetime.now(timezone.utc).isoformat()
    existing_ids = {int(a.get("id", -1)) for a in coco_data.get("annotations", [])}
    while int(ann["id"]) in existing_ids:
        ann["id"] = int(ann["id"]) + 1
    coco_data["annotations"].append(ann)
    save_coco_master(coco_data)
    count = len(annotations_for_filename(coco_data, filename))
    sync_from_annotation_count(filename, count, annotation_types_for_filename(coco_data, filename))
    return {"annotation": ann, "count": count, "backup_path": backup}


def delete_annotation(annotation_id: int) -> dict[str, Any]:
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_by_id = {im.get("id"): im for im in coco_data.get("images", [])}
    target = next((ann for ann in coco_data.get("annotations", []) if int(ann.get("id", -1)) == annotation_id), None)
    if not target:
        return {"removed": 0, "count": None, "backup_path": backup}
    filename = image_by_id.get(target.get("image_id"), {}).get("file_name")
    coco_data["annotations"] = [ann for ann in coco_data.get("annotations", []) if int(ann.get("id", -1)) != annotation_id]
    save_coco_master(coco_data)
    count = len(annotations_for_filename(coco_data, filename)) if filename else None
    if filename:
        sync_from_annotation_count(filename, count or 0, annotation_types_for_filename(coco_data, filename))
    return {"removed": 1, "count": count, "filename": filename, "deleted_annotation": target, "backup_path": backup}


def _clamp_bbox(bbox: list[float], width: int, height: int) -> list[int]:
    if len(bbox) != 4:
        raise ValueError("bbox must contain [x, y, width, height]")
    x, y, w, h = [float(value) for value in bbox]
    next_w = max(1.0, min(w, float(width)))
    next_h = max(1.0, min(h, float(height)))
    next_x = max(0.0, min(x, float(width) - next_w))
    next_y = max(0.0, min(y, float(height) - next_h))
    return [round(next_x), round(next_y), round(next_w), round(next_h)]


def _transform_segmentation_to_bbox(
    segmentation: list[list[float]],
    old_bbox: list[float],
    new_bbox: list[int],
    width: int,
    height: int,
) -> list[list[int]]:
    if not segmentation or len(old_bbox) != 4:
        return segmentation
    old_x, old_y, old_w, old_h = [float(value) for value in old_bbox]
    new_x, new_y, new_w, new_h = [float(value) for value in new_bbox]
    if old_w <= 0 or old_h <= 0:
        return segmentation
    transformed: list[list[int]] = []
    for poly in segmentation:
        next_poly: list[int] = []
        for index in range(0, len(poly) - 1, 2):
            rel_x = (float(poly[index]) - old_x) / old_w
            rel_y = (float(poly[index + 1]) - old_y) / old_h
            next_poly.append(round(max(0.0, min(new_x + (rel_x * new_w), float(width)))))
            next_poly.append(round(max(0.0, min(new_y + (rel_y * new_h), float(height)))))
        if len(next_poly) >= 6:
            transformed.append(next_poly)
    return transformed


def update_annotation_geometry(annotation_id: int, bbox: list[float], segmentation: list[list[float]] | None = None) -> dict[str, Any]:
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_by_id = {im.get("id"): im for im in coco_data.get("images", [])}
    target = next((ann for ann in coco_data.get("annotations", []) if int(ann.get("id", -1)) == annotation_id), None)
    if not target:
        return {"updated": 0, "count": None, "backup_path": backup}
    image_record = image_by_id.get(target.get("image_id"), {})
    filename = image_record.get("file_name")
    width = int(image_record.get("width") or 1)
    height = int(image_record.get("height") or 1)
    old_bbox = list(target.get("bbox") or [])
    new_bbox = _clamp_bbox(bbox, width, height)
    target["bbox"] = new_bbox
    if segmentation is not None:
        target["segmentation"] = segmentation
    elif target.get("segmentation"):
        target["segmentation"] = _transform_segmentation_to_bbox(
            target.get("segmentation") or [],
            old_bbox,
            new_bbox,
            width,
            height,
        )
    target["area"] = int(new_bbox[2] * new_bbox[3])
    target["geometry_edit_source"] = "manual_bbox_handles"
    target["geometry_edited_at"] = datetime.now(timezone.utc).isoformat()
    save_coco_master(coco_data)
    count = len(annotations_for_filename(coco_data, filename)) if filename else None
    if filename:
        sync_from_annotation_count(filename, count or 0, annotation_types_for_filename(coco_data, filename))
    return {
        "updated": 1,
        "annotation": target,
        "count": count,
        "filename": filename,
        "old_bbox": old_bbox,
        "backup_path": backup,
    }


def remove_annotations_for_filename(filename: str) -> dict[str, Any]:
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_ids = set(image_ids_for_filename(coco_data, filename))
    before = len(coco_data.get("annotations", []))
    coco_data["annotations"] = [ann for ann in coco_data.get("annotations", []) if ann.get("image_id") not in image_ids]
    removed = before - len(coco_data["annotations"])
    save_coco_master(coco_data)
    sync_from_annotation_count(filename, 0, [])
    return {"removed": removed, "filename": filename, "backup_path": backup}


def remove_image_and_annotations_for_filename(filename: str) -> dict[str, Any]:
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_ids = set(image_ids_for_filename(coco_data, filename))
    before_annotations = len(coco_data.get("annotations", []))
    before_images = len(coco_data.get("images", []))
    removed_annotations = [
        ann for ann in coco_data.get("annotations", [])
        if ann.get("image_id") in image_ids
    ]
    removed_images = [
        image for image in coco_data.get("images", [])
        if image.get("file_name") == filename
    ]
    coco_data["annotations"] = [
        ann for ann in coco_data.get("annotations", [])
        if ann.get("image_id") not in image_ids
    ]
    coco_data["images"] = [
        image for image in coco_data.get("images", [])
        if image.get("file_name") != filename
    ]
    save_coco_master(coco_data)
    sync_from_annotation_count(filename, 0, [])
    return {
        "filename": filename,
        "images_removed": before_images - len(coco_data["images"]),
        "annotations_removed": before_annotations - len(coco_data["annotations"]),
        "removed_images": removed_images,
        "removed_annotations": removed_annotations,
        "backup_path": backup,
    }


def replace_annotation(annotation_id: int, filename: str, proposal: dict[str, Any], category_name: str | None = None) -> dict[str, Any]:
    backup = backup_coco_master()
    image_path = resolve_curated_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    coco_data = load_coco_master()
    image_id = canonicalize_image(coco_data, filename, width, height)
    before = len(coco_data["annotations"])
    coco_data["annotations"] = [ann for ann in coco_data.get("annotations", []) if int(ann.get("id", -1)) != annotation_id]
    removed = before - len(coco_data["annotations"])
    category_id = category_id_for_name(category_name or proposal.get("category_name") or proposal.get("class_name"), coco_data)
    ann = proposal_to_coco_annotation({**proposal, "image_filename": filename}, image_id, category_id)
    ann["category_id"] = category_id
    category = category_for_id(category_id, coco_data)
    ann["category_name"] = category["name"]
    ann["category_color"] = category.get("color")
    ann["status"] = "approved"
    ann["source"] = proposal.get("source", ann.get("source", "sam2"))
    if proposal.get("ai_proposal_id"):
        ann["ai_proposal_id"] = proposal["ai_proposal_id"]
    if proposal.get("grounding_prompt"):
        ann["grounding_prompt"] = proposal["grounding_prompt"]
    if proposal.get("prompt_source"):
        ann["prompt_source"] = proposal["prompt_source"]
    ann["replaces_annotation_id"] = annotation_id
    ann["created_at"] = datetime.now(timezone.utc).isoformat()
    existing_ids = {int(a.get("id", -1)) for a in coco_data.get("annotations", [])}
    while int(ann["id"]) in existing_ids:
        ann["id"] = int(ann["id"]) + 1
    coco_data["annotations"].append(ann)
    save_coco_master(coco_data)
    count = len(annotations_for_filename(coco_data, filename))
    sync_from_annotation_count(filename, count, annotation_types_for_filename(coco_data, filename))
    return {"removed": removed, "annotation": ann, "count": count, "backup_path": backup}
