import os
import sys
import json
import shutil
import time
from datetime import datetime, timezone
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.sam_assist import run_sam2_subprocess, proposal_to_coco_annotation
from src.metadata import update_record

def main():
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        settings = yaml.safe_load(f)

    # 1. Find a curated image
    curated_dir = os.path.join(PROJECT_ROOT, "data/images/curated")
    if not os.path.exists(curated_dir):
        print("Curated dir not found.")
        sys.exit(1)

    images = [f for f in sorted(os.listdir(curated_dir)) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    if not images:
        print("No images found.")
        sys.exit(1)

    img_filename = images[0]
    img_path = os.path.join(curated_dir, img_filename)

    print(f"1. Testing with image: {img_filename}")

    # 2. Run SAM 2 (mimicking UI)
    print("2. Running SAM 2 subprocess (box prompt)...")
    from PIL import Image
    im = Image.open(img_path)
    w, h = im.size
    box = [w//4, h//4, 3*w//4, 3*h//4]
    
    result = run_sam2_subprocess(img_path, prompt_type="box", box_xyxy=box)
    print("Subprocess result:", result)
    if "error" in result:
        print(f"SAM 2 Error: {result['error']}")
        sys.exit(1)

    proposals = result.get("proposals", [])
    if not proposals:
        print("No proposals found, using a mock proposal for pipeline testing.")
        prop = {
            "source": "sam2",
            "backend": "sam2",
            "prompt_type": "box",
            "image_filename": img_filename,
            "image_width": w,
            "image_height": h,
            "bbox": [100.0, 100.0, 50.0, 50.0],
            "segmentation": [[[100.0, 100.0, 150.0, 100.0, 150.0, 150.0, 100.0, 150.0]]],
            "score": 0.99
        }
    else:
        prop = proposals[0]
        print(f"   Generated {len(proposals)} proposals. Using top proposal score: {prop.get('score')}")

    # 3. Accept (mimicking UI)
    print("3. Simulating Accept...")
    coco_path = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("coco_master", "data/annotations/coco_master.json"))
    
    if os.path.exists(coco_path):
        backup_path = coco_path + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(coco_path, backup_path)
        print(f"   Created backup: {os.path.basename(backup_path)}")

    coco_data = None
    if os.path.exists(coco_path):
        try:
            with open(coco_path, "r") as f:
                coco_data = json.load(f)
        except Exception:
            pass

    if not coco_data:
        coco_data = {
            "info": {"description": "UAVape COCO Dataset", "version": "1.0"},
            "images": [],
            "annotations": [],
            "categories": [{"id": 0, "name": "vape", "supercategory": "object"}]
        }

    # Find or create image entry
    existing_img = next((im for im in coco_data["images"] if im["file_name"] == img_filename), None)
    if existing_img:
        img_id = existing_img["id"]
    else:
        img_id = max([im["id"] for im in coco_data["images"]], default=-1) + 1
        coco_data["images"].append({
            "id": img_id,
            "file_name": img_filename,
            "width": prop.get("image_width", 0),
            "height": prop.get("image_height", 0),
        })

    ann = proposal_to_coco_annotation(prop, img_id, 0)
    coco_data["annotations"].append(ann)

    os.makedirs(os.path.dirname(coco_path), exist_ok=True)
    with open(coco_path, "w") as f:
        json.dump(coco_data, f, indent=2)

    print(f"4. No crash occurred. Annotation {ann['id']} merged.")

    # Update metadata
    download_log = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("download_log", "data/metadata/download_log.jsonl"))
    
    # Minimal get_record mock since _curate_web_ui get_record is cached there
    from src.metadata import load_all
    records = load_all(download_log)
    record = next((r for r in records if r.get("filename") == img_filename), None)

    if record and "image_id" in record:
        new_count = record.get("num_vapes", 0) + 1
        existing_types = record.get("annotation_type", [])
        if isinstance(existing_types, str):
            existing_types = [existing_types] if existing_types != "unknown" else []
        if "segmentation" not in existing_types:
            existing_types.append("segmentation")
        if "bbox" not in existing_types:
            existing_types.append("bbox")

        updates = {
            "num_vapes": new_count,
            "label_status": "labelled",
            "has_vape": True,
            "annotation_type": existing_types
        }
        update_record(download_log, record["image_id"], updates)
        
        # Verify
        updated_records = load_all(download_log)
        updated_record = next((r for r in updated_records if r.get("filename") == img_filename), None)
        print("6. Metadata verified:")
        print(f"   num_vapes: {updated_record.get('num_vapes')} (was {record.get('num_vapes', 0)})")
        print(f"   label_status: {updated_record.get('label_status')}")
        print(f"   has_vape: {updated_record.get('has_vape')}")
        print(f"   annotation_type: {updated_record.get('annotation_type')}")
    else:
        print("   Warning: Image not found in metadata log.")

if __name__ == "__main__":
    main()
