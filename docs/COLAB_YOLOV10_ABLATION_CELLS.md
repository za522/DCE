# Colab YOLOv10 Training Cells

Copy each cell into Colab in order. This is configured for a sensible first YOLOv10 run:

- Train/val: external vape-only pool + promoted synthetic pool.
- Test: real UAVape held-out batch with positives and hard negatives.
- Class: `0 = vape`.
- Model: `yolov10n.pt` for a first CUDA run. Switch to `yolov10s.pt` after the pipeline works.
- Image size: `960` to preserve small vape objects better than `640`.

Ultralytics supports YOLOv10 through the `ultralytics` package and uses the normal `YOLO(...).train(...)` API for training custom datasets.

## Before Colab

Upload these three folders as zip files into Google Drive under:

```text
MyDrive/uavape_pools/
```

Recommended zip names:

```text
real_test.zip
external_vape_only.zip
promoted_synthetic.zip
```

Expected contents:

| Zip | Source path on Mac | Expected structure inside zip |
|---|---|---|
| `real_test.zip` | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/yolo_export/batch_by_category/test` | `images/`, `labels/` |
| `external_vape_only.zip` | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/experiments/ml/results/external_vape_aggregated_vape_only/yolo_pool` | `images/`, `labels/` |
| `promoted_synthetic.zip` | `/Users/zainahmad/.gemini/antigravity/scratch/vape-detection-dataset/data/archived_runs/clean_slate_20260603_165525/data/synthetic/promoted` | `images/`, `labels/` |

## Cell 1: Runtime Setup

```python
!nvidia-smi
!pip install -q ultralytics pandas pyyaml

from pathlib import Path
import os, random, shutil, zipfile, yaml, json
import pandas as pd

random.seed(42)

WORK = Path("/content/uavape_yolov10")
RAW = WORK / "raw"
DATASET = WORK / "dataset"
RUNS = WORK / "runs"

for p in [RAW, DATASET, RUNS]:
    p.mkdir(parents=True, exist_ok=True)

print("Workspace:", WORK)
```

## Cell 2: Mount Google Drive

```python
from google.colab import drive
drive.mount("/content/drive")

DRIVE_POOLS = Path("/content/drive/MyDrive/uavape_pools")
assert DRIVE_POOLS.exists(), f"Missing folder: {DRIVE_POOLS}"
print("Found:", DRIVE_POOLS)
print([p.name for p in DRIVE_POOLS.iterdir()])
```

## Cell 3: Unzip Pools

```python
ZIP_MAP = {
    "real_test": DRIVE_POOLS / "real_test.zip",
    "external": DRIVE_POOLS / "external_vape_only.zip",
    "synthetic_promoted": DRIVE_POOLS / "promoted_synthetic.zip",
}

def unzip_pool(name, zip_path):
    assert zip_path.exists(), f"Missing zip: {zip_path}"
    out = RAW / name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(out)
    print(name, "->", out)
    return out

POOL_DIRS = {name: unzip_pool(name, path) for name, path in ZIP_MAP.items()}
```

## Cell 4: Find Images/Labels Folders Robustly

```python
IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

def find_pair(root):
    root = Path(root)
    image_dirs = [p for p in root.rglob("images") if p.is_dir()]
    label_dirs = [p for p in root.rglob("labels") if p.is_dir()]
    assert image_dirs, f"No images folder found under {root}"
    assert label_dirs, f"No labels folder found under {root}"
    # Prefer the folder with the most image files.
    images = max(image_dirs, key=lambda p: sum(1 for f in p.iterdir() if f.suffix.lower() in IMG_EXTS))
    labels = max(label_dirs, key=lambda p: sum(1 for f in p.iterdir() if f.suffix.lower() == ".txt"))
    return images, labels

PAIRS = {name: find_pair(path) for name, path in POOL_DIRS.items()}
for name, (images, labels) in PAIRS.items():
    n_img = sum(1 for f in images.iterdir() if f.suffix.lower() in IMG_EXTS)
    n_lab = sum(1 for f in labels.iterdir() if f.suffix.lower() == ".txt")
    n_box = sum(len([line for line in f.read_text().splitlines() if line.strip()]) for f in labels.glob("*.txt"))
    print(f"{name}: {n_img} images, {n_lab} labels, {n_box} boxes")
```

## Cell 5: Build YOLO Train/Val/Test Dataset

This keeps the real UAVape batch as test-only. External and promoted synthetic are split into train/val.

```python
def reset_dir(path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)

for split in ["train", "val", "test"]:
    reset_dir(DATASET / split / "images")
    reset_dir(DATASET / split / "labels")

manifest = []

def copy_item(image_path, label_path, split, source):
    dst_img = DATASET / split / "images" / f"{source}__{image_path.name}"
    dst_lab = DATASET / split / "labels" / f"{source}__{image_path.stem}.txt"
    shutil.copy2(image_path, dst_img)
    if label_path.exists():
        shutil.copy2(label_path, dst_lab)
    else:
        dst_lab.write_text("")
    boxes = sum(1 for line in dst_lab.read_text().splitlines() if line.strip())
    manifest.append({
        "split": split,
        "source": source,
        "image": dst_img.name,
        "label": dst_lab.name,
        "boxes": boxes,
    })

def pool_items(source):
    images_dir, labels_dir = PAIRS[source]
    items = []
    for image_path in sorted(images_dir.iterdir()):
        if image_path.suffix.lower() not in IMG_EXTS:
            continue
        label_path = labels_dir / f"{image_path.stem}.txt"
        items.append((image_path, label_path))
    return items

train_sources = ["external", "synthetic_promoted"]
for source in train_sources:
    items = pool_items(source)
    random.shuffle(items)
    val_count = max(1, int(round(len(items) * 0.10)))
    val_items = items[:val_count]
    train_items = items[val_count:]
    for image_path, label_path in train_items:
        copy_item(image_path, label_path, "train", source)
    for image_path, label_path in val_items:
        copy_item(image_path, label_path, "val", source)

for image_path, label_path in pool_items("real_test"):
    copy_item(image_path, label_path, "test", "real_test")

manifest_df = pd.DataFrame(manifest)
manifest_path = DATASET / "manifest.csv"
manifest_df.to_csv(manifest_path, index=False)

data_yaml = {
    "path": str(DATASET),
    "train": "train/images",
    "val": "val/images",
    "test": "test/images",
    "nc": 1,
    "names": {0: "vape"},
}
yaml_path = DATASET / "uavape_yolov10.yaml"
yaml_path.write_text(yaml.safe_dump(data_yaml, sort_keys=False))

summary = manifest_df.groupby(["split", "source"]).agg(
    images=("image", "count"),
    boxes=("boxes", "sum"),
).reset_index()
print(summary)
print("YAML:", yaml_path)
print("Manifest:", manifest_path)
```

## Cell 6: Sanity Check Empty Labels and Counts

```python
def count_split(split):
    images = list((DATASET / split / "images").glob("*"))
    labels = list((DATASET / split / "labels").glob("*.txt"))
    boxes = sum(len([line for line in f.read_text().splitlines() if line.strip()]) for f in labels)
    return {"split": split, "images": len(images), "labels": len(labels), "boxes": boxes}

pd.DataFrame([count_split(s) for s in ["train", "val", "test"]])
```

## Cell 7: Train YOLOv10

Start with this smoke/real run. If it trains cleanly, increase `epochs` to `80` or switch `model_name` to `yolov10s.pt`.

```python
from ultralytics import YOLO

model_name = "yolov10n.pt"
model = YOLO(model_name)

results = model.train(
    data=str(yaml_path),
    epochs=60,
    imgsz=960,
    batch=-1,
    device=0,
    workers=2,
    patience=15,
    optimizer="auto",
    cos_lr=True,
    close_mosaic=10,
    project=str(RUNS),
    name="yolov10n_external_promoted_realtest_img960",
    seed=42,
    plots=True,
)
```

## Cell 8: Evaluate on the Real Test Set

```python
best = RUNS / "yolov10n_external_promoted_realtest_img960" / "weights" / "best.pt"
assert best.exists(), best

model = YOLO(str(best))
metrics = model.val(
    data=str(yaml_path),
    split="test",
    imgsz=960,
    batch=-1,
    device=0,
    plots=True,
    project=str(RUNS),
    name="eval_real_test",
)

print(metrics)
```

## Cell 9: Save Run Outputs Back to Drive

```python
OUT_DRIVE = Path("/content/drive/MyDrive/uavape_yolov10_runs")
OUT_DRIVE.mkdir(parents=True, exist_ok=True)

archive_name = OUT_DRIVE / "yolov10n_external_promoted_realtest_img960.zip"
if archive_name.exists():
    archive_name.unlink()

shutil.make_archive(str(archive_name).replace(".zip", ""), "zip", RUNS)
print("Saved:", archive_name)
```

## Optional Cell 10: Quick Inference Preview on Real Test Images

```python
preview_dir = DATASET / "test" / "images"
sample_images = sorted(preview_dir.glob("*"))[:12]

pred = model.predict(
    source=[str(p) for p in sample_images],
    imgsz=960,
    conf=0.25,
    save=True,
    project=str(RUNS),
    name="preview_real_test_predictions",
)

print("Preview saved under:", RUNS / "preview_real_test_predictions")
```

## Optional Variant

After the first run, repeat Cell 7 with:

```python
model_name = "yolov10s.pt"
epochs = 80
```

Use the same real test split. That gives a clean model-size ablation: YOLOv10n vs YOLOv10s.
