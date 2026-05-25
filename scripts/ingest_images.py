#!/usr/bin/env python3
"""
CLI: Ingest images robustly into the dataset pipeline.

This script replaces the old multi-step raw -> clean -> deduplicate workflow.
It processes images directly from an external folder:
  1. Validates image integrity.
  2. Checks minimum resolution.
  3. Computes MD5 and pHash.
  4. Checks for exact and perceptual duplicates against the metadata log.
  5. Optionally resizes.
  6. Copies directly to data/images/review/.
  7. Registers the image in data/metadata/download_log.jsonl.
"""

import argparse
import logging
import os
import shutil
import sys
from pathlib import Path

import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import json
from src.metadata import append_record, create_record, load_all
from src.cleaner import validate_image, check_resolution, resize_image
from src.deduplicator import compute_md5, compute_phash, is_duplicate, check_duplicate

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def load_settings(settings_path: str) -> dict:
    with open(settings_path, "r") as f:
        return yaml.safe_load(f)


def find_images(source_dir: str, recursive: bool = False) -> list[Path]:
    """Find all image files in a directory."""
    source = Path(source_dir)
    if not source.exists():
        logger.error(f"Source directory does not exist: {source_dir}")
        return []

    if recursive:
        files = [
            f for f in source.rglob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        ]
    else:
        files = [
            f for f in source.iterdir()
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        ]

    return sorted(files)


def generate_filename(original_name: str, prefix: str, index: int) -> str:
    """Generate a deterministic filename for an ingested image."""
    ext = Path(original_name).suffix.lower()
    if ext not in IMAGE_EXTENSIONS:
        ext = ".jpg"
    return f"{prefix}_{index:04d}{ext}"


def ingest_images(
    source_dir: str,
    review_dir: str,
    log_path: str,
    category: str,
    source_type: str = "web",
    query: str = "",
    prefix: str = "",
    recursive: bool = False,
    min_resolution: tuple[int, int] = (150, 150),
    target_size: int = 640,
    do_resize: bool = True,
    hash_threshold: int = 8,
    preserve_original: bool = True,
    originals_dir: str = "data/images/originals",
    return_details: bool = False,
) -> dict[str, int] | tuple[dict[str, int], list[dict]]:
    
    files = find_images(source_dir, recursive=recursive)
    if not files:
        logger.warning(f"No images found in {source_dir}")
        if return_details:
            return {}, []
        return {}

    os.makedirs(review_dir, exist_ok=True)
    if preserve_original:
        os.makedirs(originals_dir, exist_ok=True)

    if not prefix:
        if query:
            from src.scraper import slugify
            prefix = f"manual_{slugify(query)}"
        else:
            prefix = f"manual_{Path(source_dir).name}"

    if not query:
        query = f"manual ingest from {Path(source_dir).name}"

    stats = {
        "found": len(files),
        "ingested": 0,
        "corrupt": 0,
        "too_small": 0,
        "exact_duplicates": 0,
        "near_duplicates": 0,
        "source_url_duplicates": 0,
        "filename_collisions": 0,
        "weak_signal_duplicates": 0,
    }
    
    duplicate_details = []

    logger.info(f"Found {len(files)} images in {source_dir}")
    
    # Load URL mappings from staging if available
    url_mapping = {}
    map_file = Path(source_dir) / "url_mapping.json"
    if not map_file.exists():
        map_file = Path(source_dir).parent / "url_mapping.json"
    if map_file.exists():
        try:
            with open(map_file, "r", encoding="utf-8") as f:
                url_mapping = json.load(f)
            logger.info(f"Loaded url_mapping.json with {len(url_mapping)} records.")
        except Exception as e:
            logger.warning(f"Failed to load url mapping from {map_file}: {e}")

    # Load existing hashes to check for duplicates
    existing_records = load_all(log_path)

    for idx, filepath in enumerate(files):
        source_path = str(filepath)
        filename = generate_filename(filepath.name, prefix, idx)
        dest = os.path.join(review_dir, filename)

        # 1. Validate
        if not validate_image(source_path):
            logger.debug(f"  Skip (corrupt): {filepath.name}")
            stats["corrupt"] += 1
            continue

        # 2. Check resolution
        if not check_resolution(source_path, min_resolution):
            logger.debug(f"  Skip (too small): {filepath.name}")
            stats["too_small"] += 1
            continue

        # Resolve original URL and query
        mapping = url_mapping.get(filepath.name, {})
        original_url = mapping.get("source_url", f"file://{filepath.resolve()}")
        actual_query = mapping.get("query", query)

        # 3. Filename collision check
        collision_rec = None
        for r in existing_records:
            if r.get("filename") == filename:
                collision_rec = r
                break
                
        if collision_rec:
            logger.debug(f"  Skip (filename collision): {filepath.name} -> {filename}")
            stats["filename_collisions"] += 1
            duplicate_details.append({
                "candidate_path": source_path,
                "candidate_url": original_url,
                "matched_filename": filename,
                "matched_stage": collision_rec.get("curation_stage", "unknown"),
                "duplicate_reason": "filename_collision",
                "matched_image_id": collision_rec.get("image_id", ""),
                "is_warning_only": False,
            })
            continue

        # 4. Detailed Duplicate & Near-Duplicate Check
        skip_rec, skip_reason, warnings = check_duplicate(
            source_path,
            original_url,
            existing_records,
            hash_threshold=hash_threshold
        )

        if skip_rec:
            logger.debug(f"  Skip ({skip_reason} duplicate): {filepath.name}")
            matched_stage = skip_rec.get("curation_stage", "unknown")
            matched_filename = skip_rec.get("filename", "")
            matched_image_id = skip_rec.get("image_id", "")
            
            # Map reason to stats keys
            if skip_reason == "source_url":
                stats["source_url_duplicates"] += 1
            elif skip_reason == "md5":
                stats["exact_duplicates"] += 1
            elif skip_reason == "phash":
                stats["near_duplicates"] += 1
                
            duplicate_details.append({
                "candidate_path": source_path,
                "candidate_url": original_url,
                "matched_filename": matched_filename,
                "matched_stage": matched_stage,
                "duplicate_reason": skip_reason,
                "matched_image_id": matched_image_id,
                "is_warning_only": False,
            })
            continue

        # Log warning-only matches (weak signal, borderline phash) but do NOT skip
        for warn_rec, warn_reason in warnings:
            logger.debug(f"  Warning ({warn_reason}): {filepath.name} matches {warn_rec.get('filename')}")
            if "weak_signal" in warn_reason:
                stats["weak_signal_duplicates"] += 1
                
            duplicate_details.append({
                "candidate_path": source_path,
                "candidate_url": original_url,
                "matched_filename": warn_rec.get("filename", ""),
                "matched_stage": warn_rec.get("curation_stage", "unknown"),
                "duplicate_reason": warn_reason,
                "matched_image_id": warn_rec.get("image_id", ""),
                "is_warning_only": True,
            })

        # 5. Copy to review and original
        shutil.copy2(source_path, dest)
        if preserve_original:
            orig_dest = os.path.join(originals_dir, filename)
            shutil.copy2(source_path, orig_dest)

        # 6. Resize review copy in place
        if do_resize:
            resize_image(dest, target_size)

        # Resolve size and dimensions for metadata registry
        file_size = os.path.getsize(dest)
        width, height = None, None
        try:
            from PIL import Image as PILImage
            with PILImage.open(dest) as img:
                width, height = img.size
        except Exception:
            pass

        # 7. Metadata
        md5_val = compute_md5(dest)
        phash_val = compute_phash(dest)

        record = create_record(
            filename=filename,
            query=actual_query,
            source_url=original_url,
            local_path=os.path.relpath(dest, PROJECT_ROOT),
            category=category,
            image_category=category,
            source_type=source_type,
            curation_stage="review",
            md5_hash=md5_val,
            phash=phash_val,
            width=width,
            height=height,
            file_size_bytes=file_size,
        )
        append_record(log_path, record)
        
        # Add record to running list so we catch duplicates WITHIN the current ingest batch
        existing_records.append(record)

        stats["ingested"] += 1
        logger.debug(f"  ✓ {filepath.name} → {filename}")

    logger.info(f"\nIngest complete: {stats}")
    if return_details:
        return stats, duplicate_details
    return stats


def main():
    parser = argparse.ArgumentParser(description="Robustly ingest images into the dataset pipeline")
    parser.add_argument("source_dir", help="Directory containing images to ingest")
    parser.add_argument(
        "--category",
        required=True,
        choices=["positive", "negative", "hard_negative"],
        help="Category for the ingested images",
    )
    parser.add_argument(
        "--source-type",
        default="web",
        choices=["web", "ground_capture", "drone_capture", "robot_capture", "synthetic"],
        help="Source type for metadata (default: web)",
    )
    parser.add_argument("--query", default="", help="Descriptive tag for provenance tracking")
    parser.add_argument("--prefix", default="", help="Filename prefix (auto-generated if not set)")
    parser.add_argument("--recursive", "-r", action="store_true", help="Recursively search subdirectories")
    parser.add_argument("--settings", default="config/settings.yaml", help="Settings YAML file")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
    )

    settings = load_settings(args.settings)
    paths = settings.get("paths", {})
    
    # We now ingest straight to review_dir
    review_dir = paths.get("review_dir", "data/images/review")
    originals_dir = paths.get("originals_dir", "data/images/originals")
    log_path = paths.get("download_log", "data/metadata/download_log.jsonl")
    
    ingest_settings = settings.get("ingest", {})
    preserve_original = ingest_settings.get("preserve_original", True)

    ingest_images(
        source_dir=args.source_dir,
        review_dir=review_dir,
        log_path=log_path,
        category=args.category,
        source_type=args.source_type,
        query=args.query,
        prefix=args.prefix,
        recursive=args.recursive,
        min_resolution=settings.get("min_resolution", [150, 150]),
        target_size=settings.get("target_size", 640),
        do_resize=True,
        hash_threshold=settings.get("hash_threshold", 8),
        preserve_original=preserve_original,
        originals_dir=originals_dir,
    )


if __name__ == "__main__":
    main()
