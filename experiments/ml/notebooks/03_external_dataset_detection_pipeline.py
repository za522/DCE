# %% [markdown]
# # External Vape YOLO Pipeline
#
# Run this notebook from top to bottom. It analyses the YOLO pool, splits it,
# trains YOLO11n, then evaluates on the held-out test split.

# %% [markdown]
# ## 1. Colab Setup
#
# In Colab, enable GPU first: Runtime -> Change runtime type -> GPU.

# %%
# In Colab, uncomment these two lines.
# from google.colab import drive
# drive.mount("/content/drive")

# In Colab, uncomment this if ultralytics is missing.
# !pip install ultralytics pyyaml pillow matplotlib pandas

# %% [markdown]
# ## 2. Settings

# %%
from __future__ import annotations

import csv
import json
import random
import shutil
import time
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import yaml
from PIL import Image

try:
    import torch
except Exception:
    torch = None

# Local default. In Colab, change this to your Drive/project folder.
PROJECT_ROOT = Path("/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset")

EXPERIMENT_ROOT = PROJECT_ROOT / "experiments/ml/results/external_vape_aggregated_vape_only"
EXTERNAL_POOL = EXPERIMENT_ROOT / "yolo_pool"

EPOCHS = 3
IMAGE_SIZE = 640
BATCH_SIZE = 8
SEED = 42
MODEL_WEIGHTS = "yolo11n.pt"
DEVICE = "cuda" if torch and torch.cuda.is_available() else "mps" if torch and torch.backends.mps.is_available() else "cpu"

RUN_NAME = f"yolo11n_external_agg_e{EPOCHS}_img{IMAGE_SIZE}_colab"
SPLIT_ROOT = EXPERIMENT_ROOT / "splits/default_70_20_10_colab"
TRAIN_RUN_DIR = EXPERIMENT_ROOT / "yolo_runs" / RUN_NAME
TEST_EVAL_DIR = EXPERIMENT_ROOT / "evaluations" / f"{RUN_NAME}_test"
FIGURE_DIR = EXPERIMENT_ROOT / "report_figures" / RUN_NAME
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

print("Device:", DEVICE)
print("External pool:", EXTERNAL_POOL)
print("Run:", RUN_NAME)

# %% [markdown]
# ## 3. Check Dataset

# %%
images_dir = EXTERNAL_POOL / "images"
labels_dir = EXTERNAL_POOL / "labels"

image_files = sorted(p for p in images_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"})
label_files = sorted(labels_dir.glob("*.txt"))
missing_labels = [p.name for p in image_files if not (labels_dir / f"{p.stem}.txt").exists()]

print("Images:", len(image_files))
print("Labels:", len(label_files))
print("Missing labels:", len(missing_labels))

# %% [markdown]
# ## 4. Box Composition

# %%
objects_per_image = []
bbox_width_percent = []
bbox_height_percent = []
bbox_area_percent = []
classes = Counter()
bad_rows = []

for label_path in label_files:
    rows = [line.split() for line in label_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    objects_per_image.append(len(rows))
    for parts in rows:
        if len(parts) != 5:
            bad_rows.append((label_path.name, " ".join(parts)))
            continue
        cls, _, _, width, height = parts
        width = float(width)
        height = float(height)
        classes[cls] += 1
        bbox_width_percent.append(width * 100)
        bbox_height_percent.append(height * 100)
        bbox_area_percent.append(width * height * 100)

summary = pd.DataFrame(
    [
        ["Images", len(image_files)],
        ["Vape boxes", sum(classes.values())],
        ["Classes", dict(classes)],
        ["Bad rows", len(bad_rows)],
    ],
    columns=["Check", "Value"],
)
display(summary)

fig, axes = plt.subplots(2, 2, figsize=(12, 9))
fig.suptitle("External Vape Dataset: Box Composition", fontsize=15, fontweight="bold")

axes[0, 0].hist(objects_per_image, bins=range(0, max(objects_per_image) + 2), color="#507a5f")
axes[0, 0].set_title("Boxes per image")

axes[0, 1].hist(bbox_area_percent, bins=40, color="#8c6f9f")
axes[0, 1].set_title("BBox area %")

axes[1, 0].hist(bbox_width_percent, bins=40, color="#b36845")
axes[1, 0].set_title("BBox width %")

axes[1, 1].scatter(bbox_width_percent, bbox_height_percent, alpha=0.25, s=14, color="#3e6f8f")
axes[1, 1].set_title("BBox width vs height %")

plt.tight_layout()
box_plot_path = FIGURE_DIR / "external_bbox_composition.png"
plt.savefig(box_plot_path, dpi=220, bbox_inches="tight")
plt.show()
print("Saved:", box_plot_path)

# %% [markdown]
# ## 5. Make Train/Val/Test Split

# %%
def copy_pair(image_path: Path, split: str) -> dict:
    label_path = labels_dir / f"{image_path.stem}.txt"
    out_image = SPLIT_ROOT / split / "images" / image_path.name
    out_label = SPLIT_ROOT / split / "labels" / label_path.name
    out_image.parent.mkdir(parents=True, exist_ok=True)
    out_label.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(image_path, out_image)
    shutil.copy2(label_path, out_label)
    return {"filename": image_path.name, "split": split, "label_file": label_path.name}


if SPLIT_ROOT.exists():
    shutil.rmtree(SPLIT_ROOT)

rng = random.Random(SEED)
shuffled = image_files[:]
rng.shuffle(shuffled)

n = len(shuffled)
n_train = int(n * 0.7)
n_val = int(n * 0.2)

split_map = {
    "train": shuffled[:n_train],
    "val": shuffled[n_train : n_train + n_val],
    "test": shuffled[n_train + n_val :],
}

rows = []
for split_name, split_images in split_map.items():
    for image_path in split_images:
        rows.append(copy_pair(image_path, split_name))

with (SPLIT_ROOT / "split_manifest.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["filename", "split", "label_file"])
    writer.writeheader()
    writer.writerows(rows)

print(Counter(row["split"] for row in rows))

# %% [markdown]
# ## 6. Write Dataset YAML

# %%
dataset_yaml = SPLIT_ROOT / "dataset.yaml"
dataset_config = {
    "path": str(SPLIT_ROOT),
    "train": "train/images",
    "val": "val/images",
    "test": "test/images",
    "names": {0: "vape"},
}

dataset_yaml.write_text(yaml.safe_dump(dataset_config, sort_keys=False), encoding="utf-8")
print(dataset_yaml)
print(dataset_yaml.read_text())

# %% [markdown]
# ## 7. Train YOLO11n

# %%
from ultralytics import YOLO

start = time.perf_counter()
model = YOLO(MODEL_WEIGHTS)
train_result = model.train(
    data=str(dataset_yaml),
    epochs=EPOCHS,
    imgsz=IMAGE_SIZE,
    batch=BATCH_SIZE,
    seed=SEED,
    device=DEVICE,
    project=str(EXPERIMENT_ROOT / "yolo_runs"),
    name=RUN_NAME,
    exist_ok=True,
    workers=2,
)
print(f"Training finished in {(time.perf_counter() - start) / 60:.1f} minutes.")

# %% [markdown]
# ## 8. Plot Validation Metrics

# %%
results_csv = TRAIN_RUN_DIR / "results.csv"
results = pd.read_csv(results_csv)
results.columns = [col.strip() for col in results.columns]

fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(results["epoch"], results["metrics/precision(B)"], marker="o", label="Precision")
ax.plot(results["epoch"], results["metrics/recall(B)"], marker="o", label="Recall")
ax.plot(results["epoch"], results["metrics/mAP50(B)"], marker="o", label="mAP@50")
ax.plot(results["epoch"], results["metrics/mAP50-95(B)"], marker="o", label="mAP@50:95")
ax.set_title("Validation Metrics")
ax.set_xlabel("Epoch")
ax.set_ylabel("Metric")
ax.set_ylim(0, 1)
ax.grid(alpha=0.25)
ax.legend()

metrics_plot_path = FIGURE_DIR / "external_yolo_validation_metrics.png"
plt.savefig(metrics_plot_path, dpi=220, bbox_inches="tight")
plt.show()
print("Saved:", metrics_plot_path)

# %% [markdown]
# ## 9. Evaluate Test Set

# %%
weights = TRAIN_RUN_DIR / "weights/best.pt"
model = YOLO(str(weights))

start = time.perf_counter()
test_result = model.val(
    data=str(dataset_yaml),
    split="test",
    imgsz=IMAGE_SIZE,
    batch=BATCH_SIZE,
    device=DEVICE,
    project=str(EXPERIMENT_ROOT / "evaluations"),
    name=f"{RUN_NAME}_test",
    exist_ok=True,
)
print(f"Test evaluation finished in {(time.perf_counter() - start) / 60:.1f} minutes.")

# %% [markdown]
# ## 10. Test Metrics

# %%
metrics = test_result.results_dict
test_summary = {
    "precision": round(float(metrics["metrics/precision(B)"]), 4),
    "recall": round(float(metrics["metrics/recall(B)"]), 4),
    "mAP50": round(float(metrics["metrics/mAP50(B)"]), 4),
    "mAP50_95": round(float(metrics["metrics/mAP50-95(B)"]), 4),
}

TEST_EVAL_DIR.mkdir(parents=True, exist_ok=True)
(TEST_EVAL_DIR / "eval_summary.json").write_text(json.dumps(test_summary, indent=2), encoding="utf-8")
display(pd.DataFrame(test_summary.items(), columns=["Metric", "Value"]))

# %% [markdown]
# ## 11. Evaluation Figures

# %%
artifact_paths = [
    ("Confusion matrix", TEST_EVAL_DIR / "confusion_matrix.png"),
    ("PR curve", TEST_EVAL_DIR / "BoxPR_curve.png"),
    ("Test labels", TEST_EVAL_DIR / "val_batch0_labels.jpg"),
    ("Test predictions", TEST_EVAL_DIR / "val_batch0_pred.jpg"),
]

fig, axes = plt.subplots(2, 2, figsize=(13, 10))
for ax, (title, path) in zip(axes.flatten(), artifact_paths):
    if path.exists():
        ax.imshow(Image.open(path))
    else:
        ax.text(0.5, 0.5, f"Missing\n{path.name}", ha="center", va="center")
    ax.set_title(title)
    ax.axis("off")

plt.tight_layout()
artifact_grid_path = FIGURE_DIR / "external_yolo_test_artifacts.png"
plt.savefig(artifact_grid_path, dpi=220, bbox_inches="tight")
plt.show()
print("Saved:", artifact_grid_path)

# %% [markdown]
# ## 12. Output Paths

# %%
print("Split:", SPLIT_ROOT)
print("Training:", TRAIN_RUN_DIR)
print("Evaluation:", TEST_EVAL_DIR)
print("Figures:", FIGURE_DIR)
