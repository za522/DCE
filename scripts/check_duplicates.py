#!/usr/bin/env python3
"""
check_duplicates.py — Scans all dataset stages using the metadata registry,
reports exact and near-duplicates, and outputs a CSV audit report.
"""

import os
import sys
import csv
import yaml
import imagehash

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.metadata import load_all

def load_settings():
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)

def main():
    print("🔎 Starting comprehensive dataset duplicate audit...")
    
    settings = load_settings()
    paths = settings.get("paths", {})
    hash_threshold = settings.get("hash_threshold", 8)
    
    download_log = os.path.join(PROJECT_ROOT, paths.get("download_log", "data/metadata/download_log.jsonl"))
    report_csv = os.path.join(PROJECT_ROOT, paths.get("metadata_dir", "data/metadata"), "duplicate_report.csv")
    
    records = load_all(download_log)
    print(f"Loaded {len(records)} metadata records from {download_log} for audit.")
    
    duplicates = []
    
    # Pre-parse phashes to save time
    parsed_phashes = {}
    for idx, r in enumerate(records):
        phash_str = r.get("phash")
        if phash_str:
            try:
                parsed_phashes[idx] = imagehash.hex_to_hash(phash_str)
            except Exception:
                pass

    # Double loop for O(N^2) comparison - fast enough for N ~ 1000
    n = len(records)
    for i in range(n):
        rec_i = records[i]
        filename_i = rec_i.get("filename")
        if not filename_i:
            continue
            
        url_i = rec_i.get("source_url")
        md5_i = rec_i.get("md5_hash")
        ph_i = parsed_phashes.get(i)
        w_i = rec_i.get("width")
        h_i = rec_i.get("height")
        sz_i = rec_i.get("file_size_bytes")
        stage_i = rec_i.get("curation_stage", "unknown")
        
        for j in range(i + 1, n):
            rec_j = records[j]
            filename_j = rec_j.get("filename")
            if not filename_j:
                continue
                
            url_j = rec_j.get("source_url")
            md5_j = rec_j.get("md5_hash")
            ph_j = parsed_phashes.get(j)
            w_j = rec_j.get("width")
            h_j = rec_j.get("height")
            sz_j = rec_j.get("file_size_bytes")
            stage_j = rec_j.get("curation_stage", "unknown")
            
            reasons = []
            details = []
            
            # 1. Filename collision
            if filename_i == filename_j:
                reasons.append("filename_collision")
                details.append("Identical filename registered multiple times")
                
            # 2. Source URL match (ignore local file://)
            if url_i and url_j and not url_i.startswith("file://") and not url_j.startswith("file://"):
                if url_i.strip() == url_j.strip():
                    reasons.append("source_url")
                    details.append(f"Identical source URL: {url_i}")
                    
            # 3. MD5 exact match
            if md5_i and md5_j and md5_i == md5_j:
                reasons.append("md5")
                details.append(f"Identical MD5: {md5_i}")
                
            # 4. pHash Perceptual match
            is_skip = False
            if ph_i and ph_j:
                dist = ph_i - ph_j
                if dist <= hash_threshold:
                    reasons.append("phash")
                    details.append(f"Near-duplicate pHash (distance={dist} <= threshold={hash_threshold})")
                    is_skip = True
                elif hash_threshold < dist <= hash_threshold + 4:
                    reasons.append("borderline_phash")
                    details.append(f"Borderline near-duplicate pHash (distance={dist})")
                    
            # 5. Weak-signal match (exact width/height + size within 5%)
            if w_i and h_i and w_j and h_j and sz_i and sz_j:
                if w_i == w_j and h_i == h_j:
                    size_diff = abs(sz_i - sz_j)
                    if size_diff / sz_j <= 0.05:
                        reasons.append("weak_signal")
                        details.append(f"Matching size & dimensions ({w_i}x{h_i}, size diff={size_diff} bytes)")
            
            if reasons:
                # Decide if this pair would be automatically skipped
                # Automatics: source_url, md5, phash <= threshold, or filename collision.
                # Weak-signal-only and borderline pHash matches remain report-only warnings.
                auto_skip = (
                    "source_url" in reasons
                    or "md5" in reasons
                    or "phash" in reasons
                    or "filename_collision" in reasons
                )
                
                duplicates.append({
                    "image_a_filename": filename_i,
                    "image_a_stage": stage_i,
                    "image_a_id": rec_i.get("image_id"),
                    "image_b_filename": filename_j,
                    "image_b_stage": stage_j,
                    "image_b_id": rec_j.get("image_id"),
                    "duplicate_reasons": ",".join(reasons),
                    "is_automatic_skip": "TRUE" if auto_skip else "FALSE",
                    "details": "; ".join(details)
                })

    # Write duplicate report CSV
    os.makedirs(os.path.dirname(report_csv), exist_ok=True)
    with open(report_csv, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "image_a_filename", "image_a_stage", "image_a_id",
            "image_b_filename", "image_b_stage", "image_b_id",
            "duplicate_reasons", "is_automatic_skip", "details"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for d in duplicates:
            writer.writerow(d)
            
    # Print summary
    auto_skips = sum(1 for d in duplicates if d["is_automatic_skip"] == "TRUE")
    warn_only = len(duplicates) - auto_skips
    
    print("\n" + "="*50)
    print("Dataset Duplicate Audit Summary:")
    print(f"  Total duplicate pairs identified:  {len(duplicates)}")
    print(f"  Automatic duplicate skip matches:  {auto_skips}")
    print(f"  Weak-signal / borderline matches:  {warn_only}")
    print(f"  Audit report written to:           {report_csv}")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()
