#!/usr/bin/env python3
import os
import sys
import json
import shutil
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.metadata import update_image_metadata

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--proposals", type=str, default="data/annotations/sam3_proposals/sam3_proposals.json")
    args = parser.parse_args()
    
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)
        
    proposals_path = os.path.join(PROJECT_ROOT, args.proposals)
    if not os.path.exists(proposals_path):
        print(f"Error: Proposals file not found: {proposals_path}")
        sys.exit(1)
        
    master_path = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("coco_master", "data/annotations/coco_master.json"))
    
    with open(proposals_path, "r", encoding="utf-8") as f:
        prop_data = json.load(f)
        
    # Count accepted
    accepted_anns = [a for a in prop_data.get("annotations", []) if a.get("status") == "accepted"]
    if not accepted_anns:
        print("No accepted proposals found. Nothing to merge.")
        sys.exit(0)
        
    print(f"Found {len(accepted_anns)} accepted proposals to merge.")
    
    # Backup master
    if os.path.exists(master_path):
        backup_path = master_path + ".backup"
        shutil.copy2(master_path, backup_path)
        print(f"Backed up coco_master.json to {backup_path}")
        with open(master_path, "r", encoding="utf-8") as f:
            master_data = json.load(f)
    else:
        print("Creating new coco_master.json...")
        master_data = {
            "info": {"description": "UAVape Master Dataset"},
            "images": [],
            "annotations": [],
            "categories": [{"id": 0, "name": "vape", "supercategory": "object"}]
        }
        
    master_img_map = {img["file_name"]: img for img in master_data["images"]}
    master_ann_ids = {ann["id"] for ann in master_data["annotations"]}
    
    prop_img_map = {img["id"]: img for img in prop_data["images"]}
    
    merged_count = 0
    img_vape_counts = {}
    
    for ann in accepted_anns:
        # Strip proposal tags from ann
        ann_to_merge = dict(ann)
        ann_to_merge.pop("status", None)
        # Keep source="sam3"
        
        # Ensure ID doesn't collide
        while ann_to_merge["id"] in master_ann_ids:
            ann_to_merge["id"] += 1
        
        # Check image
        prop_img = prop_img_map.get(ann["image_id"])
        if not prop_img:
            continue
            
        filename = prop_img["file_name"]
        
        if filename not in master_img_map:
            # Need to map to a new image ID in master
            new_img_id = len(master_data["images"]) + 1
            new_img = dict(prop_img)
            new_img["id"] = new_img_id
            master_data["images"].append(new_img)
            master_img_map[filename] = new_img
            
        master_img_id = master_img_map[filename]["id"]
        ann_to_merge["image_id"] = master_img_id
        
        master_data["annotations"].append(ann_to_merge)
        master_ann_ids.add(ann_to_merge["id"])
        merged_count += 1
        
        # Track counts for metadata update
        img_vape_counts[filename] = img_vape_counts.get(filename, 0) + 1
        
    # Write back
    with open(master_path, "w", encoding="utf-8") as f:
        json.dump(master_data, f, indent=2)
        
    # Update metadata
    log_path = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("download_log", "data/metadata/download_log.jsonl"))
    print("Updating metadata log...")
    for filename, count in img_vape_counts.items():
        updates = {
            "label_status": "labelled",
            "annotation_type": "mask", # SAM3 provides masks
            "num_vapes": count,
            "has_vape": True
        }
        update_image_metadata(filename, log_path, updates)
        
    print(f"Successfully merged {merged_count} annotations into coco_master.json")
    print(f"Updated metadata for {len(img_vape_counts)} images.")

if __name__ == "__main__":
    main()
