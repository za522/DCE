# Dataset Unification Notes

This document explains how the public litter datasets differ from UAVape and how they might be mapped toward a unified schema. It is not a training plan and does not approve any automatic merge.

## Dissertation Framing

The public litter dataset landscape is fragmented across:

- viewpoint: clean object photos, ground-level in-the-wild scenes, industrial conveyor belts, UAV/aerial images
- taxonomy: material classes, generic litter/rubbish, bottles, marine trash, multiple litter categories, vape-specific objects
- annotation type: classification labels, bbox, polygon/mask, OBB, RGB-D/depth
- format: class folders, COCO-like JSON, Pascal VOC, YOLO variants, custom OBB formats
- metadata depth: most datasets lack explicit failure-mode metadata

UAVape responds by using a COCO-native, failure-mode-aware schema for vape-specific hazardous micro-litter.

## Role Categories

| Role | Definition | Datasets likely to fit |
|---|---|---|
| Direct training candidate | Similar enough to UAV/aerial object detection that it may be used after license and taxonomy review. | UAVVaste, SODA, possibly UAV-BD for bottle-like object experiments |
| Transfer-learning candidate | Related visual domain but taxonomy/viewpoint differs. | UAVVaste, SODA, UAV-BD, TACO, PlastOPol, ZeroWaste |
| Augmentation candidate | Offers masks/polygons or clean object regions that might support cut-paste or synthetic experiments. | TACO, SODA, MJU-Waste, possibly UAVVaste |
| Benchmark comparison candidate | Useful mainly to compare UAVape against existing dataset properties or evaluation traditions. | UAVVaste, SODA, UAV-BD, HAIDA, PlastOPol |
| Literature/context only | Useful for explaining the field, but not appropriate for UAVape detection training. | TrashNet, ZeroWaste in most UAVape settings |

## Dataset Mapping Table

| Dataset | Core difference from UAVape | Conversion/mapping issue | Possible UAVape role |
|---|---|---|---|
| TrashNet | Classification-only, controlled object photos, no detection annotations | Would require new bbox/mask annotations; not UAV or micro-litter context | Literature context only. Shows why classification datasets are insufficient. |
| TACO | Natural ground-level litter, broad hierarchical taxonomy, COCO-like masks | Requires taxonomy mapping; not UAV viewpoint; class mapping to vape likely weak except related small objects | Annotation-format comparison, mask/polygon discussion, possible augmentation ideas. |
| MJU-Waste | RGB-D/depth segmentation in controlled/lab-style conditions | Depth modality and segmentation do not directly map to UAV RGB imagery; taxonomy is broad/single waste | Segmentation/modality comparison, not direct UAV training. |
| PlastOPol | Outdoor cluttered litter but ground-level/non-UAV and often single litter class | Needs format inspection and generic-litter-to-vape mapping caution | Outdoor clutter comparison and one-class litter framing. |
| ZeroWaste | Industrial conveyor belt domain with deformed waste objects | Strong domain shift; material classes do not map cleanly to vape litter | Domain-shift and clutter/deformation discussion. |
| UAV-BD / BDW | UAV bottle detection with oriented bounding boxes | OBB must be preserved or converted carefully; bottle class is related but not vape | UAV small-object and annotation-strategy comparison, especially bbox vs OBB vs mask. |
| UAVVaste | UAV generic rubbish, one class, COCO bbox + segmentation polygons, plus deployment framing around georeferencing and onboard/embedded inference | Generic `rubbish` does not equal `vape`; lacks failure-mode metadata; paper/review annotation count differs slightly from current inspected JSON | Strong UAV benchmark and transfer-learning candidate; inspect/compare, do not blindly merge. Also useful for discussing UAV deployment requirements beyond dataset format. |
| HAIDA | UAV/aerial marine/coastal trash, reported garbage/bottle/plastic classes | Exact format/classes still need inspection; marine context may differ from urban vape litter | UAV monitoring/georeferencing context. |
| SODA | UAV small-object litter with polygon annotations and altitude variation | Multiple classes and polygon format need mapping; not vape-specific | Highly relevant UAV small-object benchmark after inspection. |

## Toward A Unified Litter Dataset Schema

The point is not to merge everything immediately. The point is to inspect how fragmented the public datasets are, then define UAVape's schema as a possible unifying target.

Candidate unified fields:

| Field | Purpose |
|---|---|
| `original_dataset_name` | Preserve source provenance. |
| `original_image_id` | Preserve source image identity. |
| `original_annotation_id` | Preserve source annotation identity. |
| `original_class_name` | Keep original taxonomy before mapping. |
| `mapped_class_name` | Map to a shared class only when defensible. |
| `conversion_confidence` | Avoid pretending weak mappings are perfect. |
| `source_type` | `web`, `drone`, `ground`, `industrial`, `synthetic`, `public_dataset`. |
| `viewpoint` | `top_down`, `oblique`, `ground_level`, `industrial`, `unknown`. |
| `annotation_type` | `classification`, `bbox`, `polygon`, `mask`, `OBB`. |
| `coco_ready` | Whether annotations can enter a COCO workflow directly. |
| `yolo_ready` | Whether labels can be used in YOLO without conversion. |
| `surface` | UAVape failure-mode field. |
| `lighting` | UAVape failure-mode field. |
| `occlusion` | UAVape failure-mode field. |
| `background_clutter` | UAVape failure-mode field. |
| `condition` | UAVape failure-mode field. |
| `scale_band` | UAVape failure-mode field. |
| `motion_blur` | UAVape failure-mode field. |
| `notes` | Manual caveats and dataset-specific limitations. |

## What UAVape Adds

UAVape is vape-specific hazardous micro-e-waste. It uses:

- image-level `positive`, `negative`, and `hard_negative` categories
- object-level vape class
- COCO master annotations
- SAM-assisted mask/polygon annotation
- YOLO export
- failure-mode metadata:
  - `surface`
  - `lighting`
  - `occlusion`
  - `background_clutter`
  - `condition`
  - `scale_band`
  - `viewpoint`
  - `motion_blur`

This makes UAVape useful not only as a dataset, but as a design-engineering response to inconsistent public litter datasets.

## UAVVaste Inspection Summary

The UAVVaste GitHub repository was cloned into `external_datasets/datasets/uavvaste/`. The user also manually downloaded the full dataset into `~/Downloads/UAVVasteDataset`, exposed to this repo through the ignored symlink `external_datasets/datasets/uavvaste_full/`.

Observed from the full dataset:

- 772 local image files
- 772 COCO image records
- all COCO image filenames match local files
- 3,718 annotations
- note: the UAVVaste paper and UAV litter review report 3,716 annotations, while the locally inspected current annotation JSON contains 3,718
- single class: `rubbish`
- bbox annotations present
- segmentation polygon annotations present
- original `train_val_test_distribution_file.json` is present
- no YOLO labels, Pascal VOC XML, or separate mask folders detected

UAVVaste is COCO-ready for annotation-structure comparison and direct benchmark conversion. It differs from UAVape because it is generic rubbish/litter rather than vape-specific, and it does not provide UAVape's image-level failure-mode metadata. It is best treated as a UAV benchmark comparison and possible transfer-learning candidate after license terms are reviewed.

The UAVVaste paper is also useful beyond dataset statistics. It frames aerial litter detection as an end-to-end UAV deployment problem: COCO pretraining followed by UAVVaste fine-tuning, anchor-box adaptation for small aerial objects, georeferencing detections with UAV sensor data and calibrated camera geometry, and evaluating embedded/onboard inference constraints. This supports UAVape's framing as a pipeline and dataset-engineering project rather than only an annotation collection.

## Warning

Do not blindly merge public datasets with UAVape. First inspect:

- license and redistribution permissions
- whether images are available, not only URLs/annotations
- class taxonomy and whether mapping is semantically valid
- viewpoint and altitude compatibility
- annotation format and quality
- whether masks, OBBs, or depth information would be lost in conversion
