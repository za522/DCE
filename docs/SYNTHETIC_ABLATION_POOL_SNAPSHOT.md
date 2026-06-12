# Synthetic Ablation Pool Snapshot

Date verified: 2026-06-03

This snapshot records the archived synthetic pools intended for later YOLO ablation experiments. These pools are separate from the active real COCO master.

## Verified Pools

| Pool | Path | Images | Labels | YOLO boxes | Empty labels | Image/label stem mismatches | Malformed rows |
|---|---|---:|---:|---:|---:|---:|---:|
| Generated synthetic | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/archived_runs/clean_slate_20260603_165525/data/synthetic/generated` | 1,277 | 1,277 | 1,278 | 0 | 0 | 0 |
| Promoted/accepted synthetic | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/archived_runs/clean_slate_20260603_165525/data/synthetic/promoted` | 355 | 355 | 355 | 0 | 0 | 0 |

## Notes For Ablation

- Use the promoted/accepted synthetic pool as the controlled synthetic training augmentation set by default.
- Keep generated synthetic separate unless running a specific synthetic-quality or synthetic-volume ablation.
- Do not mix synthetic images into the final held-out real test set.
- The generated pool contains one additional YOLO box relative to image count, meaning at least one generated synthetic image contains two labelled vape instances.

## Verification Checks

- Counted image files under each `images/` directory.
- Counted `.txt` label files under each `labels/` directory.
- Counted non-empty YOLO label rows as boxes.
- Checked image/label stem matching.
- Checked YOLO rows have five fields, class `0`, and normalized coordinates in `[0, 1]`.
