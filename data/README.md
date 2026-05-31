# UAVape Local Data Directory

This directory is the local working area for datasets, annotations, exports, and generated artifacts.

Most data subfolders are intentionally ignored by Git because they can contain large files, copyrighted web images, generated synthetic images, model outputs, or local review state.

## Typical Local Folders

- `images/` - scraped, imported, reviewed, curated, rejected, negative, and hard-negative images.
- `annotations/` - COCO master annotation state and local proposal/export artifacts.
- `metadata/` - image metadata logs, audit reports, and optional AI metadata suggestion logs.
- `synthetic/` - foreground cutouts, backgrounds, generated synthetic images, promoted synthetic YOLO labels.
- `yolo_export/` - real-image YOLO export pool.
- `yolo_export_mixed/` - optional real + promoted synthetic YOLO pool.

## GitHub Sharing Rule

For GitHub, share code and documentation in the repository. Share image datasets and large generated outputs separately unless the repository is private and the data license/consent situation is clear.

`data/annotations/coco_master.json` may be useful to version for private research collaboration, but it only works fully when the matching local image files are also available.

