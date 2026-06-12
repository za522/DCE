"""
coco.py — COCO format handling, validation, and YOLO conversion.

The UAVape dataset uses COCO JSON as the master annotation format.
YOLO label files (.txt) are treated as an export artifact.
"""

import json
import os
from typing import Any


def create_coco_skeleton() -> dict[str, Any]:
    """Create a baseline COCO dictionary."""
    return {
        "info": {
            "description": "UAVape Disposable Vape Detection Dataset",
            "version": "1.0",
            "year": 2026,
            "contributor": "UAVape Pipeline"
        },
        "licenses": [],
        "images": [],
        "annotations": [],
        "categories": [
            {
                "id": 1,
                "name": "vape",
                "supercategory": "litter",
                "color": "#19e17a"
            },
            {
                "id": 2,
                "name": "lighter",
                "supercategory": "litter",
                "color": "#f59e0b"
            }
        ]
    }


def load_coco(filepath: str) -> dict[str, Any]:
    """Load a COCO JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_coco(coco_dict: dict[str, Any], filepath: str) -> None:
    """Save a COCO dictionary to a JSON file."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(coco_dict, f, indent=2, ensure_ascii=False)


def validate_coco(coco_dict: dict[str, Any]) -> list[str]:
    """
    Validate COCO structure and internal references.
    Returns a list of warning/error messages. Empty list = valid.
    """
    warnings = []
    
    if "images" not in coco_dict:
        warnings.append("Missing 'images' array.")
        return warnings
    if "annotations" not in coco_dict:
        warnings.append("Missing 'annotations' array.")
        return warnings
        
    image_ids = set()
    for img in coco_dict["images"]:
        if "id" not in img:
            warnings.append(f"Image missing id: {img.get('file_name', 'unknown')}")
            continue
        if img["id"] in image_ids:
            warnings.append(f"Duplicate image ID: {img['id']}")
        image_ids.add(img["id"])
        
        if "width" not in img or "height" not in img:
            warnings.append(f"Image {img['id']} missing width/height.")
            
    ann_ids = set()
    valid_category_ids = {category.get("id") for category in coco_dict.get("categories", [])}
    for ann in coco_dict["annotations"]:
        if "id" not in ann:
            warnings.append("Annotation missing id.")
            continue
        if ann["id"] in ann_ids:
            warnings.append(f"Duplicate annotation ID: {ann['id']}")
        ann_ids.add(ann["id"])
        
        if "image_id" not in ann:
            warnings.append(f"Annotation {ann['id']} missing image_id.")
        elif ann["image_id"] not in image_ids:
            warnings.append(f"Annotation {ann['id']} references unknown image_id {ann['image_id']}.")
            
        if "category_id" not in ann:
            warnings.append(f"Annotation {ann['id']} missing category_id.")
        elif ann["category_id"] not in valid_category_ids:
            warnings.append(f"Annotation {ann['id']} has invalid category_id {ann['category_id']} (not present in categories).")
            
        if "bbox" not in ann or len(ann["bbox"]) != 4:
            warnings.append(f"Annotation {ann['id']} has invalid/missing bbox.")
            
    return warnings


def merge_coco(master_coco: dict[str, Any], new_coco: dict[str, Any]) -> dict[str, Any]:
    """
    Merge a new COCO dict into the master COCO dict.
    Updates existing images/annotations if IDs match, otherwise appends.
    """
    # Build fast lookup for master
    master_images = {img["id"]: img for img in master_coco["images"]}
    master_anns = {ann["id"]: ann for ann in master_coco.get("annotations", [])}
    
    # Track which image_ids from the new COCO were updated
    updated_image_ids = set()
    
    # Merge images
    for img in new_coco.get("images", []):
        img_id = img["id"]
        master_images[img_id] = img
        updated_image_ids.add(img_id)
        
    # Remove old annotations for any image that we are updating
    # (assuming the new_coco provides the complete set of annotations for those images)
    new_master_anns = {
        ann_id: ann for ann_id, ann in master_anns.items() 
        if ann.get("image_id") not in updated_image_ids
    }
    
    # Add new annotations
    for ann in new_coco.get("annotations", []):
        new_master_anns[ann["id"]] = ann
        
    # Rebuild master
    master_coco["images"] = list(master_images.values())
    master_coco["annotations"] = list(new_master_anns.values())
    
    return master_coco


def coco_to_yolo(coco_dict: dict[str, Any]) -> dict[str, list[str]]:
    """
    Convert COCO annotations to YOLO format mapping.
    Maps COCO category_id 1 -> YOLO class_id 0 and category_id 2 -> YOLO class_id 1.
    
    Returns:
        dict mapping image file_name -> list of YOLO label strings.
        (e.g., {"image.jpg": ["0 0.5 0.5 0.2 0.2"]})
    """
    # Map image_id -> (width, height, file_name)
    images = {}
    yolo_labels = {}
    
    for img in coco_dict.get("images", []):
        images[img["id"]] = {
            "width": img["width"],
            "height": img["height"],
            "file_name": img["file_name"]
        }
        # Initialize every image with an empty list of labels
        yolo_labels[img["file_name"]] = []
        
    for ann in coco_dict.get("annotations", []):
        img_id = ann.get("image_id")
        if img_id not in images:
            continue
            
        img_info = images[img_id]
        img_w = img_info["width"]
        img_h = img_info["height"]
        
        # COCO bbox: [x_min, y_min, width, height]
        bbox = ann.get("bbox")
        if not bbox or len(bbox) != 4:
            continue
            
        x_min, y_min, w, h = bbox
        
        # Convert to YOLO (center_x, center_y, width, height) normalized
        center_x = (x_min + (w / 2.0)) / img_w
        center_y = (y_min + (h / 2.0)) / img_h
        norm_w = w / img_w
        norm_h = h / img_h
        
        # Clamp between 0 and 1
        center_x = max(0.0, min(1.0, center_x))
        center_y = max(0.0, min(1.0, center_y))
        norm_w = max(0.0, min(1.0, norm_w))
        norm_h = max(0.0, min(1.0, norm_h))
        
        # COCO category 1 maps to YOLO class 0
        cat_id = ann.get("category_id", 1)
        yolo_class = 0 if cat_id == 1 else (cat_id - 1)
        
        yolo_str = f"{yolo_class} {center_x:.6f} {center_y:.6f} {norm_w:.6f} {norm_h:.6f}"
        yolo_labels[img_info["file_name"]].append(yolo_str)
        
    return yolo_labels
