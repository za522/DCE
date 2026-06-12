# Ablation Dataset Pool Reference

This note records the dataset pools currently available for YOLO ablation experiments. The real UAVape batch is assigned as the held-out test set; synthetic and external pools should be treated as training-only sources unless a separate diagnostic experiment explicitly requires otherwise.

| Pool | Intended role | Path | Images | Labels | Boxes |
|---|---|---:|---:|---:|---:|
| Real UAVape positive + hard-negative test set | Held-out real test set | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/yolo_export/batch_by_category/test` | 143 | 143 | 135 |
| Real UAVape training batch `upload_photo_20260603195606_76b404f6` | Real training source with hard negatives | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/yolo_export/training_batch_20260603195606_76b404f6` | 502 | 502 | 509 |
| Generated synthetic | Synthetic-volume / quality ablation source | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/archived_runs/clean_slate_20260603_165525/data/synthetic/generated` | 1,277 | 1,277 | 1,278 |
| Promoted/accepted synthetic | Reviewed synthetic training augmentation source | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/archived_runs/clean_slate_20260603_165525/data/synthetic/promoted` | 355 | 355 | 355 |
| External vape-only YOLO pool | External training diversity source | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/experiments/ml/results/external_vape_aggregated_vape_only/yolo_pool` | 2,906 | 2,906 | 4,438 |

## Real Test Set Breakdown

| Subset | Images | Labels | Boxes | Notes |
|---|---:|---:|---:|---|
| Positive | 80 | 80 | 135 | Vape annotations exported from active COCO. |
| Hard negative | 63 | 63 | 0 | Empty YOLO labels for false-positive testing. |
| Total | 143 | 143 | 135 | Assigned to `test/images` and `test/labels`. |

## Real Training Batch Breakdown

Path:

`/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/yolo_export/training_batch_20260603195606_76b404f6`

| Subset | Images | Labels | Boxes | Notes |
|---|---:|---:|---:|---|
| Positive | 377 | 377 | 509 | Vape annotations exported from active COCO for the training batch. |
| Hard negative | 125 | 125 | 0 | Empty YOLO labels for hard-negative training. |
| Total | 502 | 502 | 509 | Assigned as a training pool via `train/images` and `train/labels`. |

Image size distribution:

| Size | Images |
|---|---:|
| 640x480 | 233 |
| 480x640 | 268 |
| 295x640 | 1 |

Files:

| File | Purpose |
|---|---|
| `dataset.yaml` | YOLO dataset config using this pool as `train`. |
| `manifest.csv` | Per-image category, size, output path and box count. |
| `summary.json` | Machine-readable export summary. |
| `skipped.csv` | Export skips; currently empty. |

## Method Notes

- Use the real UAVape test set for final target-domain evaluation.
- Use the real UAVape training batch as the core real training source for real-only and mixed ablations.
- Keep synthetic data out of the final held-out test set; use it as controlled training augmentation.
- Use the promoted synthetic pool before the full generated pool when testing conservative synthetic augmentation.
- Use the external vape-only pool to test whether broader vape appearance diversity improves generalisation.
- Preserve source identity in experiment manifests so results can be compared as real-only, real + external, real + synthetic, and real + external + synthetic variants.
