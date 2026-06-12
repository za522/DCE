# Colab YOLOv10 Real Positive-Only Ablation

Use this for the first clean baseline: train only on real positive UAVape images and test only on held-out real positive UAVape images.

## Drive Setup

Upload these ZIPs to:

```text
MyDrive/uavape_pools/
```

Expected names:

```text
real_train_positive.zip
real_test_positive.zip
```

Each ZIP should contain:

```text
images/
labels/
```

## Cell 1: Install and Setup

```python
!nvidia-smi
!pip install -q ultralytics pandas pyyaml

from pathlib import Path
import random, shutil, zipfile, yaml
import pandas as pd

random.seed(42)

WORK = Path("/content/uavape_yolov10_positive_only")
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
print("Drive pool files:", [p.name for p in DRIVE_POOLS.iterdir()])
```

## Cell 3: Unzip Positive Pools

```python
ZIP_MAP = {
    "train_positive": DRIVE_POOLS / "real_train_positive.zip",
    "test_positive": DRIVE_POOLS / "real_test_positive.zip",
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

## Cell 4: Locate Images and Labels

```python
IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

def find_pair(root):
    root = Path(root)
    image_dirs = [p for p in root.rglob("images") if p.is_dir()]
    label_dirs = [p for p in root.rglob("labels") if p.is_dir()]
    assert image_dirs, f"No images folder found under {root}"
    assert label_dirs, f"No labels folder found under {root}"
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

## Cell 5: Build YOLO Dataset

This splits the training positives into train/val and keeps the held-out positive batch as test.

```python
def reset_dir(path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)

for split in ["train", "val", "test"]:
    reset_dir(DATASET / split / "images")
    reset_dir(DATASET / split / "labels")

manifest = []

def pool_items(source):
    images_dir, labels_dir = PAIRS[source]
    items = []
    for image_path in sorted(images_dir.iterdir()):
        if image_path.suffix.lower() not in IMG_EXTS:
            continue
        label_path = labels_dir / f"{image_path.stem}.txt"
        assert label_path.exists(), f"Missing label: {label_path}"
        items.append((image_path, label_path))
    return items

def copy_item(image_path, label_path, split, source):
    dst_img = DATASET / split / "images" / f"{source}__{image_path.name}"
    dst_lab = DATASET / split / "labels" / f"{source}__{image_path.stem}.txt"
    shutil.copy2(image_path, dst_img)
    shutil.copy2(label_path, dst_lab)
    boxes = sum(1 for line in dst_lab.read_text().splitlines() if line.strip())
    manifest.append({"split": split, "source": source, "image": dst_img.name, "label": dst_lab.name, "boxes": boxes})

train_items = pool_items("train_positive")
random.shuffle(train_items)
val_count = max(1, int(round(len(train_items) * 0.15)))

for image_path, label_path in train_items[val_count:]:
    copy_item(image_path, label_path, "train", "train_positive")

for image_path, label_path in train_items[:val_count]:
    copy_item(image_path, label_path, "val", "train_positive")

for image_path, label_path in pool_items("test_positive"):
    copy_item(image_path, label_path, "test", "test_positive")

manifest_df = pd.DataFrame(manifest)
manifest_df.to_csv(DATASET / "manifest.csv", index=False)

data_yaml = {
    "path": str(DATASET),
    "train": "train/images",
    "val": "val/images",
    "test": "test/images",
    "nc": 1,
    "names": {0: "vape"},
}
yaml_path = DATASET / "uavape_positive_only.yaml"
yaml_path.write_text(yaml.safe_dump(data_yaml, sort_keys=False))

print(manifest_df.groupby(["split", "source"]).agg(images=("image", "count"), boxes=("boxes", "sum")))
print("YAML:", yaml_path)
```

## Cell 6: Train YOLOv10

```python
from ultralytics import YOLO

model = YOLO("yolov10n.pt")

results = model.train(
    data=str(yaml_path),
    epochs=50,
    imgsz=960,
    batch=-1,
    device=0,
    workers=2,
    patience=12,
    optimizer="auto",
    cos_lr=True,
    close_mosaic=10,
    project=str(RUNS),
    name="yolov10n_real_positive_only_img960",
    seed=42,
    plots=True,
)
```

## Cell 7: Evaluate on Held-Out Positive Test Set

```python
best = RUNS / "yolov10n_real_positive_only_img960" / "weights" / "best.pt"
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
    name="eval_positive_test",
)

print(metrics)
```

## Cell 8: Save Results to Drive

```python
OUT_DRIVE = Path("/content/drive/MyDrive/uavape_yolov10_runs")
OUT_DRIVE.mkdir(parents=True, exist_ok=True)

archive_path = OUT_DRIVE / "yolov10n_real_positive_only_img960.zip"
if archive_path.exists():
    archive_path.unlink()

shutil.make_archive(str(archive_path).replace(".zip", ""), "zip", RUNS)
print("Saved:", archive_path)
```

