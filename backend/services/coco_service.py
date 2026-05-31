from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from src.coco import create_coco_skeleton, save_coco
from src.sam_assist import proposal_to_coco_annotation

from .image_service import resolve_curated_image
from .metadata_service import sync_from_annotation_count
from .project import configured_path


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
    data.setdefault("categories", [{"id": 1, "name": "vape", "supercategory": "litter"}])
    return data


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
    return [ann for ann in coco_data.get("annotations", []) if ann.get("image_id") in ids]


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


def append_annotation(filename: str, proposal: dict[str, Any]) -> dict[str, Any]:
    image_path = resolve_curated_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    backup = backup_coco_master()
    coco_data = load_coco_master()
    image_id = canonicalize_image(coco_data, filename, width, height)
    ann = proposal_to_coco_annotation({**proposal, "image_filename": filename}, image_id, 1)
    ann["category_id"] = 1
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
    return {"removed": 1, "count": count, "filename": filename, "backup_path": backup}


def replace_annotation(annotation_id: int, filename: str, proposal: dict[str, Any]) -> dict[str, Any]:
    backup = backup_coco_master()
    image_path = resolve_curated_image(filename)
    with Image.open(image_path) as img:
        width, height = img.size
    coco_data = load_coco_master()
    image_id = canonicalize_image(coco_data, filename, width, height)
    before = len(coco_data["annotations"])
    coco_data["annotations"] = [ann for ann in coco_data.get("annotations", []) if int(ann.get("id", -1)) != annotation_id]
    removed = before - len(coco_data["annotations"])
    ann = proposal_to_coco_annotation({**proposal, "image_filename": filename}, image_id, 1)
    ann["category_id"] = 1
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
