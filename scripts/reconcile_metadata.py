#!/usr/bin/env python3
"""
CLI: Reconcile download_log.jsonl against actual files on disk.

Identifies missing local_paths, removes duplicate pointers, registers orphans,
and writes cleaned metadata back to the download log safely.
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime, timezone
import yaml
from collections import defaultdict

PROJECT_ROOT = "/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset"
sys.path.insert(0, PROJECT_ROOT)

from src.metadata import load_all, create_record

def load_settings():
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def score_record(record):
    """
    Score duplicate records to keep the most useful one.
    Priority: curation_stage > label_status > metadata completeness > recency
    """
    stage_scores = {"curated": 4, "review": 3, "raw": 2, "rejected": 1}
    stage_score = stage_scores.get(record.get("curation_stage"), 0)
    
    label_status = record.get("label_status", "unlabelled")
    label_score = 2 if label_status not in ["unlabelled", "needs_label"] else (1 if label_status == "needs_label" else 0)
    
    metadata_count = len([k for k, v in record.items() if v])
    
    ts_str = record.get("timestamp_added", "")
    ts_val = 0.0
    if ts_str:
        try:
            ts_val = datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp()
        except Exception:
            pass
            
    return (stage_score, label_score, metadata_count, ts_val)

def main():
    settings = load_settings()
    paths = settings.get("paths", {})
    
    metadata_dir = os.path.join(PROJECT_ROOT, paths.get("metadata_dir", "data/metadata"))
    os.makedirs(metadata_dir, exist_ok=True)
    
    log_path = os.path.join(PROJECT_ROOT, paths.get("download_log", "data/metadata/download_log.jsonl"))
    backup_path = os.path.join(metadata_dir, "download_log.backup_before_reconcile.jsonl")
    missing_archived_path = os.path.join(metadata_dir, "archived_missing_records.jsonl")
    dup_archived_path = os.path.join(metadata_dir, "archived_duplicate_records.jsonl")
    report_path = os.path.join(metadata_dir, "reconciliation_report.json")
    
    stages = {
        "review": os.path.join(PROJECT_ROOT, paths.get("review_dir", "data/images/review")),
        "curated": os.path.join(PROJECT_ROOT, paths.get("curated_dir", "data/images/curated")),
        "rejected": os.path.join(PROJECT_ROOT, paths.get("rejected_dir", "data/images/rejected")),
        "originals": os.path.join(PROJECT_ROOT, paths.get("originals_dir", "data/images/originals")),
        "raw": os.path.join(PROJECT_ROOT, paths.get("raw_dir", "data/images/raw")),
    }
    
    # 1. Backup
    if os.path.exists(log_path):
        shutil.copy2(log_path, backup_path)
        print(f"Backed up log to: {backup_path}")
    else:
        print("No download log found to reconcile.")
        return
        
    records = load_all(log_path)
    print(f"Loaded {len(records)} metadata records.")
    
    # 2. Enumerate actual files on disk
    found_files = {}
    for stage_name, stage_dir in stages.items():
        if os.path.exists(stage_dir):
            for entry in Path(stage_dir).iterdir():
                if entry.is_file() and entry.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}:
                    found_files[str(entry.resolve())] = stage_name
                    
    print(f"Found {len(found_files)} image files on disk.")
    
    # 3. Process existing records
    missing_records = []
    path_to_records = defaultdict(list)
    
    for r in records:
        lp = r.get("local_path")
        if lp:
            full_lp = os.path.join(PROJECT_ROOT, lp)
            if os.path.exists(full_lp):
                path_to_records[str(Path(full_lp).resolve())].append(r)
            else:
                missing_records.append(r)
        else:
            missing_records.append(r)
            
    valid_records = []
    duplicate_records = []
    
    # 4. Resolve duplicates
    for full_path, recs in path_to_records.items():
        if len(recs) == 1:
            valid_records.append(recs[0])
        else:
            sorted_recs = sorted(recs, key=score_record, reverse=True)
            valid_records.append(sorted_recs[0])
            duplicate_records.extend(sorted_recs[1:])
            
    # 5. Handle Orphans
    record_paths_resolved = set(path_to_records.keys())
    orphans = []
    for fpath, stage_name in found_files.items():
        if fpath not in record_paths_resolved:
            orphans.append((fpath, stage_name))
            
    print(f"Registering {len(orphans)} orphan files...")
    for fpath, stage_name in orphans:
        rel_path = os.path.relpath(fpath, PROJECT_ROOT)
        filename = os.path.basename(fpath)
        new_rec = create_record(
            filename=filename,
            query="",
            source_url="",
            local_path=rel_path,
            category="unknown",
            image_category="unknown",
            source_type="unknown",
            curation_stage=stage_name,
        )
        new_rec["label_status"] = "unlabelled"
        new_rec["record_status"] = "orphan_registered"
        valid_records.append(new_rec)
        
    # 6. Write out archives and new log
    with open(missing_archived_path, "w", encoding="utf-8") as f:
        for r in missing_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            
    with open(dup_archived_path, "w", encoding="utf-8") as f:
        for r in duplicate_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            
    temp_log = log_path + ".tmp"
    with open(temp_log, "w", encoding="utf-8") as f:
        for r in valid_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(temp_log, log_path)
    
    # 7. Generate Report
    stage_counts = defaultdict(int)
    category_counts = defaultdict(int)
    for r in valid_records:
        stage_counts[r.get("curation_stage", "unknown")] += 1
        category_counts[r.get("image_category", "unknown")] += 1
        
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "records_before": len(records),
        "records_after": len(valid_records),
        "missing_records_archived": len(missing_records),
        "duplicate_pointer_records_archived": len(duplicate_records),
        "orphan_files_registered": len(orphans),
        "files_on_disk": len(found_files),
        "valid_metadata_records_after_cleanup": len(valid_records),
        "records_by_curation_stage": dict(stage_counts),
        "records_by_image_category": dict(category_counts),
    }
    
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        
    print("\nReconciliation complete! Summary:")
    print(json.dumps(report, indent=2))
    print(f"\nMissing records archived to: {missing_archived_path}")
    print(f"Duplicate pointers archived to: {dup_archived_path}")

if __name__ == "__main__":
    main()
