"""Future generic COCO adapter.

Expected role:
- read public COCO/COCO-like annotation files;
- preserve original dataset name, image IDs, annotation IDs, and classes;
- map class names into a UAVape-style registry with conversion confidence;
- optionally write a clean COCO subset for controlled experiments.

No conversion is implemented yet.
"""

