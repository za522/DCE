# %% [markdown]
# # External COCO Dataset -> YOLO Detection Pipeline
#
# This notebook-style script documents the detection methodology pipeline:
#
# 1. Load an external COCO-format object-detection dataset.
# 2. Inspect dataset composition: image count, class balance, annotation count, and bbox sizes.
# 3. Visualise labelled examples to check whether annotations look sensible.
# 4. Convert/read the YOLO train/validation/test split produced by the pipeline.
# 5. Summarise YOLO training and evaluation results.
# 6. Save report-ready plots for dissertation figures.
#
# You can run this file in two ways:
#
# - In VS Code/Jupyter: run each `# %%` cell step by step.
# - In terminal: run the full file with Python.
#
# The key methodology idea is that this separates **dataset preparation** from
# **model training/evaluation**, which makes the experiment reproducible.

# %%
from __future__ import annotations

import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw

try:
    from IPython.display import Markdown, display
except Exception:
    Markdown = None
    display = None

# %% [markdown]
# ## 1. Paths
#
# Change these paths if the dataset or experiment output folder moves.
# The COCO file is the raw external dataset annotation file.
# The `RESULTS_ROOT` folder is where the converted YOLO data, training runs,
# evaluation outputs, and generated figures are stored.

# %%
PROJECT_ROOT = Path("/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset")

EXTERNAL_DATASET = Path(
    "/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco"
)
COCO_JSON = EXTERNAL_DATASET / "train" / "_annotations.coco.json"
COCO_IMAGES_DIR = EXTERNAL_DATASET / "train"

RESULTS_ROOT = PROJECT_ROOT / "experiments/ml/results/external_vape_smoke_manual_val_fix"
SPLIT_ROOT = RESULTS_ROOT / "splits/default_70_20_10"
TRAIN_RUN_DIR = RESULTS_ROOT / "yolo_runs/yolo11n_smoke_e3_img640"
TEST_EVAL_DIR = RESULTS_ROOT / "evaluations/yolo11n_smoke_e3_test"
FIGURE_DIR = RESULTS_ROOT / "report_figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
SINGLE_CLASS_VARIANT_DIR = PROJECT_ROOT / "experiments/ml/results/single_class_variants/real_external_synthetic_train_only_smoke"

print(f"COCO JSON exists: {COCO_JSON.exists()} -> {COCO_JSON}")
print(f"Images dir exists: {COCO_IMAGES_DIR.exists()} -> {COCO_IMAGES_DIR}")
print(f"Figures will be saved to: {FIGURE_DIR}")
print(f"Single-class variant exists: {SINGLE_CLASS_VARIANT_DIR.exists()} -> {SINGLE_CLASS_VARIANT_DIR}")

# %% [markdown]
# ## 2. Load COCO Dataset
#
# COCO stores:
#
# - `images`: image metadata and filenames
# - `annotations`: object bounding boxes and category IDs
# - `categories`: class names
#
# For YOLO training, the important fields are image dimensions, category names,
# and bounding boxes.

# %%
with COCO_JSON.open("r", encoding="utf-8") as f:
    coco = json.load(f)

images = coco["images"]
annotations = coco["annotations"]
categories = coco["categories"]

image_by_id = {img["id"]: img for img in images}
category_by_id = {cat["id"]: cat["name"] for cat in categories}
anns_by_image = defaultdict(list)
for ann in annotations:
    anns_by_image[ann["image_id"]].append(ann)

print(f"Images: {len(images)}")
print(f"Annotations: {len(annotations)}")
print("Categories:")
for cat in categories:
    print(f"  id={cat['id']} name={cat['name']}")

# %% [markdown]
# ## 3. Dataset Composition Plots
#
# These plots support the methodology/results section by showing what the model
# was trained on: class balance, number of objects per image, and the relative
# size of objects in the image.
#
# This matters because a detector can struggle when:
#
# - one class dominates the dataset,
# - objects are very small,
# - images contain many overlapping objects,
# - annotations vary in quality.

# %%
class_counts = Counter(category_by_id[ann["category_id"]] for ann in annotations)
objects_per_image = [len(anns_by_image[img["id"]]) for img in images]

bbox_area_percent = []
bbox_width_percent = []
bbox_height_percent = []
for ann in annotations:
    img = image_by_id[ann["image_id"]]
    _, _, w, h = ann["bbox"]
    bbox_area_percent.append((w * h) / (img["width"] * img["height"]) * 100)
    bbox_width_percent.append(w / img["width"] * 100)
    bbox_height_percent.append(h / img["height"] * 100)

fig, axes = plt.subplots(2, 2, figsize=(12, 9))
fig.suptitle("External COCO Dataset Composition", fontsize=15, fontweight="bold")

axes[0, 0].bar(class_counts.keys(), class_counts.values(), color=["#3b7f5a", "#6f8fbf", "#c06c5c"])
axes[0, 0].set_title("Class annotation counts")
axes[0, 0].set_ylabel("Annotations")
axes[0, 0].tick_params(axis="x", rotation=20)

axes[0, 1].hist(objects_per_image, bins=range(0, max(objects_per_image) + 2), color="#507a5f")
axes[0, 1].set_title("Objects per image")
axes[0, 1].set_xlabel("Object annotations")
axes[0, 1].set_ylabel("Images")

axes[1, 0].hist(bbox_area_percent, bins=30, color="#8c6f9f")
axes[1, 0].set_title("Bounding box area as % of image")
axes[1, 0].set_xlabel("BBox area (%)")
axes[1, 0].set_ylabel("Annotations")

axes[1, 1].scatter(bbox_width_percent, bbox_height_percent, alpha=0.35, s=16, color="#b36845")
axes[1, 1].set_title("BBox width/height as % of image")
axes[1, 1].set_xlabel("Width (%)")
axes[1, 1].set_ylabel("Height (%)")

plt.tight_layout()
dataset_plot_path = FIGURE_DIR / "dataset_composition.png"
plt.savefig(dataset_plot_path, dpi=220, bbox_inches="tight")
plt.close(fig)
print(f"Saved: {dataset_plot_path}")

# %% [markdown]
# ## 4. Visualise COCO Labels On Images
#
# This is the human sanity-check step. Before training, we need to verify that
# the boxes actually surround the labelled objects. If labels are wrong, YOLO
# will learn the wrong target.

# %%
BOX_COLORS = {
    "Cigarette": "#e07a5f",
    "Person": "#4f79b5",
    "Vape": "#2f855a",
}


def draw_coco_boxes(image_meta: dict, max_side: int = 900) -> Image.Image:
    image_path = COCO_IMAGES_DIR / image_meta["file_name"]
    image = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(image)

    for ann in anns_by_image[image_meta["id"]]:
        x, y, w, h = ann["bbox"]
        class_name = category_by_id[ann["category_id"]]
        color = BOX_COLORS.get(class_name, "#ff00ff")
        draw.rectangle([x, y, x + w, y + h], outline=color, width=4)
        draw.text((x + 4, y + 4), class_name, fill=color)

    image.thumbnail((max_side, max_side))
    return image


random.seed(7)
sample_images = random.sample(images, min(9, len(images)))

fig, axes = plt.subplots(3, 3, figsize=(13, 13))
fig.suptitle("Sample COCO Annotations", fontsize=15, fontweight="bold")

for ax, image_meta in zip(axes.flatten(), sample_images):
    rendered = draw_coco_boxes(image_meta)
    ax.imshow(rendered)
    ax.set_title(image_meta["file_name"][:45], fontsize=8)
    ax.axis("off")

plt.tight_layout()
sample_plot_path = FIGURE_DIR / "sample_coco_annotations.png"
plt.savefig(sample_plot_path, dpi=220, bbox_inches="tight")
plt.close(fig)
print(f"Saved: {sample_plot_path}")

# %% [markdown]
# ## 5. Split Summary
#
# The methodology uses a fixed train/validation/test split:
#
# - Train: used to update YOLO weights.
# - Validation: used during development to compare settings.
# - Test: held out until evaluation, so it acts as a more honest final check.

# %%
def count_yolo_split(split_name: str) -> dict:
    labels_dir = SPLIT_ROOT / split_name / "labels"
    counts = Counter()
    image_count = len(list((SPLIT_ROOT / split_name / "images").glob("*")))
    label_files = sorted(labels_dir.glob("*.txt"))
    box_count = 0
    empty_count = 0
    for label_path in label_files:
        rows = [line.strip().split() for line in label_path.read_text().splitlines() if line.strip()]
        if not rows:
            empty_count += 1
        for row in rows:
            counts[int(row[0])] += 1
            box_count += 1
    return {
        "split": split_name,
        "images": image_count,
        "labels": len(label_files),
        "boxes": box_count,
        "empty_images": empty_count,
        "class_counts": dict(counts),
    }


split_summary = [count_yolo_split(split) for split in ["train", "val", "test"]]
print(json.dumps(split_summary, indent=2))

class_names = {0: "Cigarette", 1: "Person", 2: "Vape"}
fig, ax = plt.subplots(figsize=(9, 5))
bottom = [0, 0, 0]
splits = [row["split"] for row in split_summary]

for class_id, class_name in class_names.items():
    values = [row["class_counts"].get(class_id, 0) for row in split_summary]
    ax.bar(splits, values, bottom=bottom, label=class_name)
    bottom = [b + v for b, v in zip(bottom, values)]

ax.set_title("YOLO Split Class Distribution")
ax.set_ylabel("Boxes")
ax.legend()
split_plot_path = FIGURE_DIR / "split_class_distribution.png"
plt.savefig(split_plot_path, dpi=220, bbox_inches="tight")
plt.close(fig)
print(f"Saved: {split_plot_path}")

# %% [markdown]
# ## 5b. Single-Class Variant Provenance
#
# The final UAVape detector is planned as a **single-class vape detector**:
#
# ```text
# class 0 = vape
# ```
#
# External datasets can be filtered so only vape labels remain. Synthetic and
# external data can be used for training, while validation/test should ideally
# remain real UAVape imagery. The provenance manifest records where each image
# came from so the dissertation can compare real, synthetic, external, and
# hard-negative contributions.

# %%
variant_manifest = SINGLE_CLASS_VARIANT_DIR / "provenance_manifest.csv"
if variant_manifest.exists():
    with variant_manifest.open("r", encoding="utf-8") as f:
        variant_rows = list(csv.DictReader(f))

    source_by_split = defaultdict(Counter)
    boxes_by_source = Counter()
    for row in variant_rows:
        source_by_split[row["split"]][row["source_type"]] += 1
        boxes_by_source[row["source_type"]] += int(row["box_count"])

    print(f"Variant: {SINGLE_CLASS_VARIANT_DIR.name}")
    print(f"Samples: {len(variant_rows)}")
    print("Images by split/source:")
    for split in ["train", "val", "test"]:
        print(split, dict(source_by_split[split]))
    print("Boxes by source:", dict(boxes_by_source))

    source_types = sorted({row["source_type"] for row in variant_rows})
    splits = ["train", "val", "test"]
    bottom = [0] * len(splits)
    fig, ax = plt.subplots(figsize=(9, 5))

    for source_type in source_types:
        values = [source_by_split[split][source_type] for split in splits]
        ax.bar(splits, values, bottom=bottom, label=source_type)
        bottom = [b + v for b, v in zip(bottom, values)]

    ax.set_title("Single-Class YOLO Variant: Source Mix By Split")
    ax.set_ylabel("Images")
    ax.legend()
    variant_source_plot_path = FIGURE_DIR / "single_class_variant_source_mix.png"
    plt.savefig(variant_source_plot_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {variant_source_plot_path}")
else:
    print(f"No single-class variant manifest found at: {variant_manifest}")

# %% [markdown]
# ## 6. Validation Curves During Training
#
# YOLO writes `results.csv` during training. These curves are normally based on
# validation performance after each epoch.
#
# This is **not** the final test result. It is a training diagnostic used to
# answer:
#
# - Is the model learning as epochs increase?
# - Has performance plateaued?
# - Is performance getting worse, suggesting overfitting?
#
# In the methodology, these curves belong in the model-selection/tuning stage.
# You use them to decide whether to change epochs, image size, model size, or
# training data. The held-out test set should not be used for those decisions.

# %%
results_csv = TRAIN_RUN_DIR / "results.csv"
if results_csv.exists():
    with results_csv.open("r", encoding="utf-8") as f:
        rows = [{k.strip(): v.strip() for k, v in row.items()} for row in csv.DictReader(f)]

    epochs = [int(float(row["epoch"])) for row in rows]
    precision = [float(row["metrics/precision(B)"]) for row in rows]
    recall = [float(row["metrics/recall(B)"]) for row in rows]
    map50 = [float(row["metrics/mAP50(B)"]) for row in rows]
    map5095 = [float(row["metrics/mAP50-95(B)"]) for row in rows]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(epochs, precision, marker="o", label="Precision")
    ax.plot(epochs, recall, marker="o", label="Recall")
    ax.plot(epochs, map50, marker="o", label="mAP@50")
    ax.plot(epochs, map5095, marker="o", label="mAP@50:95")
    ax.set_title("YOLO11n Smoke Run: Validation Metrics By Epoch")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Metric")
    ax.set_ylim(0, 1)
    ax.legend()
    ax.grid(alpha=0.25)
    training_plot_path = FIGURE_DIR / "training_metrics_curve.png"
    plt.savefig(training_plot_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {training_plot_path}")
else:
    print(f"No training results found at: {results_csv}")

# %% [markdown]
# ## 7. Validation And Test Evaluation Artifacts
#
# Ultralytics creates visual artifacts during validation/evaluation:
#
# - confusion matrix
# - precision-recall curve
# - F1 curve
# - prediction previews
#
# For methodology clarity:
#
# - **validation artifacts** are used while choosing/tuning the model;
# - **test artifacts** are used after the model/settings have been selected.
#
# A confusion matrix shows what the model confuses. For this project, the most
# important patterns are missed vapes, false vape detections, and vape/cigarette
# confusion.
#
# A precision-recall curve shows the trade-off between finding more objects
# (recall) and keeping predictions reliable (precision).

# %%
validation_artifacts = [
    ("Validation confusion matrix", TRAIN_RUN_DIR / "confusion_matrix.png"),
    ("Validation precision-recall curve", TRAIN_RUN_DIR / "BoxPR_curve.png"),
    ("Validation prediction labels", TRAIN_RUN_DIR / "val_batch0_labels.jpg"),
    ("Validation predictions", TRAIN_RUN_DIR / "val_batch0_pred.jpg"),
]

test_artifacts = [
    ("Test confusion matrix", TEST_EVAL_DIR / "confusion_matrix.png"),
    ("Test precision-recall curve", TEST_EVAL_DIR / "BoxPR_curve.png"),
    ("Test prediction labels", TEST_EVAL_DIR / "val_batch0_labels.jpg"),
    ("Test predictions", TEST_EVAL_DIR / "val_batch0_pred.jpg"),
]


def plot_artifact_grid(title: str, artifacts: list[tuple[str, Path]], output_name: str) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13, 10))
    fig.suptitle(title, fontsize=15, fontweight="bold")

    for ax, (label, path) in zip(axes.flatten(), artifacts):
        if path.exists():
            ax.imshow(Image.open(path))
            ax.set_title(label, fontsize=10)
        else:
            ax.text(0.5, 0.5, f"Missing:\n{path.name}", ha="center", va="center")
            ax.set_title(label, fontsize=10)
        ax.axis("off")

    plt.tight_layout()
    output_path = FIGURE_DIR / output_name
    plt.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {output_path}")


plot_artifact_grid(
    "Validation Artifacts: Used For Tuning",
    validation_artifacts,
    "validation_artifact_grid.png",
)
plot_artifact_grid(
    "Test Artifacts: Held-Out Final Check",
    test_artifacts,
    "test_artifact_grid.png",
)

# %% [markdown]
# ## 8. Held-Out Test Metrics Summary
#
# This is the final evaluation stage. The test split should be used only after
# the model and hyperparameters have been selected using the validation split.
#
# In the dissertation, report:
#
# - overall precision
# - overall recall
# - mAP@50
# - mAP@50:95
# - per-class performance, especially the vape class

# %%
eval_summary_path = TEST_EVAL_DIR / "eval_summary.json"
if eval_summary_path.exists():
    eval_summary = json.loads(eval_summary_path.read_text(encoding="utf-8"))
    overall_rows = [
        ("Precision", eval_summary.get("precision")),
        ("Recall", eval_summary.get("recall")),
        ("mAP@50", eval_summary.get("mAP50")),
        ("mAP@50:95", eval_summary.get("mAP50_95")),
    ]
    per_class_rows = eval_summary.get("per_class", [])

    overall_md = "| Metric | Value |\n| --- | ---: |\n"
    for metric, value in overall_rows:
        overall_md += f"| {metric} | {value} |\n"

    per_class_md = "| Class | Test instances | mAP@50:95 |\n| --- | ---: | ---: |\n"
    for row in per_class_rows:
        per_class_md += (
            f"| {row.get('class_name')} | {row.get('instances')} | {row.get('mAP50_95')} |\n"
        )

    if display and Markdown:
        display(Markdown("### Overall Held-Out Test Metrics\n" + overall_md))
        display(Markdown("### Per-Class Held-Out Test Metrics\n" + per_class_md))
    else:
        print("Overall Held-Out Test Metrics")
        print(overall_md)
        print("Per-Class Held-Out Test Metrics")
        print(per_class_md)
else:
    print(f"No eval summary found at: {eval_summary_path}")

# %% [markdown]
# ## 9. Optional: Commands To Reproduce The Pipeline
#
# These are shown as text because training should be started deliberately.
# For proper experiments, increase epochs from `3` to something like `50-100`.

# %%
print(
    """
# Inspect the COCO dataset
.venv/bin/python experiments/ml/scripts/inspect_external_coco.py \\
  --coco '/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco/train/_annotations.coco.json' \\
  --images-dir '/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco/train' \\
  --output-dir experiments/ml/results/external_vape_smoke_manual_val_fix/inspection

# Convert COCO to YOLO
.venv/bin/python experiments/ml/scripts/convert_external_coco_to_yolo.py \\
  --coco-json '/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco/train/_annotations.coco.json' \\
  --images-dir '/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco/train' \\
  --out experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool \\
  --include-empty \\
  --force

# Make train/val/test split
.venv/bin/python experiments/ml/scripts/make_splits.py \\
  --pool experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool \\
  --out experiments/ml/results/external_vape_smoke_manual_val_fix/splits/default_70_20_10 \\
  --train 0.7 \\
  --val 0.2 \\
  --test 0.1 \\
  --seed 42 \\
  --force

# Train YOLO11n smoke run
.venv/bin/python experiments/ml/scripts/train_yolo.py \\
  --config experiments/ml/configs/external_vape_smoke_yolo11n_smoke.yaml

# Evaluate best.pt on held-out test split
.venv/bin/python experiments/ml/scripts/evaluate_yolo.py \\
  --weights experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_runs/yolo11n_smoke_e3_img640/weights/best.pt \\
  --data experiments/ml/results/external_vape_smoke_manual_val_fix/splits/default_70_20_10/dataset.yaml \\
  --split test \\
  --project experiments/ml/results/external_vape_smoke_manual_val_fix/evaluations \\
  --name yolo11n_smoke_e3_test

# Assemble a single-class vape-only dataset variant.
# This filters the external dataset to Vape labels only and keeps non-real data in train.
.venv/bin/python experiments/ml/scripts/assemble_single_class_yolo_dataset.py \\
  --variant real_external_synthetic_train_only_smoke \\
  --include-real \\
  --include-synthetic \\
  --external-pool roboflow_vape_smoke=experiments/ml/results/external_vape_smoke_manual_val_fix/yolo_pool:2 \\
  --non-real-train-only \\
  --out-root experiments/ml/results/single_class_variants \\
  --force
"""
)

# %% [markdown]
# ## 10. Report Figure Checklist
#
# The following files are saved into `report_figures/` and can be used in the
# dissertation/report:
#
# - `dataset_composition.png`: class balance, object count, bbox size distribution.
# - `sample_coco_annotations.png`: visual label sanity check.
# - `split_class_distribution.png`: train/val/test class distribution.
# - `single_class_variant_source_mix.png`: source mix for assembled vape-only variant.
# - `training_metrics_curve.png`: validation precision/recall/mAP over epochs.
# - `validation_artifact_grid.png`: validation confusion matrix, PR curve, and prediction examples.
# - `test_artifact_grid.png`: held-out test confusion matrix, PR curve, and prediction examples.
