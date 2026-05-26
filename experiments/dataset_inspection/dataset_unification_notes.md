# Dataset Unification Notes

The public litter datasets should be inspected before any conversion, training, or merging. This table is a working comparison scaffold against UAVape.

| Dataset | Viewpoint | Domain | Classes | Annotation format | Supports detection? | Supports segmentation? | UAV-compatible? | Needs conversion to COCO? | Needs taxonomy mapping? | Missing metadata compared with UAVape | Possible role in UAVape project |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TrashNet | Controlled object | Clean classification images | glass, paper, cardboard, plastic, metal, trash | Class folders | No | No | No | Yes, but weak fit | Yes | surface, lighting, occlusion, clutter, scale, viewpoint | Literature context only |
| TACO | Ground/in-the-wild | Natural litter scenes | Hierarchical litter taxonomy | COCO-like polygons/masks | Yes | Yes | Partial | Maybe | Yes | UAV altitude/viewpoint, some failure modes | Format comparison, augmentation candidate |
| MJU-Waste | Ground/RGB-D | Waste segmentation | Waste categories to inspect | VOC/COCO reported | Yes | Yes | No | Maybe | Yes | UAV viewpoint, outdoor context fields | Segmentation and modality comparison |
| PlastOPol | Ground/outdoor | Outdoor litter | often single litter/trash class | detection format to inspect | Yes | Unknown | Partial | Likely | Yes | UAV viewpoint, failure-mode metadata | Outdoor clutter benchmark comparison |
| ZeroWaste | Fixed industrial | Conveyor/material recovery | industrial waste classes | detection/segmentation | Yes | Yes | No | Likely | Yes | outdoor/UAV/context fields | Domain-shift comparison |
| UAV-BD | UAV/aerial | Bottle detection | bottle | OBB reported | Yes | No | Yes | Yes | Yes | failure-mode metadata, vape specificity | UAV small-object and OBB comparison |
| UAVVaste | UAV/aerial | Generic litter/rubbish | rubbish | COCO JSON with bbox + segmentation polygons | Yes | Yes | Yes | No for COCO inspection; yes for UAVape taxonomy mapping | Yes | failure-mode metadata, vape specificity | Direct UAV generic litter baseline and transfer/benchmark candidate |
| HAIDA | UAV/aerial | Marine/coastal trash | garbage/bottles to inspect | format to inspect | Likely | Unknown | Yes | Likely | Yes | failure-mode metadata, vape specificity | Marine/aerial comparison |
| SODA | UAV/aerial | Small-object litter | multiple litter classes | polygon reported | Yes | Yes | Yes | Likely | Yes | UAVape failure-mode metadata, vape specificity | UAV small-object benchmark |

## Toward A Unified Litter Dataset Schema

UAVape's internal schema can act as a unifying target for inspected public datasets, but only after each dataset's license, taxonomy, viewpoint, and annotation quality are documented.

Candidate unified fields:

- COCO master annotations
- image-level category: `positive`, `negative`, `hard_negative`
- object-level class mapping
- `source_type`
- `viewpoint`
- `surface`
- `lighting`
- `occlusion`
- `background_clutter`
- `condition`
- `scale_band`
- `motion_blur`
- `annotation_type`
- `original_dataset_name`
- `original_class_name`
- `mapped_class_name`
- `conversion_confidence`
- `notes`

## Warning

Do not blindly merge datasets with incompatible taxonomies or viewpoints. First inspect and document:

- whether annotations are bbox, polygon, mask, OBB, or classification-only
- whether object scale and camera viewpoint match UAVape's UAV/hazardous micro-litter target
- whether the dataset license permits derivative training use
- whether class names can be mapped without hiding important category differences

## UAVVaste Inspection Summary

The UAVVaste GitHub repository was cloned into `external_datasets/datasets/uavvaste/`. The user also manually downloaded the full dataset into `~/Downloads/UAVVasteDataset`, exposed to this repo through the ignored symlink `external_datasets/datasets/uavvaste_full/`.

Observed from `annotations/annotations.json`:

- 772 COCO image records
- 772 local image files in the full dataset
- all COCO image filenames match local files
- 3718 annotations
- single class: `rubbish`
- bbox annotations present
- segmentation polygon annotations present
- original `train_val_test_distribution_file.json` is present
- no YOLO labels, Pascal VOC XML, or separate mask folders detected

UAVVaste is therefore COCO-ready for annotation-structure comparison. It differs from UAVape because it is generic rubbish/litter rather than vape-specific, and it does not provide UAVape's image-level failure-mode metadata. It is most useful as a UAV benchmark comparison candidate and possible transfer-learning candidate after the actual image files and license terms are reviewed.
