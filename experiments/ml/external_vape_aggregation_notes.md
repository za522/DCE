# External Vape-Only Dataset Aggregation Notes

Date: 2026-05-31

## Purpose

Three external COCO datasets were added from the Downloads folder and converted into a single vape-only YOLO pool for the wider detection methodology.

This pool is separate from UAVape's real human-reviewed COCO annotations. It is intended for later experiment variants such as:

- real only
- real + synthetic
- real + external
- real + synthetic + external

The single-class detector target is:

```text
0 = vape
```

## Sources

### Cigarette Vape Detection.coco

Path:

```text
/Users/zainahmad/Downloads/Cigarette Vape Detection.coco
```

COCO categories:

- `0`: cigarette-vape-4Yyb
- `1`: cigarette
- `2`: vape

Processing rule:

- kept category `2` only
- dropped cigarette annotations
- images with at least one vape annotation were retained
- images with cigarette and vape annotations were retained, but marked as mixed in the manifest

### vape.coco

Path:

```text
/Users/zainahmad/Downloads/vape.coco
```

COCO categories:

- `0`: vapes
- `1`: Novo 3

Processing rule:

- kept category `1` as vape
- remapped to single YOLO class `0`

### Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco

Path:

```text
/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco
```

COCO categories:

- `0`: Vape_smoke_Manual_Val_Fix
- `1`: Cigarette
- `2`: Person
- `3`: Vape

Processing rule:

- kept category `3` only
- dropped cigarette and person annotations
- images with at least one vape annotation were retained
- exact duplicate image files already present from earlier external sources were skipped
- images with dropped non-vape annotations were retained, but marked as mixed in the manifest

## Output

Generated YOLO pool:

```text
experiments/ml/results/external_vape_aggregated_vape_only/yolo_pool/
```

Files written:

- `images/`: copied external images with ASCII-safe generated filenames
- `labels/`: YOLO labels, remapped to class `0 = vape`
- `dataset.yaml`: YOLO dataset config
- `manifest.csv`: per-image provenance, original filename, dropped classes, and decision
- `summary.json`: aggregate counts and processing summary

This output is generated experiment data and should not be merged into `data/annotations/coco_master.json`.

Current folder size:

```text
272 MB
```

## Current Counts

Combined output:

- kept images: 2,906
- kept vape boxes: 4,438
- exact duplicates skipped: 38
- missing images after Unicode filename normalization: 0
- mixed images kept and flagged: 148

Source breakdown:

| Source | Kept images | Kept vape boxes | Notes |
|---|---:|---:|---|
| Cigarette Vape Detection.coco | 2,720 | 4,138 | 53 cigarette boxes dropped; 35 mixed images flagged |
| vape.coco | 53 | 130 | 5 images skipped because they had no kept vape annotation |
| Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco | 133 | 170 | 151 non-vape boxes dropped; 113 mixed images flagged; 38 exact duplicates skipped |

## Filename Normalisation

Some source filenames contained Korean, Thai, spaces, or punctuation. The generated pool uses ASCII-safe filenames of the form:

```text
source_name_000001_hash.ext
```

The original filename is preserved in `manifest.csv`.

## Deduplication

Deduplication uses exact image-byte MD5 hashes. If the same image bytes appear twice, the first copy is kept and later copies are marked as `duplicate_skipped`.

This does not catch near-duplicates or resized duplicates. That can be added later if needed with perceptual hashing, but exact dedupe is safer for a first pass because it will not accidentally remove visually similar but genuinely different samples.

## Rebuild Command

```bash
PYTHONPYCACHEPREFIX=/private/tmp/uavape_pycache .venv/bin/python experiments/ml/scripts/build_external_vape_only_pool.py \
  --source "cigarette_vape_detection=/Users/zainahmad/Downloads/Cigarette Vape Detection.coco:2" \
  --source "vape_novo3=/Users/zainahmad/Downloads/vape.coco:1" \
  --source "vape_smoke_manual_val_fix=/Users/zainahmad/Downloads/Vape_smoke_Manual_Val_Fix-Forked on 5-30-2026.coco:3" \
  --out experiments/ml/results/external_vape_aggregated_vape_only/yolo_pool \
  --force
```

## Later Use In Single-Class Assembly

This pool can be included in the final single-class vape experiment assembly as an external pool:

```bash
.venv/bin/python experiments/ml/scripts/assemble_single_class_yolo_dataset.py \
  --variant real_synthetic_external \
  --include-real \
  --include-synthetic \
  --external-pool external_vape_aggregated=experiments/ml/results/external_vape_aggregated_vape_only/yolo_pool:0 \
  --non-real-train-only \
  --force
```

Using `--non-real-train-only` keeps external/synthetic data out of validation and test, so the final evaluation remains closer to the real UAVape target distribution.
