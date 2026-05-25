#!/usr/bin/env python3
"""
backfill_image_hashes.py — Scans review/, curated/, rejected/, and originals/,
computes md5, pHash, width, height, and file size, and updates download_log.jsonl in batch.
Also registers any orphaned files on disk.
"""

import os
import sys
import yaml
from pathlib import Path
from PIL import Image

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.metadata import load_all, update_records_batch, create_record, append_record
from src.deduplicator import compute_md5, compute_phash

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

def load_settings():
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)

def main():
    print("🚀 Starting image metadata and hash backfilling...")
    
    settings = load_settings()
    paths = settings.get("paths", {})
    
    download_log = os.path.join(PROJECT_ROOT, paths.get("download_log", "data/metadata/download_log.jsonl"))
    
    stages = {
        "review": os.path.join(PROJECT_ROOT, paths.get("review_dir", "data/images/review")),
        "curated": os.path.join(PROJECT_ROOT, paths.get("curated_dir", "data/images/curated")),
        "rejected": os.path.join(PROJECT_ROOT, paths.get("rejected_dir", "data/images/rejected")),
        "originals": os.path.join(PROJECT_ROOT, paths.get("originals_dir", "data/images/originals")),
    }
    
    # 1. Load existing records
    records = load_all(download_log)
    records_by_filename = {r["filename"]: r for r in records if "filename" in r}
    
    print(f"Loaded {len(records)} existing metadata records from {download_log}.")
    
    # 2. Scan all stage directories for files
    found_files = {} # filename -> (filepath, stage)
    for stage, stage_dir in stages.items():
        if not os.path.exists(stage_dir):
            continue
        for entry in Path(stage_dir).iterdir():
            if entry.is_file() and entry.suffix.lower() in IMAGE_EXTENSIONS:
                # Prefer originals (which are un-resized) if multiple copies exist.
                # Otherwise, review/curated/rejected.
                filename = entry.name
                if filename not in found_files or stage == "originals":
                    found_files[filename] = (entry, stage)

    print(f"Found {len(found_files)} image files on disk across all stages.")
    
    updates_by_id = {}
    orphans_added = 0
    records_updated = 0
    records_already_complete = 0
    errors = 0
    
    # 3. Process all found files
    for filename, (filepath, stage) in found_files.items():
        record = records_by_filename.get(filename)
        
        # Check if record is already fully populated
        if (record and 
            record.get("md5_hash") and 
            record.get("phash") and 
            record.get("width") and 
            record.get("height") and 
            record.get("file_size_bytes")):
            records_already_complete += 1
            continue
            
        # Compute hashes and dimensions
        try:
            md5_val = compute_md5(str(filepath))
            phash_val = compute_phash(str(filepath))
            
            # File size and dimensions
            file_size = os.path.getsize(filepath)
            with Image.open(filepath) as img:
                width, height = img.size
                
            if not record:
                # Orphaned file! Register it
                # Guess category from filename or staging (or default to positive)
                category = "positive"
                if "negative" in filename:
                    category = "negative"
                if "hard_negative" in filename:
                    category = "hard_negative"
                    
                new_record = create_record(
                    filename=filename,
                    query="backfilled_orphan",
                    source_url=f"file://{filepath.resolve()}",
                    local_path=os.path.relpath(filepath, PROJECT_ROOT),
                    category=category,
                    image_category=category,
                    curation_stage=stage,
                    md5_hash=md5_val,
                    phash=phash_val,
                    width=width,
                    height=height,
                    file_size_bytes=file_size,
                )
                append_record(download_log, new_record)
                orphans_added += 1
                print(f"  [ORPHAN REGISTERED] Registered {filename} in {stage}")
            else:
                # Update existing record
                updates = {
                    "md5_hash": md5_val,
                    "phash": phash_val,
                    "width": width,
                    "height": height,
                    "file_size_bytes": file_size,
                }
                # Also ensure curation stage matches disk location if it was out of sync
                if record.get("curation_stage") != stage:
                    updates["curation_stage"] = stage
                    updates["local_path"] = os.path.relpath(filepath, PROJECT_ROOT)
                    
                updates_by_id[record["image_id"]] = updates
                records_updated += 1
                
        except Exception as e:
            print(f"  [ERROR] Failed to process {filename}: {e}")
            errors += 1
            
    # 4. Write updates in batch
    if updates_by_id:
        success = update_records_batch(download_log, updates_by_id)
        if not success:
            print("[ERROR] Batch metadata update failed!")
            
    print("\n" + "="*50)
    print("Backfill image hashes run summary:")
    print(f"  Records already complete:   {records_already_complete}")
    print(f"  Records successfully updated: {records_updated}")
    print(f"  Orphaned files registered:    {orphans_added}")
    print(f"  Processing errors encountered: {errors}")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()
