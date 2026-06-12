# Vape/UAV Detection Method Source Intake

This note records the papers, repositories, and notebooks provided for later granular method extraction. It is an intake inventory only; the detailed end-to-end experiment recipe analysis should be done after user acknowledgement.

## Intake Status

| Source | Local path / URL | Type | Identified focus | Intake status |
| --- | --- | --- | --- | --- |
| `2508.11696v1 (1).pdf` | `/Users/zainahmad/Downloads/2508.11696v1 (1).pdf` | Research paper | Deep-learning CCTV smoking detection in fire-exit zones; YOLOv8/YOLOv11/YOLOv12/custom model; edge-device inference. | PDF readable; title/abstract extracted. |
| `faa1b26b-2de7-4f2b-9494-f51b56eb147b.pdf` | `/Users/zainahmad/Downloads/faa1b26b-2de7-4f2b-9494-f51b56eb147b.pdf` | Research paper | Cigarette detection using YOLO-CD with adaptive multi-scale feature extraction, hybrid downsampling, and deep supervision. | PDF readable; title/abstract extracted. |
| `ntad224 (1).pdf` | `/Users/zainahmad/Downloads/ntad224 (1).pdf` | Research paper | E-cigarette product detection on Instagram/TikTok using object detection; linked to Vassey et al. repository. | PDF readable; title/abstract extracted. |
| `Litter Review Paper.pdf` | `/Users/zainahmad/Downloads/Litter Review Paper.pdf` | Review paper | UAV-based litter detection review; datasets, preprocessing, models, metrics, gaps. | PDF readable; title/abstract extracted; already partially summarised in existing notes. |
| `remotesensing-13-00965-v2.pdf` | `/Users/zainahmad/Downloads/remotesensing-13-00965-v2.pdf` | Research paper | UAVVaste: UAV litter dataset, onboard detection, embedded inference, georeferencing. | PDF readable; title/abstract extracted; already partially summarised in existing notes. |
| Kaggle YOLO12s cigarette/vape notebook | `https://www.kaggle.com/code/izzulhaqmahardika/yolo12s-cigarette-vape-detection` | Notebook | YOLO12s cigarette/vape training and validation workflow. | Page reachable, but notebook cells not exposed through text fetch. Need exported notebook or manual access for granular recipe. |
| `tanviaanand/Vape-Detection` | `https://github.com/tanviaanand/Vape-Detection` | GitHub repo | Vape/smoke/hand YOLOv7 pipeline from videos/screenshots. | README reachable; process and commands visible. |
| `e-cigarette-marketing-ml/e-cigarette-object-detection` | `https://github.com/e-cigarette-marketing-ml/e-cigarette-object-detection` | GitHub repo | Source code and annotation guidelines for Vassey et al. e-cigarette product detector. | README reachable; repo structure and paper link visible. |

## Initial Identification

### CCTV Smoking Detection Paper

Title identified from PDF: **A Deep Learning-Based CCTV System for Automatic Smoking Detection in Fire Exit Zones**.

Initial abstract-level facts: dataset of 8,124 images from 20 scenarios, plus low-light raw samples; YOLOv8, YOLOv11, YOLOv12 and a custom YOLOv8-derived model were evaluated; reported custom-model recall 78.90% and mAP@50 83.70%; edge-device inference was evaluated.

### YOLO-CD Cigarette Detection Paper

Title identified from PDF: **Cigarette detection in diverse environments using YOLO-CD with adaptive multiscale feature extraction**.

Initial abstract-level facts: proposes YOLO-CD for small cigarette detection under complex lighting/environmental interference; method includes adaptive multi-scale feature extraction, hybrid downsampling, and deep supervision with auxiliary branches; reports improved performance over baseline while reducing parameters and computation.

### Vassey et al. E-Cigarette Social Media Detector

Title identified from PDF: **Scalable Surveillance of E-Cigarette Products on Instagram and TikTok Using Computer Vision**.

Initial abstract-level facts: dataset of 6,999 Instagram images with 8 object classes; trained a DyHead object detector with a Swin-Large backbone; evaluated on Instagram/TikTok videos; applied to 14,072 promotional TikTok videos / 10,276,485 frames; reports class-specific mAP values for e-cigarette product components.

### UAV Litter Review Paper

Title identified from PDF: **Litter detection from aerial imagery: a review of UAV-based approaches and deep learning techniques**.

Initial abstract-level facts: systematic review of UAV litter datasets, preprocessing techniques, architectures, metrics, and gaps; compares four UAV datasets and five non-UAV datasets; emphasises lack of standardised protocols and need for more in-the-wild UAV-acquired datasets.

### UAVVaste Paper

Title identified from PDF: **Autonomous, Onboard Vision-Based Trash and Litter Detection in Low Altitude Aerial Images Collected by an Unmanned Aerial Vehicle**.

Initial abstract-level facts: proposes low-cost UAV system for detecting and localising litter from low-altitude imagery; introduces dedicated dataset; evaluates embedded devices for onboard inference; connects detections to global map coordinates for pickup planning.

### `tanviaanand/Vape-Detection`

Initial repo facts: collected data from videos; used 300 videos and 826 unique screenshots; annotated with LabelImg for `vape`, `hand`, and `smoke`; used YOLOv7; README shows training/inference commands including image size 640, batch size 16, 300 epochs, freeze 50, and inference confidence 0.6.

### Vassey Repository

Initial repo facts: repository contains annotation guidelines and source code for the Vassey et al. paper; trained weights are linked on HuggingFace; repo folders include annotation, data, envs, models, and notebooks.

## Next Analysis To Perform After Acknowledgement

For each source, extract a concise method-recipe table:

| Field | Extract if available |
| --- | --- |
| Aim/task | Detection target and deployment context. |
| Data source | How images/videos were collected. |
| Dataset size | Images, videos, frames, annotations, classes. |
| Annotation method | Tool, class taxonomy, bbox/mask/other format. |
| Split | Train/validation/test ratios or protocol. |
| Preprocessing | Resizing, tiling, frame sampling, filtering, deduplication. |
| Augmentation | Rotation, blur, brightness, colour, mosaic, copy-paste, etc. |
| Model(s) | Architecture and pretrained weights. |
| Training recipe | Epochs, batch size, image size, optimizer, LR, freeze, hyperparameters. |
| Tuning method | Manual ablation, hyperparameter search, architecture comparison, confidence thresholding. |
| Evaluation | Metrics and test protocol. |
| Deployment | Edge hardware, FPS, quantisation, model size if relevant. |
| Useful lesson for UAVape | What to adopt, avoid, or cite. |

