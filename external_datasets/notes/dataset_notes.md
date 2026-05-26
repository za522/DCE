# Public Dataset Notes

These notes track early inspection thinking for public litter/waste datasets. They do not imply that any dataset should be merged into UAVape without inspection, licensing review, taxonomy mapping, and format conversion.

## Framing

The UAV litter review highlights fragmentation across viewpoint, annotation type, environment, class taxonomy, and dataset format. UAVape responds with a standardised vape-specific pipeline:

- curated positive / negative / hard-negative image categories
- accepted COCO master annotations
- failure-mode metadata
- explicit provenance and audit trail
- later YOLO export and training/evaluation

## Immediate Inspection Priority

Start with datasets that are closest to UAVape's detection/annotation problem:

1. UAVVaste: UAV litter, COCO-like, direct comparison baseline.
2. SODA: UAV small-object/litter, polygon annotations, altitude-aware relevance.
3. TACO: COCO-like natural litter scenes, strong annotation-format comparison.
4. UAV-BD: UAV bottle detection, useful OBB/small-object comparison.

TrashNet and ZeroWaste are useful context, but less directly aligned with outdoor UAV vape detection.

## UAVVaste Inspection

Local paths:

- GitHub annotation repo: `external_datasets/datasets/uavvaste/`
- Full local dataset symlink: `external_datasets/datasets/uavvaste_full/` -> `~/Downloads/UAVVasteDataset`

Inspection date: 2026-05-26

Download status: Full dataset manually downloaded by the user and inspected through an ignored symlink. The GitHub repository also remains cloned separately as a lightweight annotation/source reference.

Observed structure:

- `annotations/annotations.json`: COCO JSON
- `annotations/flickurls.csv`: image title and original URL metadata
- `annotations/train_val_test_distribution_file.json`: original split distribution metadata
- `images/`: 772 local `.jpg` image files in the full dataset

Inspected counts from COCO:

- COCO image records: 772
- COCO annotations: 3718
- Local image files present: 772
- Filename match: all 772 COCO image filenames are present locally; no extra local image files were found
- Class names: `rubbish`
- Annotation format: COCO JSON
- Annotation types: bounding boxes and segmentation polygons
- Other labels/masks: no YOLO `.txt`, Pascal VOC `.xml`, or separate mask folders were detected

Comparison to UAVape:

- UAVVaste is a direct UAV generic litter baseline, while UAVape is vape-specific hazardous micro-litter.
- UAVVaste has a single object class, `rubbish`; UAVape maps COCO `category_id = 1` to `vape`.
- UAVVaste is COCO-ready, while UAVape is COCO-native by construction.
- UAVVaste does not appear to include UAVape-style failure-mode metadata such as surface, lighting, occlusion, background clutter, condition, scale band, viewpoint, or motion blur.
- UAVVaste is useful for benchmark comparison and possibly transfer learning after license review, but it should not be blindly merged with UAVape because the taxonomy is generic rubbish rather than vape-specific.
