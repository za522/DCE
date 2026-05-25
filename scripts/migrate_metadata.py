#!/usr/bin/env python3
"""
Migrate metadata to new schema with >35 fields.
Ensures existing records have all new fields populated with defaults,
and keeps existing image locations/status exactly as-is.
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.metadata import load_all, create_record

def main():
    log_path = "data/metadata/download_log.jsonl"
    if not os.path.exists(log_path):
        print(f"No metadata found at {log_path}")
        return

    records = load_all(log_path)
    print(f"Loaded {len(records)} existing records.")
    
    migrated_records = []
    for r in records:
        # Create a new record using the old values, leveraging create_record's defaults for new fields
        migrated = create_record(
            filename=r["filename"],
            query=r.get("query", ""),
            source_url=r.get("source_url", ""),
            local_path=r.get("local_path", ""),
            category=r.get("category", "unknown"),
            source_type=r.get("source_type", "web"),
            curation_stage=r.get("curation_stage", "raw"),
            label_status=r.get("label_status", "unlabelled"),
            split=r.get("split"),
            environment=r.get("environment"),
            viewpoint=r.get("viewpoint"),
            occlusion=r.get("occlusion"),
            lighting=r.get("lighting"),
            capture_device=r.get("capture_device"),
            notes=r.get("notes"),
            image_id=r.get("image_id"),
        )
        
        # Override fields with original timestamp
        if "timestamp" in r:
            migrated["timestamp"] = r["timestamp"]
            
        # Copy over any fields that were already manually set (if any)
        for field in ["image_category", "object_class", "capture_type", "annotation_type", "has_vape", "num_vapes", "surface", "condition", "scale_band", "height_band", "background_clutter", "motion_blur", "group_id", "synthetic_method", "video_id", "frame_number", "frame_timestamp_ms"]:
            if field in r and r[field] is not None:
                migrated[field] = r[field]
                
        migrated_records.append(migrated)
        
    # Write back atomically
    tmp_path = log_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for r in migrated_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            
    os.replace(tmp_path, log_path)
    print(f"Successfully migrated {len(migrated_records)} records to new schema.")

if __name__ == "__main__":
    main()
