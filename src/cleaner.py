"""
cleaner.py — Image validation, filtering, and resizing.

Validates images in raw/, removes corrupt/undersized files,
optionally resizes, and promotes valid images to review/.
"""

import logging
import os
import shutil
from pathlib import Path

from PIL import Image

from src.metadata import load_all, update_record, find_record

logger = logging.getLogger(__name__)


def validate_image(image_path: str) -> bool:
    """Check if a file is a valid, non-corrupt image."""
    try:
        with Image.open(image_path) as img:
            img.verify()
        # Re-open to check it can be fully loaded (verify only checks header)
        with Image.open(image_path) as img:
            img.load()
        return True
    except Exception as e:
        logger.debug(f"  Invalid image {image_path}: {e}")
        return False


def check_resolution(image_path: str, min_resolution: tuple[int, int]) -> bool:
    """Check if image meets minimum resolution requirements."""
    try:
        with Image.open(image_path) as img:
            w, h = img.size
            return w >= min_resolution[0] and h >= min_resolution[1]
    except Exception:
        return False


def resize_image(image_path: str, target_size: int) -> None:
    """Resize image so longest edge is target_size, preserving aspect ratio."""
    try:
        with Image.open(image_path) as img:
            w, h = img.size
            if max(w, h) <= target_size:
                return  # Already small enough

            if w >= h:
                new_w = target_size
                new_h = int(h * (target_size / w))
            else:
                new_h = target_size
                new_w = int(w * (target_size / h))

            img = img.resize((new_w, new_h), Image.LANCZOS)

            # Convert RGBA to RGB for JPEG compatibility
            if img.mode == "RGBA":
                img = img.convert("RGB")

            img.save(image_path, quality=95)
            logger.debug(f"  Resized {os.path.basename(image_path)}: {w}x{h} → {new_w}x{new_h}")
    except Exception as e:
        logger.warning(f"  Resize failed for {image_path}: {e}")


def clean_images(
    raw_dir: str,
    review_dir: str,
    log_path: str,
    min_resolution: tuple[int, int] = (150, 150),
    target_size: int = 640,
    do_resize: bool = True,
) -> dict[str, int]:
    """
    Validate, filter, and optionally resize images from raw/ to review/.

    Returns stats dict with counts for each action taken.
    """
    os.makedirs(review_dir, exist_ok=True)

    stats = {"kept": 0, "removed_corrupt": 0, "removed_small": 0, "resized": 0}

    raw_path = Path(raw_dir)
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

    files = sorted([
        f for f in raw_path.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ])

    logger.info(f"Cleaning {len(files)} images from {raw_dir}")

    for filepath in files:
        filename = filepath.name

        # Step 1: Validate
        if not validate_image(str(filepath)):
            logger.info(f"  ✗ CORRUPT: {filename}")
            filepath.unlink()
            stats["removed_corrupt"] += 1
            continue

        # Step 2: Check resolution
        if not check_resolution(str(filepath), min_resolution):
            logger.info(f"  ✗ TOO SMALL: {filename}")
            filepath.unlink()
            stats["removed_small"] += 1
            continue

        # Step 3: Resize (optional)
        if do_resize:
            try:
                with Image.open(str(filepath)) as img:
                    if max(img.size) > target_size:
                        resize_image(str(filepath), target_size)
                        stats["resized"] += 1
            except Exception:
                pass

        # Step 4: Promote to review/
        dest = os.path.join(review_dir, filename)
        shutil.move(str(filepath), dest)
        stats["kept"] += 1

        # Step 5: Update metadata
        record = find_record(log_path, filename)
        if record:
            update_record(log_path, record["image_id"], {
                "curation_stage": "review",
                "local_path": os.path.relpath(dest),
            })

        logger.debug(f"  ✓ {filename} → review/")

    logger.info(f"\nCleaning complete: {stats}")
    return stats
