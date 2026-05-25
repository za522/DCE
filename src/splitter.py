"""
splitter.py — Reproducible train/val/test split.

Splits images from curated/ (default) or review/raw into train/val/test
using seeded random shuffle. Copies files (non-destructive).
"""

import logging
import os
import random
import shutil
from pathlib import Path

from src.metadata import load_all, update_record, find_record

logger = logging.getLogger(__name__)


def split_dataset(
    source_dir: str,
    train_dir: str,
    val_dir: str,
    test_dir: str,
    log_path: str,
    split_ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
    random_seed: int = 42,
) -> dict[str, int]:
    """
    Split images from source_dir into train/val/test directories.

    Uses seeded random shuffle for reproducibility.
    Copies (not moves) to preserve the source directory.

    Returns stats dict with split counts.
    """
    for d in (train_dir, val_dir, test_dir):
        os.makedirs(d, exist_ok=True)

    source_path = Path(source_dir)
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

    files = sorted([
        f for f in source_path.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ])

    if not files:
        logger.warning(f"No images found in {source_dir}")
        return {"train": 0, "val": 0, "test": 0}

    logger.info(f"Splitting {len(files)} images from {source_dir}")
    logger.info(f"  Ratios: train={split_ratios[0]}, val={split_ratios[1]}, test={split_ratios[2]}")
    logger.info(f"  Seed: {random_seed}")

    # Seeded shuffle
    rng = random.Random(random_seed)
    shuffled = list(files)
    rng.shuffle(shuffled)

    # Compute split indices
    n = len(shuffled)
    n_train = int(n * split_ratios[0])
    n_val = int(n * split_ratios[1])
    # test gets the remainder

    splits = {
        "train": shuffled[:n_train],
        "val": shuffled[n_train:n_train + n_val],
        "test": shuffled[n_train + n_val:],
    }

    dest_dirs = {
        "train": train_dir,
        "val": val_dir,
        "test": test_dir,
    }

    stats = {"train": 0, "val": 0, "test": 0}

    for split_name, split_files in splits.items():
        dest_dir = dest_dirs[split_name]
        for filepath in split_files:
            filename = filepath.name
            dest = os.path.join(dest_dir, filename)
            shutil.copy2(str(filepath), dest)
            stats[split_name] += 1

            # Update metadata
            record = find_record(log_path, filename)
            if record:
                update_record(log_path, record["image_id"], {
                    "split": split_name,
                })

            logger.debug(f"  {filename} → {split_name}/")

    logger.info(f"\nSplit complete: {stats}")
    return stats
