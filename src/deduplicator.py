"""
deduplicator.py — Exact (MD5) and Perceptual-hash-based near-duplicate detection.

Designed for both ingest-time immediate checking and batch deduplication.
"""

import hashlib
import logging
import os
from pathlib import Path

import imagehash
from PIL import Image

from src.metadata import load_all, update_record, find_record

logger = logging.getLogger(__name__)


def compute_md5(image_path: str) -> str | None:
    """Compute MD5 hash for exact file matching."""
    try:
        hash_md5 = hashlib.md5()
        with open(image_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        logger.warning(f"  Cannot compute MD5 for {image_path}: {e}")
        return None


def compute_phash(image_path: str) -> str | None:
    """Compute perceptual hash (pHash) for near-duplicate matching as a hex string."""
    try:
        with Image.open(image_path) as img:
            return str(imagehash.phash(img))
    except Exception as e:
        logger.warning(f"  Cannot compute pHash for {image_path}: {e}")
        return None


def is_duplicate(
    target_phash: str | None,
    existing_phashes: list[str],
    hash_threshold: int = 8
) -> bool:
    """
    Check if a given perceptual hash is a near-duplicate of any in existing_phashes.
    Returns True if a duplicate is found.
    """
    if target_phash is None:
        return False
        
    try:
        t_hash = imagehash.hex_to_hash(target_phash)
    except Exception:
        return False

    for eph in existing_phashes:
        if not eph:
            continue
        try:
            e_hash = imagehash.hex_to_hash(eph)
            if t_hash - e_hash <= hash_threshold:
                return True
        except Exception:
            continue
            
    return False


def deduplicate_images(
    source_dir: str,
    log_path: str,
    hash_threshold: int = 8,
) -> dict[str, int]:
    """
    Legacy batch deduplication.
    Remove near-duplicate images from source_dir using perceptual hashing.
    """
    source_path = Path(source_dir)
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

    files = sorted([
        f for f in source_path.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ])

    logger.info(f"Deduplicating {len(files)} images in {source_dir} (threshold={hash_threshold})")

    stats = {"kept": 0, "removed": 0, "errors": 0}

    # Compute all hashes
    hashes: list[tuple[Path, imagehash.ImageHash]] = []
    for filepath in files:
        ph_str = compute_phash(str(filepath))
        if ph_str is not None:
            try:
                hashes.append((filepath, imagehash.hex_to_hash(ph_str)))
            except Exception:
                stats["errors"] += 1
        else:
            stats["errors"] += 1

    # Find and remove duplicates
    keep_set: set[int] = set()
    remove_set: set[int] = set()

    for i in range(len(hashes)):
        if i in remove_set:
            continue

        keep_set.add(i)
        for j in range(i + 1, len(hashes)):
            if j in remove_set:
                continue

            distance = hashes[i][1] - hashes[j][1]
            if distance <= hash_threshold:
                remove_set.add(j)
                logger.info(f"  DUPLICATE: {hashes[j][0].name} ≈ {hashes[i][0].name} (distance={distance})")

    # Remove duplicates
    for idx in remove_set:
        filepath = hashes[idx][0]
        filename = filepath.name

        filepath.unlink()
        stats["removed"] += 1

        # Update metadata if record exists
        record = find_record(log_path, filename)
        if record:
            update_record(log_path, record["image_id"], {
                "curation_stage": "rejected",
                "notes": f"Removed as near-duplicate (phash)",
            })

    stats["kept"] = len(keep_set)

    logger.info(f"\nDeduplication complete: {stats}")
    return stats


def check_duplicate(
    filepath: str,
    original_url: str | None,
    existing_records: list[dict],
    hash_threshold: int = 8,
) -> tuple[dict | None, str | None, list[tuple[dict, str]]]:
    """
    Check if a candidate image is a duplicate of any existing record.
    Returns:
        (skip_record, skip_reason, list_of_warning_tuples)
    
    Skip reasons (Automatic Skip):
      - "source_url": Exact URL match (if not local file://)
      - "md5": Exact MD5 match
      - "phash": Perceptual hash distance <= hash_threshold

    Warning reasons (Report / Warn but do NOT skip):
      - "weak_signal": Matches pixel dimensions + similar size (within 5%)
      - "borderline_phash": pHash distance slightly larger than threshold (hash_threshold < dist <= hash_threshold + 4)
    """
    # 1. Compute candidate hashes & dimensions
    md5_val = compute_md5(filepath)
    phash_val = compute_phash(filepath)
    file_size = os.path.getsize(filepath)
    width, height = None, None
    try:
        with Image.open(filepath) as img:
            width, height = img.size
    except Exception:
        pass

    warnings = []

    # Prepare imagehash object for phash comparison
    c_hash = None
    if phash_val:
        try:
            c_hash = imagehash.hex_to_hash(phash_val)
        except Exception:
            pass

    # 2. Iterate through existing records to find duplicates
    for record in existing_records:
        # Avoid matching against empty or incomplete records
        record_filename = record.get("filename")
        if not record_filename:
            continue

        # A. Source URL match (ignore local file:// urls)
        record_url = record.get("source_url")
        if (check_url := (original_url and record_url)) and not original_url.startswith("file://") and not record_url.startswith("file://"):
            if original_url.strip() == record_url.strip():
                return record, "source_url", warnings

        # B. Exact MD5 match
        record_md5 = record.get("md5_hash")
        if md5_val and record_md5 and md5_val == record_md5:
            return record, "md5", warnings

        # C. pHash Perceptual match
        record_phash = record.get("phash")
        if c_hash and record_phash:
            try:
                r_hash = imagehash.hex_to_hash(record_phash)
                dist = c_hash - r_hash
                if dist <= hash_threshold:
                    return record, "phash", warnings
                elif hash_threshold < dist <= hash_threshold + 4:
                    warnings.append((record, f"borderline_phash (dist={dist})"))
            except Exception:
                pass

        # D. Weak-signal match (dimensions + file size within 5%)
        r_width = record.get("width")
        r_height = record.get("height")
        r_size = record.get("file_size_bytes")
        if (width and height and r_width and r_height and r_size and
            width == r_width and height == r_height):
            # Check file size within 5% tolerance
            size_diff = abs(file_size - r_size)
            if size_diff / r_size <= 0.05:
                warnings.append((record, "weak_signal"))

    return None, None, warnings

