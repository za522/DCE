"""Future generic YOLO adapter.

Expected role:
- read YOLO image/label folder exports;
- recover class names from dataset.yaml or obj.names where present;
- preserve original class IDs before mapping to a UAVape-style taxonomy;
- optionally convert inspected YOLO labels into COCO for comparison.

No conversion is implemented yet.
"""

