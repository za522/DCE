# Public Dataset Download Links

This file lists known source links and manual download notes. Do not download huge datasets automatically without confirming size, license, and storage location.

## Non-UAV Datasets

### TrashNet
- Source: https://github.com/garythung/trashnet
- Manual note: clone or download release/archive if available.
- Expected role: classification/literature context.

### TACO
- Sources:
  - https://github.com/pedropro/TACO
  - https://tacodataset.org/
  - https://zenodo.org/records/3354286
- Manual note: inspect the GitHub tools and Zenodo archive; confirm taxonomy and license.
- Expected role: COCO-like annotation and segmentation comparison.

### MJU-Waste
- Source: https://github.com/realwecan/mju-waste
- Manual note: inspect repository for RGB-D, VOC, and COCO annotation structure.

### PlastOPol
- Sources:
  - https://research.wur.nl/en/datasets/plastopol-a-dataset-for-litter-detection/
  - Roboflow Universe versions may exist.
- Manual note: confirm license and whether Roboflow exports preserve original classes/annotations.

### ZeroWaste
- Sources:
  - https://github.com/dbash/zerowaste/
  - https://ai.bu.edu/zerowaste/
- Manual note: likely larger industrial dataset; inspect license and download instructions first.

## UAV-Based Datasets

### BDW / UAV-BD
- Source: https://github.com/jwwangchn/UAV-BD
- Manual note: inspect OBB format and bottle taxonomy.

### UAVVaste
- Sources:
  - https://github.com/PUTvision/UAVVaste
  - https://uavvaste.github.io/
- Manual note: inspect COCO-like annotation file and single-class rubbish taxonomy.

### HAIDA
- Source: https://github.com/LiaoSteve/HAIDA-Trash-Dataset-High-Resolution-Aerial-image
- Manual note: inspect aerial/marine classes and any geospatial context.

### SODA
- Sources:
  - https://github.com/danielopisani/SODA-Dataset
  - https://universe.roboflow.com/soda-dataset
- Manual note: inspect polygon format, altitude metadata if present, and Roboflow export variants.

