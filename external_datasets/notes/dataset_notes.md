# Public Dataset Notes

These notes track how public litter/waste datasets relate to UAVape. They are for dataset inspection and dissertation research context, not for immediate training or merging.

The UAV litter review paper `s11042-026-21440-1.pdf` frames the public dataset landscape as fragmented across viewpoint, object taxonomy, annotation type, environment, and dataset format. The UAVVaste paper `remotesensing-13-00965-v2.pdf` is especially useful for implementation-specific UAV litter details: UAV image collection, COCO-like annotation, onboard/edge inference, georeferencing-oriented deployment, and benchmark limitations.

## Usefulness Buckets

| Bucket | Meaning | Typical use |
|---|---|---|
| `direct_training_candidate` | Dataset is close enough in viewpoint/task that it may contribute directly after license and taxonomy review. | Controlled training or fine-tuning experiments. |
| `transfer_learning_candidate` | Dataset is related but differs in taxonomy, domain, or viewpoint. | Pretraining, robustness, or ablation experiments. |
| `augmentation_candidate` | Dataset assets/annotations may support masks, cut-paste, or context augmentation. | Synthetic or semi-synthetic data generation ideas. |
| `benchmark_comparison_candidate` | Dataset is useful mainly to compare methods or dataset characteristics. | Dissertation comparison and baseline discussion. |
| `literature_context_only` | Dataset explains historical context but is not suitable for UAVape object detection. | Literature review and motivation. |

## Dataset Comparison Table

| Dataset | UAV/non-UAV | Viewpoint/environment | Reported size | Classes | Annotation type | Format/model-readiness | COCO-ready | YOLO-ready | Segmentation | OBB | Video | Missing metadata vs UAVape | Relevance to UAVape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TrashNet | Non-UAV | Controlled object images on clean backgrounds | 2,527 images | glass, paper, cardboard, plastic, metal, trash | Image-level classification | Class folders; not detection-ready without new annotations | No | No | No | No | No | No surface/lighting/occlusion/clutter/scale/viewpoint; no boxes/masks | Literature context only. Shows early waste datasets were classification-focused and unsuitable for UAV micro-litter detection. |
| TACO | Non-UAV | In-the-wild litter scenes: beaches, streets, parks, natural backgrounds | about 1,500 images; 4,784 annotations | 60 litter categories, 28 super-categories | Polygon masks / instance segmentation | COCO-like; detection + segmentation ready | Yes/mostly | Conversion needed | Yes | No | No | No UAV altitude/viewpoint; limited UAVape failure-mode metadata | Annotation-format comparison and augmentation ideas. Strong natural-scene litter reference, but not UAV-specific. |
| MJU-Waste | Non-UAV | Controlled RGB-D/lab-style waste imagery, including people holding collected waste | Review cites 2,475 images / 2,525 instances; some mirrors report 4,950 RGB+depth images / 5,026 objects | often single class: waste | Pixel-wise masks, instance/semantic segmentation, depth | COCO/VOC reported publicly; exact download still needs inspection | Reported, inspect later | Conversion likely | Yes | No | No | No UAV viewpoint/altitude; no outdoor micro-litter context; no UAVape failure-mode metadata | Segmentation/modality comparison. Useful to discuss depth and masks, but weak direct UAV transfer. |
| PlastOPol | Non-UAV / outdoor | Outdoor natural cluttered environments, Marine Debris Tracker-style imagery | about 2,418 images; 5,300 annotations | often one class: litter | Bounding boxes | Detection dataset, likely one-class litter | Unknown until inspected | Unknown until inspected | Not reported as primary | No | No | No UAV viewpoint/altitude; failure-mode metadata not aligned with UAVape | Outdoor clutter comparison. Relevant for visual messiness and one-class litter framing, not UAV-specific. |
| ZeroWaste | Non-UAV / industrial | Material Recovery Facility conveyor belt, top-down industrial waste sorting | Review table reports 4,503 labelled images plus 6,212 unlabelled images; 27,744 instances; paper discussion frames 10,715 total images | cardboard, soft plastic, rigid plastic, metal | Detection + segmentation | COCO-style segmentation/detection | Likely | Conversion needed | Yes | No | Derived from video sequences, inspect exact files later | Industrial rather than outdoor/UAV; no surface/lighting/occlusion metadata in UAVape sense | Domain-shift and deformation/clutter discussion. Not direct UAV data. |
| UAV-BD / BDW | UAV | Low-altitude UAV images of plastic bottles across backgrounds | about 25,407 images; 34,791 bottle instances | bottle | Oriented bounding boxes | Detection with OBB; conversion needed for standard COCO/YOLO | Conversion needed | Conversion needed | No | Yes | Unknown | No vape class; limited failure-mode metadata; OBB differs from UAVape polygons/masks | UAV small-object and OBB comparison. Useful for long/thin object annotation strategy and future robotic pickup discussion. |
| UAVVaste | UAV | Low-altitude aerial imagery from urban/public areas such as streets, parks, lawns | Paper/review report 772 images and 3,716 annotations; inspected local/current JSON has 772 images and 3,718 annotations | rubbish | COCO bbox + segmentation polygons | COCO JSON; YOLO conversion needed | Yes | Conversion needed | Yes | No | No | Generic rubbish class; no UAVape surface/lighting/occlusion/clutter/condition/scale/motion-blur labels | Closest generic UAV litter baseline. Strong benchmark/transfer candidate, but do not merge blindly because taxonomy is generic rubbish, not vape-specific. Also useful for deployment discussion because the paper covers georeferencing detections and embedded/onboard inference. |
| HAIDA | UAV/aerial | Marine/coastal high-resolution aerial imagery | Review reports 1,319 annotated images, 6,475 litter instances, plus 456 no-litter images | review reports garbage and bottles/plastic classes | Format to inspect | Format to inspect | Unknown | Unknown | Unknown | No/unknown | Unknown | Exact taxonomy/format/georeferencing metadata needs inspection; no UAVape failure-mode schema yet | UAV monitoring/georeferencing context. Inspect later for coastal/aerial deployment comparison. |
| SODA | UAV | UAV small-object/litter imagery with altitude variation across 1m and 5m-30m AGL | 829 images; 6,719 annotations | drink can, clear plastic bottle, glass bottle, other plastic bottle, drink carton, glass jar | Polygon annotations | Polygon format; exact conversion path to inspect | Unknown until inspected | Conversion needed | Yes | No | No/unknown | Missing UAVape vape-specific taxonomy and failure-mode metadata | Very relevant UAV small-object benchmark. Inspect after UAVVaste. |

## UAVVaste Inspection

Local paths:

- GitHub annotation repo: `external_datasets/datasets/uavvaste/`
- Full local dataset symlink: `external_datasets/datasets/uavvaste_full/` -> `~/Downloads/UAVVasteDataset`

Inspection date: 2026-05-26

Download status: Full dataset manually downloaded by the user and inspected through an ignored symlink. The GitHub repository also remains cloned separately as a lightweight annotation/source reference.

Observed structure:

- `annotations/annotations.json`: COCO JSON
- `annotations/flickurls.csv`: image title and original URL metadata
- `annotations/train_val_test_distribution_file.json`: original train/val/test distribution metadata
- `images/`: 772 local `.jpg` image files in the full dataset

Inspected counts from COCO:

- COCO image records: 772
- COCO annotations: 3,718
- Note: the UAVVaste paper and UAV litter review report 3,716 annotations, while the locally inspected current annotation file contains 3,718. Treat this as a source/version discrepancy to record, not as an error in UAVape.
- Local image files present: 772
- Filename match: all 772 COCO image filenames are present locally; no extra local image files were found
- Class names: `rubbish`
- Annotation format: COCO JSON
- Annotation types: bounding boxes and segmentation polygons
- Other labels/masks: no YOLO `.txt`, Pascal VOC `.xml`, or separate mask folders were detected

Comparison to UAVape:

- UAVVaste is a direct UAV generic litter baseline, while UAVape is vape-specific hazardous micro-e-waste.
- UAVVaste has a single object class, `rubbish`; UAVape maps object-level annotations to `vape`.
- UAVVaste is COCO-ready, while UAVape is COCO-native by construction and includes dataset-management tooling around the annotation process.
- UAVVaste includes an original split file. UAVape currently exports an unsplit YOLO annotation pool and defers train/val/test splitting to the model-training workflow.
- UAVVaste does not appear to include UAVape-style failure-mode metadata such as surface, lighting, occlusion, background clutter, condition, scale band, viewpoint, or motion blur.
- The UAVVaste paper adds deployment context that UAVape can cite: detections are intended to be georeferenced using UAV GPS/GNSS, altitude, camera field of view, and calibrated camera geometry; the paper also evaluates embedded/onboard inference constraints.
- UAVVaste is useful for benchmark comparison and possible transfer learning after license review, but it should not be blindly merged with UAVape because the taxonomy is generic rubbish rather than vape-specific.

## What UAVape Adds

UAVape is not simply another litter image folder. It is a dataset construction pipeline for vape-specific hazardous micro-e-waste.

UAVape adds:

- image-level `positive`, `negative`, and `hard_negative` categories
- object-level vape class
- COCO master annotations
- SAM-assisted mask/polygon annotation
- YOLO annotation-pool export
- failure-mode metadata:
  - `surface`
  - `lighting`
  - `occlusion`
  - `background_clutter`
  - `condition`
  - `scale_band`
  - `viewpoint`
  - `motion_blur`

This matters for the dissertation because existing litter datasets are not only fragmented in content; they are fragmented in viewpoint, taxonomy, annotation type, model-readiness, and metadata depth. UAVape's contribution is therefore partly dataset content and partly a standardised construction schema for hazardous vape micro-litter.

## Warning

Do not blindly merge public datasets. First inspect:

- license and redistribution/training permissions
- whether images are actually available locally
- original class taxonomy and whether mapping is defensible
- viewpoint and altitude compatibility
- annotation format and annotation quality
- whether conversion would discard important information such as masks, OBBs, or provenance
