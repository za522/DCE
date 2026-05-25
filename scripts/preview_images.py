#!/usr/bin/env python3
"""CLI: Display a grid of random images from a specified directory."""

import argparse
import os
import random
import sys

from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    parser = argparse.ArgumentParser(description="Preview random images from a directory")
    parser.add_argument(
        "--dir",
        default="data/images/review",
        help="Directory containing images to preview",
    )
    parser.add_argument("--count", "-n", type=int, default=16, help="Number of images to show")
    parser.add_argument("--cols", type=int, default=4, help="Number of columns in grid")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    args = parser.parse_args()

    try:
        import matplotlib.pyplot as plt
        from PIL import Image
    except ImportError:
        print("Error: matplotlib and Pillow are required. Install with:")
        print("  pip install matplotlib Pillow")
        sys.exit(1)

    source = Path(args.dir)
    if not source.exists():
        print(f"Directory not found: {source}")
        sys.exit(1)

    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    files = [f for f in source.iterdir() if f.is_file() and f.suffix.lower() in image_extensions]

    if not files:
        print(f"No images found in {source}")
        sys.exit(1)

    if args.seed is not None:
        random.seed(args.seed)

    sample = random.sample(files, min(args.count, len(files)))
    rows = (len(sample) + args.cols - 1) // args.cols

    fig, axes = plt.subplots(rows, args.cols, figsize=(4 * args.cols, 4 * rows))
    if rows == 1:
        axes = [axes] if args.cols == 1 else list(axes)
    else:
        axes = [ax for row in axes for ax in row]

    for i, ax in enumerate(axes):
        ax.axis("off")
        if i < len(sample):
            try:
                img = Image.open(sample[i])
                ax.imshow(img)
                ax.set_title(sample[i].name, fontsize=8)
            except Exception as e:
                ax.set_title(f"Error: {e}", fontsize=8)

    plt.suptitle(f"Preview: {source} ({len(files)} total, showing {len(sample)})", fontsize=12)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
