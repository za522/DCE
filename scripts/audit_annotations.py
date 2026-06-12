#!/usr/bin/env python3
"""
CLI: Audit annotations for quality and consistency.

Checks:
- Positive images have annotations (unless label_status == "needs_label")
- Negative/hard_negative images have 0 annotations
- Bounding boxes are within image bounds
- Bounding boxes are not too small (configurable min_area)
- Category IDs are valid
"""

import argparse
import json
import os
import sys
from collections import defaultdict

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.coco import load_coco
from src.metadata import load_all


def main():
    parser = argparse.ArgumentParser(description="Audit annotations")
    parser.add_argument("--master-json", default="data/annotations/coco_master.json", help="Path to master COCO JSON")
    parser.add_argument("--log-path", default="data/metadata/download_log.jsonl", help="Path to metadata log")
    parser.add_argument("--min-box-area", type=int, default=100, help="Minimum acceptable box area (in pixels)")
    parser.add_argument("--output-json", default="data/metadata/annotation_audit.json", help="Path to output audit report")
    args = parser.parse_args()

    if not os.path.exists(args.log_path):
        print(f"Error: Metadata log not found at {args.log_path}")
        sys.exit(1)
        
    records_by_filename = {}
    for r in load_all(args.log_path):
        records_by_filename[r["filename"]] = r

    if not os.path.exists(args.master_json):
        print(f"Error: COCO master file not found at {args.master_json}")
        sys.exit(1)
        
    coco_dict = load_coco(args.master_json)
    
    images_by_id = {img["id"]: img for img in coco_dict.get("images", [])}
    valid_category_ids = {category.get("id") for category in coco_dict.get("categories", [])}
    anns_by_img_id = defaultdict(list)
    for ann in coco_dict.get("annotations", []):
        anns_by_img_id[ann["image_id"]].append(ann)
        
    audit_report = {
        "summary": {
            "total_images_in_coco": len(images_by_id),
            "total_annotations": len(coco_dict.get("annotations", [])),
            "errors": 0,
            "warnings": 0
        },
        "errors": [],
        "warnings": []
    }
    
    def log_error(msg, img_file=None):
        audit_report["summary"]["errors"] += 1
        entry = {"message": msg}
        if img_file:
            entry["filename"] = img_file
        audit_report["errors"].append(entry)
        print(f"[ERROR] {img_file or ''}: {msg}")
        
    def log_warning(msg, img_file=None):
        audit_report["summary"]["warnings"] += 1
        entry = {"message": msg}
        if img_file:
            entry["filename"] = img_file
        audit_report["warnings"].append(entry)
        print(f"[WARN]  {img_file or ''}: {msg}")

    print("Starting annotation audit...\n")
    
    # 1. Check images in COCO vs Metadata
    for img_id, img in images_by_id.items():
        filename = img["file_name"]
        record = records_by_filename.get(filename)
        
        if not record:
            log_error("Image in COCO is missing from metadata log", filename)
            continue
            
        category = record.get("image_category", record.get("category", "unknown"))
        label_status = record.get("label_status", "unlabelled")
        anns = anns_by_img_id.get(img_id, [])
        
        # Check positive images
        if category == "positive":
            if len(anns) == 0 and label_status != "needs_label":
                log_error("Positive image has NO annotations but is not marked 'needs_label'", filename)
        # Check negative / hard_negative images
        elif category in ("negative", "hard_negative"):
            if len(anns) > 0:
                log_error(f"{category.title()} image has {len(anns)} annotations (should be 0)", filename)
                
        # Check annotations for this image
        img_w = img.get("width", 0)
        img_h = img.get("height", 0)
        
        for ann in anns:
            cat_id = ann.get("category_id")
            if cat_id not in valid_category_ids:
                log_error(f"Annotation {ann.get('id')} has invalid category_id {cat_id} (not present in COCO categories)", filename)
                
            bbox = ann.get("bbox")
            if not bbox or len(bbox) != 4:
                log_error(f"Annotation {ann.get('id')} has invalid bbox format", filename)
                continue
                
            x, y, w, h = bbox
            area = w * h
            
            # Check OOB
            if x < 0 or y < 0 or (x + w) > img_w or (y + h) > img_h:
                log_warning(f"Annotation {ann.get('id')} bounding box goes out of bounds", filename)
                
            # Check tiny
            if area < args.min_box_area:
                log_warning(f"Annotation {ann.get('id')} bounding box area is tiny ({area}px < {args.min_box_area}px)", filename)
                
    # Save report
    os.makedirs(os.path.dirname(args.output_json), exist_ok=True)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=2)
        
    print("\nAudit Complete.")
    print(f"Errors: {audit_report['summary']['errors']}")
    print(f"Warnings: {audit_report['summary']['warnings']}")
    print(f"Report saved to {args.output_json}")
    
    if audit_report['summary']['errors'] > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()
