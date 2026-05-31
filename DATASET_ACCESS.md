# Dataset Access

The GitHub repository contains the UAVape code, documentation, configuration, notebooks, and reproducible pipeline scripts. Large image datasets and generated training artifacts are shared separately as a downloadable archive.

## Dataset Bundle

Download:

[uavape_data_bundle_20260531.zip](https://drive.google.com/file/d/1xDEy4xx3mQRGHUX_BSiAGUCY5eoZyaon/view?usp=sharing)

Expected archive contents:

```text
data/images/
data/synthetic/
data/yolo_export/
data/yolo_export_mixed/
external_datasets/datasets/
```

## How To Restore The Local Dataset

1. Clone the GitHub repository.
2. Download `uavape_data_bundle_20260531.zip`.
3. Move the zip into the repository root.
4. Unzip it there, so the extracted folders merge into the repo like this:

```text
vape-detection-dataset/
  data/
    images/
    synthetic/
    yolo_export/
    yolo_export_mixed/
  external_datasets/
    datasets/
```

On macOS/Linux:

```bash
unzip uavape_data_bundle_20260531.zip -d .
```

After unzipping, the React/FastAPI app should be able to find the local data using the paths in `config/settings.yaml`.

## Why The Dataset Is Separate

The dataset archive is large and mostly binary image data. Keeping it outside Git avoids a slow, heavy Git history while still letting collaborators reproduce the full local project state.

