#!/usr/bin/env python3
"""SAM 2 Smoke Test — runs SAM 2 on a single curated image.

Run with the SAM 2 isolated venv:
    ../external/sam2_venv/bin/python scripts/smoke_test_sam2.py
"""
import os
import sys
import json
import argparse
from datetime import datetime, timezone

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


def main():
    parser = argparse.ArgumentParser(description="SAM 2 Smoke Test")
    parser.add_argument("--device", type=str, default=None, help="Override device (cuda, mps, cpu)")
    parser.add_argument("--image", type=str, default=None, help="Specific image path to test")
    parser.add_argument("--prompt-type", choices=["point", "box"], default="point", help="Prompt type")
    args = parser.parse_args()

    import yaml
    settings_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(settings_path, "r") as f:
        settings = yaml.safe_load(f)

    sam_config = settings.get("sam_assist", {})
    device = args.device or sam_config.get("device", "mps")
    checkpoint = sam_config.get("checkpoint_path", "facebook/sam2.1-hiera-tiny")

    # Find a test image
    if args.image:
        test_image = args.image
    else:
        curated_dir = os.path.join(PROJECT_ROOT, settings.get("paths", {}).get("curated_dir", "data/images/curated"))
        test_image = None
        if os.path.exists(curated_dir):
            for f in sorted(os.listdir(curated_dir)):
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    test_image = os.path.join(curated_dir, f)
                    break
        if not test_image:
            print("No curated images found for smoke test.")
            sys.exit(1)

    print(f"SAM 2 Smoke Test")
    print(f"  Image      : {os.path.basename(test_image)}")
    print(f"  Checkpoint : {checkpoint}")
    print(f"  Device     : {device}")
    print(f"  Prompt type: {args.prompt_type}")
    print()

    # Load the image
    from PIL import Image
    import numpy as np
    image = Image.open(test_image).convert("RGB")
    img_array = np.array(image)
    img_w, img_h = image.size
    print(f"  Image size : {img_w} x {img_h}")

    # Load SAM 2
    print("\nLoading SAM 2 model...")
    import torch
    from sam2.sam2_image_predictor import SAM2ImagePredictor

    # Resolve device
    if device == "mps" and not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
        device = "cpu"
    elif device == "cuda" and not torch.cuda.is_available():
        device = "cpu"

    predictor = SAM2ImagePredictor.from_pretrained(checkpoint, device=device)
    print(f"  Model on   : {device}")

    # Set image
    print("Setting image...")
    with torch.inference_mode():
        predictor.set_image(img_array)

        if args.prompt_type == "point":
            # Use centre of the image as a test point
            cx, cy = img_w // 2, img_h // 2
            point_coords = np.array([[cx, cy]], dtype=np.float32)
            point_labels = np.array([1], dtype=np.int32)  # 1 = foreground
            print(f"  Point      : ({cx}, {cy})")
            masks, scores, logits = predictor.predict(
                point_coords=point_coords,
                point_labels=point_labels,
                multimask_output=True,
            )
        else:
            # Use a centre box covering middle 50% of the image
            x1 = img_w // 4
            y1 = img_h // 4
            x2 = 3 * img_w // 4
            y2 = 3 * img_h // 4
            box = np.array([x1, y1, x2, y2], dtype=np.float32)
            print(f"  Box        : [{x1}, {y1}, {x2}, {y2}]")
            masks, scores, logits = predictor.predict(
                box=box,
                multimask_output=True,
            )

    print(f"\n  Masks returned : {masks.shape[0]}")
    for i, (mask, score) in enumerate(zip(masks, scores)):
        print(f"    Mask {i}: score={score:.4f}, shape={mask.shape}, pixels={mask.sum()}")

    # Pick best mask
    best_idx = int(np.argmax(scores))
    best_mask = masks[best_idx]
    best_score = float(scores[best_idx])
    print(f"\n  Best mask  : index={best_idx}, score={best_score:.4f}")

    # Convert to bbox
    rows = np.any(best_mask, axis=1)
    cols = np.any(best_mask, axis=0)
    if np.any(rows) and np.any(cols):
        y1b, y2b = np.where(rows)[0][[0, -1]]
        x1b, x2b = np.where(cols)[0][[0, -1]]
        bbox = [float(x1b), float(y1b), float(x2b - x1b), float(y2b - y1b)]
    else:
        bbox = [0.0, 0.0, 0.0, 0.0]
    print(f"  Bbox (COCO): {bbox}")

    # Convert mask to polygon
    try:
        import cv2
        mask_uint8 = (best_mask * 255).astype(np.uint8)
        contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        segmentation = []
        for contour in contours:
            if contour.shape[0] >= 3:
                segmentation.append(contour.flatten().tolist())
        print(f"  Polygons   : {len(segmentation)} contour(s)")
    except ImportError:
        segmentation = []
        print("  Polygons   : cv2 not available, skipping")

    # Save proposal JSON
    output_dir = os.path.join(PROJECT_ROOT, sam_config.get("output_dir", "data/annotations/sam_assist_proposals"))
    os.makedirs(output_dir, exist_ok=True)

    proposal = {
        "source": "sam2",
        "backend": "sam2",
        "status": "proposal",
        "prompt_type": args.prompt_type,
        "image_path": os.path.relpath(test_image, PROJECT_ROOT),
        "image_filename": os.path.basename(test_image),
        "image_width": img_w,
        "image_height": img_h,
        "bbox": bbox,
        "segmentation": segmentation,
        "score": best_score,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checkpoint": checkpoint,
        "device": device,
    }

    if args.prompt_type == "point":
        proposal["point_coords"] = [cx, cy]
    else:
        proposal["box_xyxy"] = [x1, y1, x2, y2]

    proposal_path = os.path.join(output_dir, f"smoke_test_proposal.json")
    with open(proposal_path, "w") as f:
        json.dump(proposal, f, indent=2)
    print(f"\n  Proposal saved: {proposal_path}")

    # Save overlay image
    try:
        overlay = image.copy()
        overlay_array = np.array(overlay)
        # Green semi-transparent mask
        mask_color = np.zeros_like(overlay_array)
        mask_bool = best_mask > 0
        mask_color[mask_bool] = [0, 255, 0]
        blended = (overlay_array * 0.7 + mask_color * 0.3).astype(np.uint8)
        # Draw bbox
        if bbox[2] > 0 and bbox[3] > 0:
            bx, by, bw, bh = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
            blended[by:by+2, bx:bx+bw] = [255, 0, 0]
            blended[by+bh-2:by+bh, bx:bx+bw] = [255, 0, 0]
            blended[by:by+bh, bx:bx+2] = [255, 0, 0]
            blended[by:by+bh, bx+bw-2:bx+bw] = [255, 0, 0]

        overlay_img = Image.fromarray(blended)
        overlay_path = os.path.join(output_dir, f"smoke_test_overlay.jpg")
        overlay_img.save(overlay_path, quality=90)
        print(f"  Overlay saved : {overlay_path}")
    except Exception as e:
        print(f"  Overlay save failed: {e}")

    print("\n✅ SAM 2 Smoke Test PASSED!")
    print("These are isolated proposals and have NOT been merged into coco_master.json.")


if __name__ == "__main__":
    main()
