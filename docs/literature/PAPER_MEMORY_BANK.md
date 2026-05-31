# UAVape Paper Memory Bank

Purpose: this file is a query-ready memory bank for papers that are important to the UAVape dissertation. It is not a polished literature review chapter. It records what each paper does, how each section is structured, the key claims and findings, and how the paper can be used when writing UAVape.

Companion paper bank:

- `docs/literature/LITTER_MANAGEMENT_SYSTEM_PAPERS.md` covers coastal governance intelligence and long-term UAV beached-litter monitoring papers. Use it for cleanup mapping, heatmaps, geospatial monitoring, stakeholder decision support, and high-level litter-management workflow framing.

Use this file to answer questions such as:

- What did UAVVaste argue in its introduction?
- What did the UAV litter review identify as the main gaps?
- What datasets did the review compare?
- What evaluation methods and metrics did prior work use?
- How does UAVape differ from UAVVaste and the wider UAV litter literature?

Source PDFs analysed:

- `/Users/zainahmad/Downloads/remotesensing-13-00965-v2.pdf`
- `/Users/zainahmad/Downloads/Litter Review Paper.pdf`

Important: keep the original PDFs for citation checking. This document is an analysis and memory aid, not a substitute for final citation verification.

## Paper 1: UAVVaste

Full title: `Autonomous, Onboard Vision-Based Trash and Litter Detection in Low Altitude Aerial Images Collected by an Unmanned Aerial Vehicle`

Authors: Marek Kraft, Mateusz Piechocki, Bartosz Ptak, Krzysztof Walas

Publication: Remote Sensing, 2021, 13, 965

Source file: `/Users/zainahmad/Downloads/remotesensing-13-00965-v2.pdf`

### One-line summary

UAVVaste presents a low-altitude UAV litter detection system that combines a new UAV aerial rubbish dataset, CNN object detection, onboard embedded inference tests, and geometric georeferencing to place detected litter on a map for pickup planning.

### What the paper is trying to do

The paper is not just a dataset paper and not just a model comparison. Its structure is closer to an end-to-end prototype study:

1. Establish litter as an ecological, aesthetic, economic, and social problem.
2. Argue that manual litter pickup is tedious and inefficient over large areas.
3. Propose UAV patrol as a scalable monitoring method.
4. Identify aerial litter detection as difficult because objects are small and UAV compute is constrained.
5. Introduce UAVVaste as a domain-specific UAV litter dataset.
6. Train and evaluate object detectors on the dataset.
7. Test embedded compute platforms for onboard inference.
8. Convert detections into approximate map coordinates for pickup planning.

### High-level paper structure

| Section | What it does | Key insight for UAVape |
|---|---|---|
| Abstract | States the problem, proposed UAV solution, dataset, model testing, embedded hardware testing, and mapping output. | Good example of linking perception to operational cleanup planning without claiming robotic pickup. |
| 1. Introduction | Builds the case for UAV litter detection and reviews object detection, embedded inference, UAV constraints, and prior UAV/litter work. | Useful model for framing UAVape as upstream infrastructure: data, detection, and mapping readiness. |
| 2. Materials and Methods | Introduces UAVVaste dataset, UAV hardware, compute platforms, model variants, transfer learning, anchor adaptation, camera calibration, and georeferencing equations. | Strong reference for how to describe a dataset plus detection-to-map pipeline. |
| 3. Results | Reports COCO-style detection metrics and embedded inference speed across models and precision formats. | Strong basis for UAVape metrics: mAP@50, mAP@50:95, size-specific AP/recall, FPS, deployment trade-offs. |
| 4. Discussion | Interprets model/hardware trade-offs, small-object issues, cluster usefulness, tiling/high-resolution needs, and privacy/safety concerns. | Useful for arguing that operational usefulness is not identical to aggregate mAP. |
| 5. Conclusions | Summarises the system and names future work: dataset expansion, synthetic augmentation, OpenLitterMap integration, small-object methods, tiling/high-resolution inference, anchor estimation. | Very relevant to UAVape future work and scope boundary. |

### Abstract: key points

- Litter is presented as ecological, aesthetic, and social problem.
- Manual localization and pickup is tiresome and time-consuming.
- The proposed solution is low-cost UAV-based localization of trash/litter in low-altitude imagery.
- Detection is performed in images and placed on a global map using onboard sensors.
- The detector uses deep convolutional neural networks.
- A dedicated dataset is collected and annotated because the task is domain-specific.
- The paper evaluates embedded devices for onboard inference.
- Outputs include accuracy and processing speed, with recommendations for model and hardware.
- The system is positioned as enabling automated pickup planning, not necessarily autonomous pickup.

### Introduction: detailed section memory

What UAVVaste says in the introduction:

- Public littering is persistent despite awareness campaigns.
- Litter has economic, aesthetic, ecological, and social impacts.
- Littering can be self-perpetuating: littered environments attract more littering, while cleaner environments discourage it.
- Public litter removal is still mostly manual.
- Manual pickup is tedious, time-consuming, and inefficient for large areas.
- UAVs can observe terrain from above, move quickly, and cover large areas.
- Aerial object detection is harder than ordinary object detection because objects are relatively small in the image.
- UAVs are edge devices if processing is performed onboard.
- Onboard inference creates constraints around compute power, size, weight, power consumption, and real-time capability.
- The paper's first contribution is UAVVaste, a dataset of 772 images and around 3716 annotations of rubbish in urban and natural environments.
- UAVVaste is inspired by TACO but differs because TACO objects are larger and shot from a near-earth/ground perspective.
- UAVVaste is released in COCO format with bounding boxes and segmentation masks.
- The second contribution is an "eye in the sky" sensor that detects waste and places it on a map using GPS.
- The third contribution is evaluation of embedded computational platforms for onboard deployment.
- The introduction gives a compact review of object detection development:
  - classical handcrafted features;
  - RCNN/Fast R-CNN/Faster R-CNN;
  - YOLO as a real-time single-stage detector;
  - EfficientDet as a high-accuracy family;
  - YOLOv4 as a speed/accuracy trade-off.
- It then reviews embedded AI constraints:
  - streaming high-resolution video to a base station can limit deployment;
  - onboard processing is practical but hardware-constrained;
  - reduced precision, quantization, accelerators, and model compression matter.
- It situates the work against UAV datasets mostly focused on people or vehicles, not litter.
- It notes prior marine/coastal litter UAV work, but emphasises that existing solutions are either human-reviewed, cloud-based, underwater/water-body-focused, or small in size.

How UAVape can use this:

- UAVape can echo the logic that litter detection is operationally valuable only if detection is connected to localization and pickup planning.
- UAVape can contrast itself: UAVVaste targets generic rubbish, while UAVape targets disposable vape litter as hazardous micro-e-waste.
- UAVape can adopt the same caution: field deployment, edge inference, georeferencing, and cleanup are connected but should not be overclaimed if not implemented.

### Materials and Methods: detailed section memory

Dataset:

- UAVVaste is introduced because common object detection datasets such as COCO do not match aerial litter object size distributions.
- TACO is relevant but mostly ground-perspective and contains larger apparent objects than UAVVaste.
- UAVVaste objects are often very small in image area.
- The paper compares relative object size distributions between TACO and UAVVaste to show domain shift.
- The dataset is public and intended to support automated UAV trash detection/localization research.

System hardware:

- UAV uses Pixhawk 2 autopilot, IMU/compass, Here2 GPS/GNSS, and barometric altimeter.
- The UAV follows programmed waypoint patrol missions.
- It uses a downward-facing camera, held by a gimbal.
- A computational platform performs onboard visual processing.

Embedded platforms evaluated:

- Nvidia Xavier NX:
  - high-performance embedded SoC;
  - ARM CPU, Volta GPU, CUDA cores, tensor cores, NVDLA;
  - more flexible and powerful.
- Google Coral USB TPU:
  - edge TPU accelerator;
  - inference-only;
  - 8-bit quantized models;
  - limited model compatibility but low power and low cost.
- Intel Neural Compute Stick 2:
  - Myriad X VPU;
  - OpenVINO support;
  - FP16 conversion.
- Raspberry Pi 4:
  - used as host for USB accelerators and CPU baseline.

Models and training:

- Tested SSD MobileNetV2, YOLOv3, YOLOv4, YOLOv4-CSP, YOLOv4-tiny variants, EfficientDet-d1/d3.
- Models were trained using COCO-pretrained weights, then fine-tuned on UAVVaste.
- Anchor boxes were adapted using k-means clustering with IoU, because COCO anchor dimensions differ from UAVVaste small aerial objects.
- TensorRT was used for Nvidia Xavier NX optimization in FP32, FP16, and INT8 where possible.
- OpenVINO was used for Neural Compute Stick 2.
- Coral required compatible quantized TensorFlow Lite style models.

Georeferencing:

- Camera calibration is required because detections are converted from image coordinates to world coordinates.
- The paper assumes the camera points vertically down in nadir orientation.
- Uses camera field of view, altitude, image dimensions, and detection offset from image centre to estimate displacement on the ground.
- UAV GPS/GNSS gives the centre point under the UAV; object location is computed relative to this.
- Accuracy depends heavily on altitude measurement and sensor accuracy.
- The paper argues meter-level error may still be sufficient for human pickup, but high-precision autonomous pickup would require better sensors and navigation.

How UAVape can use this:

- Use UAVVaste as a benchmark for connecting detection to map/task outputs.
- Use its georeferencing section as conceptual support for UAVape's future cleanup mapping layer.
- Use anchor adaptation and small-object distribution as justification for image-size, tiling, and small-object evaluation in UAVape.

### Results: detailed section memory

Metrics used:

- M1: mAP@50, treated as the main detection quality metric because approximate overlap is enough for map placement.
- M2: COCO-style mAP averaged over IoU thresholds from 0.5 to 0.95.
- M3/M4/M5: size-specific AP for small, medium, and large objects.
- M6/M7/M8: corresponding recall values for size categories.

Core model findings:

- YOLOv4 FP32 achieved the strongest main accuracy result:
  - mAP@50 = 0.785
  - mAP@50:95 = 0.476
  - small-object mAP@50:95 = 0.282
- YOLOv4 FP16 was almost identical:
  - mAP@50 = 0.784
  - mAP@50:95 = 0.473
- YOLOv3 FP32 was weaker:
  - mAP@50 = 0.694
  - mAP@50:95 = 0.342
- EfficientDet-d3 had strong recall but more false positives:
  - mAP@50 = 0.751
  - mAP@50:95 = 0.440
- YOLOv4-CSP underperformed the base YOLOv4 on this dataset, showing that rankings from COCO do not necessarily transfer to aerial litter.
- Tiny YOLOv4 variants performed surprisingly well on mAP@50 but lost recall, especially for some size categories.
- Straight INT8 quantization often caused severe accuracy degradation and sometimes unusable results.

Embedded performance findings:

- Nvidia Xavier NX was the most flexible platform.
- YOLOv4 FP16 on Xavier NX achieved a strong accuracy/speed balance.
- FP16 gave large speedups with little accuracy loss.
- INT8 was faster but harmed accuracy too much without further optimisation.
- USB accelerators are lower cost and lower power but more limited in model compatibility and/or speed.
- CPU-only inference on Raspberry Pi/Xavier CPU was too slow for heavier models.

How UAVape can use this:

- Report both accuracy and deployment-style metrics later: precision, recall, mAP@50, mAP@50:95, FPS, model size.
- Use UAVVaste as evidence that mAP@50 alone is not enough; small-object AP/recall matters.
- Use the COCO-to-domain transfer and anchor adaptation as a model for UAVVaste-to-UAVape transfer experiments.

### Discussion: detailed section memory

Main interpretation:

- Xavier NX provides the best flexibility and headroom.
- YOLOv4 on Xavier NX gives near-real-time performance with good accuracy.
- Raspberry Pi plus USB accelerators can be attractive where low cost and low power matter, but accuracy/model compatibility trade-offs are significant.
- The paper discusses qualitative predictions, including cases where the detector distinguishes litter from visually similar stones.
- Litter often appears in clusters. Missing or adding detections within a cluster can harm metric scores but may not harm practical cleanup usefulness, because a human cleaner sent to the cluster would still find the litter.
- This is an important operational point: standard detection metrics may not perfectly capture cleanup value.
- The paper estimates that a modest FPS could cover a meaningful area during a UAV mission, but faster inference helps if detections are repeated/aggregated or if high-resolution images are tiled.
- Higher altitude requires higher sensor resolution or image tiling to preserve object pixel size.
- Privacy and safety are explicitly noted because high-resolution aerial monitoring can be sensitive.
- Autonomous onboard processing can reduce need to transmit/store imagery, but communication/software hijacking and UAV safety still matter.

How UAVape can use this:

- Strong support for UAVape's argument that model output must be interpreted through operational usefulness, not only mAP.
- Supports future cleanup mapping and tasking: evidence clusters, heatmaps, map points, and task lists may matter more to stakeholders than single-box perfection.
- Supports caution around privacy, field deployment, and UAV operations.

### Conclusion: detailed section memory

The paper concludes that:

- It presented a low-cost UAV-based automated litter detection system.
- It uses off-the-shelf components.
- The detector uses an onboard calibrated camera and deep neural network.
- GPS/GNSS, altimeter, and compass readings support map placement.
- The map accuracy is enough for pickup planning.
- A dedicated dataset was created due to lack of domain-specific UAV litter data.
- Embedded inference platforms were evaluated so practical hardware decisions can be made.

Future work:

- Expand the dataset for more variety.
- Generate synthetic data by pasting/blending objects into UAV background images.
- Consider integration with OpenLitterMap.
- Develop methods better suited to small-object detection.
- Use high-resolution images without downscaling by dividing images into parts and running multiple inferences.
- Investigate anchor point size estimation because some models showed unexpected recall behaviour.

### UAVVaste: key takeaways for UAVape

- UAVVaste is the closest generic UAV litter baseline for UAVape.
- It is generic rubbish, not vape-specific hazardous micro-e-waste.
- It demonstrates the same overall operational chain UAVape wants to discuss later:
  - UAV imagery -> detection -> georeferenced map points -> pickup planning.
- It validates using COCO-style metrics and COCO-pretrained transfer learning.
- It shows small aerial litter is a distribution-shift problem compared with COCO/TACO.
- It supports UAVape's decision to treat dataset construction as a core contribution.
- It shows why failure modes and dataset structure matter: object size, background, altitude, illumination, clustering, and field conditions all affect detection.

### UAVVaste: concise answer bank

If asked "what did UAVVaste write in its intro/lit review?", answer:

- Litter remains a serious ecological, aesthetic, economic, and social problem.
- Manual litter pickup is still the normal method and is tedious, time-consuming, and inefficient over large areas.
- UAVs are attractive because they can cover large areas quickly from above.
- Aerial litter detection is harder than ordinary object detection because litter appears very small in images.
- Onboard UAV inference is constrained by compute, size, weight, power, and real-time needs.
- Existing object detection has moved from handcrafted features to CNNs, RCNN families, YOLO, EfficientDet, and other modern detectors.
- Edge inference requires accelerators, quantization, model compression, and careful speed/accuracy trade-offs.
- Existing UAV datasets often focus on people/vehicles, not litter.
- Existing litter datasets such as TACO are useful but ground-perspective, with larger apparent objects.
- UAVVaste is introduced to fill the lack of domain-specific aerial rubbish data.
- The paper contributes a UAV litter dataset, an onboard detection/georeferencing system, and embedded hardware evaluation.

If asked "what did UAVVaste prove or find?", answer:

- It showed UAV aerial litter detection can be performed using deep object detectors and onboard/embedded hardware.
- YOLOv4 performed best overall in detection accuracy on UAVVaste.
- FP16 inference gave major speed benefits with little accuracy loss.
- INT8 quantization was not automatically safe and could seriously reduce accuracy.
- Xavier NX was the most flexible platform.
- Small object detection remained difficult and benefited from high-resolution/tiling considerations.
- Detections can be mapped approximately using UAV GPS, altitude, camera FOV, and image geometry.
- Practical cleanup usefulness may not map perfectly to object detection metrics, especially for litter clusters.

## Paper 2: UAV litter detection review

Full title: `Litter detection from aerial imagery: a review of UAV-based approaches and deep learning techniques`

Authors: Matthias Bartolo, Gabriel Hili, Dylan Seychell, Matthew Montebello, Carl J. Debono, Saviour Formosa, Konstantinos Makantasis

Publication: Multimedia Tools and Applications, 2026

Source file: `/Users/zainahmad/Downloads/Litter Review Paper.pdf`

### One-line summary

This review synthesises UAV-based litter detection work, public litter datasets, computer vision methods, preprocessing, georeferencing, edge processing, video gaps, and future directions, arguing that the field lacks standardised datasets, protocols, and practical end-to-end litter management integration.

### What the paper is trying to do

The review is designed to give a field-level map for researchers entering UAV-based litter detection. It:

1. Defines the environmental and operational problem.
2. Reviews object detection fundamentals and metrics.
3. Defines litter management as a pipeline: monitoring, detection, georeferencing, collection.
4. Compares nine public litter datasets, including four UAV datasets.
5. Reviews computational techniques used in prior studies.
6. Identifies future work around data, models, altitude, video, standardisation, and prototypes.

### High-level paper structure

| Section | What it does | Key insight for UAVape |
|---|---|---|
| Abstract | States the systematic review scope: datasets, UAV methods, DL models, evaluation metrics, and lack of standard protocols. | Directly supports UAVape's dissertation gap: fragmented datasets and inconsistent methods. |
| 1. Introduction | Frames litter pollution, UAV/AI opportunity, UAV-specific challenges, review gap, methodology, contributions, and structure. | Useful for UAVape's literature-review argument chain. |
| 2. Background | Explains object detection, evaluation metrics, UAV terminology, and litter management pipeline. | Gives language for metrics and the detection-to-cleanup workflow. |
| 3. Litter detection datasets | Compares non-UAV and UAV datasets, then discusses preprocessing, georeferencing, on-device processing, video detection, model evaluation, and dominant models. | Main source for dataset fragmentation and benchmark comparison. |
| 4. Future work | Proposes future priorities: larger diverse UAV datasets, in-the-wild data, video, unified taxonomy, multimodal sensing, altitude/GSD, modern models, and prototype systems. | Closely aligned with UAVape's dataset engine and future tasking layer. |
| 5. Conclusion | Summarises dataset/method fragmentation and calls for diverse UAV-centric datasets, standard benchmarks, and practical integration. | Strong final evidence for why UAVape's pipeline matters. |

### Abstract: key points

- Litter pollution remains a major environmental issue.
- Automated monitoring is attractive because detection over large areas is hard manually.
- UAVs and deep learning are promising but face small-object and diversity challenges.
- The review uses Google Scholar and backward reference expansion to identify studies and datasets.
- It analyses nine public datasets:
  - UAV: BDW, UAVVaste, HAIDA, SODA;
  - non-UAV: TrashNet, TACO, MJU-Waste, PlastOPol, ZeroWaste.
- It examines datasets, preprocessing, model architectures, and evaluation metrics.
- The field lacks standardised protocols.
- Future work should create more public in-the-wild UAV datasets and use newer model architectures to address limitations.

### Introduction: detailed section memory

What the review says:

- Litter pollution is persistent and worsened by urbanisation, population growth, tourism, and inadequate waste management.
- Litter damages natural and urban environments.
- It has ecological, economic, and health impacts.
- Municipal waste figures do not fully capture illegally dumped/improperly disposed litter.
- Plastic litter harms wildlife through ingestion and entanglement.
- Microplastics enter soil, water, and food systems.
- Conventional litter management is human-labour intensive, logistically demanding, inefficient, and costly.
- AI and computer vision are promising because they can automate detection/classification.
- UAVs can scan large areas and gather aerial imagery for model analysis.
- However, practical AI litter detection systems are not yet fully integrated into cleanup operations.

UAV-specific challenges named in the introduction:

- Data must match the deployment site.
- Weather, time of day, and climatic conditions affect imagery.
- UAV images can include glare and lens artefacts.
- Real-world litter is deformed, obstructed, occluded, and hard to reproduce artificially.
- Sensors/cameras must fit on UAV hardware.
- Scaling to wider survey areas may require industrial-grade equipment.
- Real-time UAV processing requires lightweight models or connectivity to remote compute.
- Legal, ethical, and regulatory issues affect UAV operations and privacy.

Review gap:

- Existing object detection reviews do not address UAV-based litter-specific constraints.
- Existing UAV/litter studies exist, but no unified survey had pulled together datasets, UAV hardware, preprocessing, georeferencing, models, and evaluation.

Motivation:

- The review aims to support researchers wanting to build UAV-based litter detection models.
- It covers object detection fundamentals, UAV hardware, public datasets, georeferencing, preprocessing/post-processing, and model architecture considerations.

Key contributions:

- Background in object detection.
- Commonly used commercial drones table.
- Analysis of nine public litter datasets.
- Performance analysis across model architectures.
- Term/concept of Litter Management Systems.
- Strategies used by studies to build AI models.
- Future areas needing research.

### Background: detailed section memory

Object detection:

- The paper defines detection as classification plus localization.
- Desired output is a bounding box and class label.
- Main challenges:
  - complex backgrounds and interference;
  - scale variability;
  - object occlusion;
  - class imbalance and dataset bias;
  - small-object detection.

Object detection trends:

- Earlier approaches used handcrafted features such as HOG, SIFT, ORB.
- These were combined with traditional machine learning such as SVMs or AdaBoost.
- CNNs reduced manual feature engineering and improved accuracy.
- Modern detectors include one-stage methods such as YOLO/SSD and two-stage methods such as Faster R-CNN/Mask R-CNN.
- Transformer and attention-based approaches are increasingly important.

Evaluation metrics:

- Uses IoU to compare predicted and ground truth boxes.
- Defines true positives, false positives, and false negatives.
- Explains precision, recall, F1, AP, and mAP.
- These metrics give a foundation for UAVape's evaluation plan.

Litter management solutions:

- The paper introduces a broader pipeline with four main steps:
  - Monitoring;
  - Detection;
  - Georeferencing;
  - Collection.
- Monitoring can be human patrols, CCTV, satellite imagery, or UAV surveys.
- UAVs help because they cover 3D terrain and difficult areas.
- Detection is where AI helps, but human perception remains strong and human-in-the-loop validation is valuable.
- Georeferencing is needed when the person detecting litter is not the person collecting it.
- GPS coordinates become important for cleanup crews, especially in natural areas and for small items.
- Collection is the hardest automation step; robotic pickup remains far more difficult than detection.
- Legal and ethical concerns matter, especially private property, data privacy, and UAV regulations.
- Human-in-the-loop systems are recommended because humans remain flexible open-vocabulary detectors and can validate edge cases.

UAV terminology:

- Ground Sampling Distance (GSD): ground area represented by each image pixel.
- Orthomosaic: composite corrected aerial image built from multiple UAV images.
- Frontal/lateral overlap: image overlap needed for stitching and coverage.
- Nadir: camera points straight down, common for mapping and surveying.
- Above Ground Level (AGL): UAV height relative to terrain.
- Georeferencing: projecting image detections to real-world coordinates using UAV/camera geometry.

### Dataset section: detailed memory

The review compares nine public datasets.

#### Non-UAV datasets

TrashNet:

- Controlled image classification dataset.
- 2,527 images.
- Classes: glass, paper, metal, plastic, cardboard, trash.
- Images taken indoors on clean background.
- Not detection-ready in original form.
- Useful mainly as early waste classification context or weak pretraining/reference.

TACO:

- Natural in-the-wild ground-level litter scenes.
- 1,500 annotated images and 4,784 instances in initial release.
- 60 categories arranged in 28 super-categories.
- Polygon masks support instance segmentation.
- Supports single-class or multi-class configurations.
- Useful for natural-scene litter, segmentation, taxonomy comparison, and Transplanter-style augmentation.
- Not UAV-specific.

MJU-Waste:

- Non-UAV RGB-D waste segmentation dataset.
- 2,475 annotated images and 2,525 instances in the review.
- Single class: waste.
- Includes masks and depth maps from Microsoft Kinect RGB-D camera.
- Controlled indoor setting.
- Useful for segmentation/depth comparison, not direct UAV transfer.

PlastOPol:

- Outdoor natural cluttered litter detection dataset.
- 2,418 images and 5,300 annotated instances.
- Single class: litter.
- Bounding box annotations.
- Real-world outdoor backgrounds with lighting, occlusion, and clutter.
- Useful for outdoor clutter comparison.

ZeroWaste:

- Industrial material recovery facility conveyor-belt dataset.
- 10,715 annotated images and 27,744 instances.
- Classes: cardboard, soft plastic, rigid plastic, metal.
- Polygon masks for detection/segmentation.
- Derived from high-frame-rate conveyor video.
- Strong domain-shift case: industrial top-down waste, not outdoor UAV litter.

#### UAV datasets

BDW / UAV-BD:

- UAV plastic bottle detection dataset.
- 25,407 annotated images and 34,791 instances.
- One class: plastic bottle.
- Captured from 10 to 30 m AGL.
- Uses oriented bounding boxes.
- Useful for small-object UAV detection and OBB annotation comparison.

UAVVaste:

- UAV generic litter/rubbish dataset.
- 772 images and 3,716 annotations in the review.
- Single class: rubbish/litter.
- COCO-style bounding boxes, with segmentation polygons in source paper/dataset.
- Objects often occupy less than 1 percent of image area.
- Uses georeferencing by combining altitude, camera FOV, and UAV GPS.
- Closest generic UAV litter baseline for UAVape.

HAIDA:

- UAV/aerial marine/coastal trash dataset.
- 1,319 annotated images, 6,475 instances, plus 456 no-litter images.
- Classes: garbage and bottles/plastic.
- Low-altitude UAV imagery, 1 to 10 m AGL.
- Includes georeferencing logic in the related system.
- Useful for marine/coastal UAV monitoring comparison.

SODA:

- UAV small-object litter dataset from Malta.
- 829 annotated images and 6,719 objects.
- Six classes: drink can, clear plastic bottle, glass bottle, other plastic bottle, drink carton, glass jar.
- Uses polygon annotations.
- Images collected across 24 flight campaigns at 1 to 30 m AGL.
- Strong relevance to UAVape because it focuses on UAV small-object litter and altitude variation.

### Dataset summary/discussion: key findings

The review argues that public litter datasets are fragmented by:

- UAV vs non-UAV viewpoint.
- Ground-level vs aerial perspective.
- Controlled vs in-the-wild conditions.
- Classification vs detection vs segmentation.
- Bounding boxes vs polygons vs masks vs OBB.
- Single-class vs multi-class taxonomy.
- Altitude and object size.
- Environment: indoor, industrial, urban, rural, coastal, marine.
- Availability of metadata such as altitude, lighting, weather, GPS, and environmental conditions.

Important points:

- Non-UAV datasets can support transfer learning or augmentation but do not directly solve UAV aerial litter detection.
- TrashNet is classification-only and controlled.
- TACO is rich and natural but not aerial.
- UAV datasets are closer but still vary strongly in taxonomy, altitude, annotation format, and geography.
- UAVVaste and some other UAV datasets use a single generic litter class, which limits fine-grained analysis.
- SODA's altitude-aware setup and polygon annotations make it especially relevant for small-object UAV work.
- Cross-dataset generalisation remains difficult.
- Domain adaptation, synthetic-to-real transfer, style transfer, and scale-aware training are future needs.

### Computational techniques: detailed memory

Data preprocessing:

- Annotation formats matter.
- Horizontal bounding boxes are easy but include background noise around irregular litter.
- OBBs can better localise long/thin rotated objects such as bottles.
- Polygons reduce background inclusion and support segmentation.
- Masks are more precise but slower to annotate.
- Some studies mask known false-positive regions before inference, but this adds complexity.

Augmentation:

- Useful because litter is deformed, occluded, fragmented, transparent, and found in varied backgrounds.
- TACO's Transplanter can transplant litter instances into new backgrounds.
- Rotation augmentation is important because UAV yaw/object orientation is arbitrary.
- Random cropping and erasing simulate partial occlusion.
- Exposure and brightness augmentation simulate lighting variation.
- Augmentation should mimic the intended survey domain.

Tiling:

- Important for high-resolution UAV imagery because downscaling can erase small objects.
- Images can be tiled into smaller patches for detection.
- Tiling needs post-processing to merge repeated detections if an object crosses tile boundaries.
- SODA uses tiling strategies for YOLO input.

Georeferencing:

- Converts detections to real-world locations.
- Important for cleanup usefulness even if not needed for detection accuracy.
- Uses GSD, image geometry, GPS, altitude, camera properties, DEM, RTK, SfM, GPS-IMU integration, depending on precision needs.
- Especially relevant when detection and collection are separate activities.

On-device processing:

- Lightweight CNNs are common for real-time/on-UAV inference.
- Nvidia Jetson, Google Coral, and other edge devices appear in the literature.
- Off-device processing can support larger models but requires connectivity/infrastructure.
- Edge AI, 5G, or AI servers can be part of future deployments.

Video-based litter detection:

- Video detection could reduce duplicate detections and use temporal consistency.
- Video introduces compression artifacts, motion blur, and reduced spatial quality.
- VIS models can combine detection, segmentation, and tracking.
- Current public VIS datasets are not litter-specific.
- A UAV litter video dataset is identified as a gap.

Dataset evaluation:

- BDW evaluated Faster R-CNN, YOLOv2, SSD, and RRPN with OBBs.
- HAIDA used YOLOv4-tiny-3l but reported limited training/evaluation detail.
- SODA compared altitude-specific versus all-altitude training and found all-altitude training helped high-altitude performance.
- SODA found YOLOv8 outperformed YOLOv5 and Faster R-CNN in its setup.
- UAVVaste used COCO-pretrained transfer learning and adapted anchors to the target dataset.
- UAVVaste's YOLOv4 reached mAP@50 around 78.5 percent, but small-object stricter mAP was much lower.
- Cross-dataset evaluation can test generalisation when class labels align.

Dominant models:

- CNN-based detectors remain dominant, especially YOLO, Faster R-CNN, RetinaNet, EfficientDet.
- YOLO is popular because it balances speed and accuracy.
- Transformer/attention models may improve small-object, clustered, or occluded detection, but are more computationally demanding.
- Segmentation models can separate clustered litter but require mask annotations.
- Classification models can generate density maps but are less useful when multiple small items appear in one image.

### Future work: detailed memory

The review's future work section is especially important for UAVape.

Data:

- The field needs more public UAV-based litter datasets.
- Existing datasets are too domain-specific and cover too few litter types.
- Industry-grade detectors require more data than currently available.
- Future datasets should cover varied geography, urban/rural/coastal/aquatic settings, lighting, weather, glare, fog, backgrounds, occlusion, fragmentation, and camouflage.
- Future data should prioritise in-the-wild litter rather than artificially placed objects.
- Semi-synthetic datasets still have value given data scarcity.

Video:

- There is a major gap in public UAV litter video datasets.
- Video data could support VIS models and improve temporal tracking.
- Video can reduce duplicate counting across frames, but has storage/compute challenges.

Unified dataset:

- The review explicitly calls for a unified litter dataset.
- Such a dataset should include diverse litter, image/video modalities, smartphone imagery, UAV imagery, CCTV, varied environments, and a standard taxonomy.
- A standard taxonomy would reduce subjective class labelling differences and make merging/comparing datasets more reliable.
- A unified dataset could become a benchmark for future litter detection.

Multimodal and real-time detection:

- RGB could be combined with thermal or hyperspectral data.
- Edge AI modules could support real-time decentralized inference.
- These are future-facing and not necessary for UAVape's current coded system.

Practical considerations:

- More work is needed on optimal UAV altitude, GSD, tiling, and detection performance trade-offs.
- Modern architectures such as RT-DETR, YOLO-S, transformer-based YOLO, zero-shot, and vision-language methods deserve investigation.
- The field needs more prototype systems that integrate detection into legal, ethical, and practical cleanup operations.
- Prototypes should incrementally automate parts of litter management rather than claim full automation immediately.

### Conclusion: detailed memory

The review concludes that:

- UAV-based automated litter detection is promising but still challenging.
- Public datasets are crucial, especially BDW, UAVVaste, HAIDA, and SODA for UAV settings.
- Non-UAV datasets such as TrashNet, TACO, MJU-Waste, PlastOPol, and ZeroWaste can still support transfer/adaptation.
- Datasets differ widely in annotation strategy, environment, altitude, and classes.
- Preprocessing, annotation, augmentation, tiling, georeferencing, and deployment environment all matter.
- CNN models such as YOLO and Faster R-CNN remain common, but newer transformer-style methods are gaining attention.
- There is a pressing need for more diverse, high-quality, UAV-centric, in-the-wild datasets.
- There is also a lack of documented prototype integrations that connect automated detection into manual cleanup workflows.
- The review proposes quantitative field-level targets:
  - UAV systems often operate between 1 and 30 m AGL.
  - GSD can be below 0.5 cm depending on camera/altitude.
  - reported mAP values vary widely, around 0.21 to 0.90 across methods and datasets.
  - future open UAV datasets should exceed 5,000 annotated images.
  - future models should adapt thresholds to altitude, illumination, or environmental conditions.

### Review paper: concise answer bank

If asked "what was the review paper's discussion/outcome?", answer:

- It found UAV litter detection is promising but fragmented.
- Public datasets vary heavily by viewpoint, environment, taxonomy, annotation type, and deployment assumptions.
- Non-UAV datasets help with context, augmentation, transfer, or segmentation, but do not directly solve aerial litter detection.
- UAV datasets are more relevant but often narrow in class coverage, geography, altitude, and annotation protocol.
- Annotation choices matter: bounding boxes are easy but noisy; OBBs/polygons/masks are more precise but more expensive.
- Small objects, clutter, occlusion, deformation, lighting, weather, and altitude/GSD all remain hard.
- Tiling and augmentation are important for UAV small-object detection.
- Georeferencing is essential if detections are to become cleanup actions.
- On-device processing is possible but constrained by power, speed, hardware, and model complexity.
- Video/VIS is an important gap because existing work is mostly image-based.
- The field needs larger, in-the-wild, UAV-centric, standardised datasets and benchmark protocols.
- A unified taxonomy and dataset schema would improve comparability and cross-dataset reuse.
- Future work should also demonstrate prototype systems that integrate detection into actual cleanup workflows.

If asked "what did the review identify as the main dataset gap?", answer:

- Existing litter datasets are not only small or fragmented; they are inconsistent across viewpoint, class taxonomy, annotation format, environment, altitude, and metadata.
- This makes direct merging and fair model comparison difficult.
- UAV-specific datasets remain limited, and many are generic litter/bottle datasets rather than application-specific hazardous micro-litter datasets.
- The review calls for larger, more diverse, in-the-wild UAV datasets and a unified taxonomy/benchmark.

## Cross-paper synthesis for UAVape

### Shared argument across the two papers

Both papers support the same high-level dissertation argument:

1. Litter detection is operationally valuable only when it can support cleanup.
2. UAV imagery is useful because it can cover large areas and difficult terrain.
3. Aerial litter detection is hard because objects are small, cluttered, occluded, and visually variable.
4. Existing datasets are insufficient for all downstream uses.
5. Dataset structure, annotation format, and metadata are not secondary details; they shape model performance and operational usefulness.
6. Detection outputs should eventually become georeferenced map points or cleanup tasks.
7. Full autonomous collection is much harder than detection and should be treated as future work unless implemented.

### What UAVape adds beyond these papers

UAVape should be framed as extending the data-infrastructure part of this field, not as replacing UAVVaste or solving autonomous cleanup.

UAVape adds:

- Disposable vape litter as a hazardous micro-e-waste case study.
- Vape-specific positive / negative / hard-negative image categories.
- Human-audited scraping, staging, ingest, review, metadata, SAM annotation, COCO audit, and YOLO export.
- A failure-mode metadata schema:
  - surface;
  - lighting;
  - occlusion;
  - background clutter;
  - condition;
  - scale band;
  - viewpoint;
  - motion blur.
- Duplicate review and force-ingest override.
- Dataset-state dashboard and auditability.
- COCO-native master annotations and YOLO-ready pool export.
- A path from detection outputs to cleanup mapping/tasking wireframes.

### How to use these papers in the dissertation

Introduction:

- Use UAVVaste to show prior work connects UAV detection to map-based pickup planning.
- Use the review to show the field lacks standardisation and practical integration.
- Use both to justify focusing on upstream dataset construction rather than physical cleanup.

Literature review:

- Use the review as the backbone for dataset fragmentation, annotation formats, UAV constraints, and future work.
- Use UAVVaste as the detailed case study of a UAV generic litter system.
- Compare UAVape against UAVVaste, SODA, TACO, and BDW.

System architecture:

- Use UAVVaste's monitoring-detection-georeferencing-pickup chain as conceptual precedent.
- Use the review's Litter Management System pipeline to justify UAVape's future cleanup mapping layer.

Methodology:

- Use the review's annotation discussion to justify COCO, SAM-assisted masks/polygons, and YOLO export.
- Use UAVVaste's COCO-pretrained transfer learning and anchor adaptation as future ML experiment context.

Validation:

- Use UAVVaste's metrics as a benchmark family: mAP@50, mAP@50:95, size-specific AP/recall, FPS.
- Use the review's metrics section to define precision, recall, F1, AP, mAP, IoU.
- Use the review's future work to justify metadata/failure-mode evaluation and standardised dataset reporting.

Discussion:

- UAVape can argue that the field's bottleneck is not only model architecture; it is dataset accessibility, consistency, auditability, and detection-readiness.
- UAVape should avoid overclaiming robust detection until a larger annotated dataset exists.
- UAVape can position cleanup mapping as a workflow concept responding to the review's call for practical prototype systems.

## Quick comparison: UAVVaste vs UAVape

| Dimension | UAVVaste | UAVape |
|---|---|---|
| Primary focus | Generic UAV rubbish detection and onboard inference | Vape-specific dataset construction and detection-readiness |
| Object class | Generic rubbish/litter | Disposable vape as hazardous micro-e-waste |
| Dataset type | UAV low-altitude imagery | Web/staged/future UAV-style dataset engine |
| Annotation | COCO-style boxes and segmentation polygons | SAM-assisted, human-audited COCO master |
| Metadata | Limited environmental/failure-mode metadata | Explicit failure-mode metadata schema |
| Detection | YOLOv3/v4, EfficientDet, SSD, embedded hardware comparison | YOLO pool export and smoke-test scaffold, future YOLO11 baselines |
| Mapping | Georeferenced detections to map for pickup planning | Future cleanup mapping wireframes: points, heatmap, evidence, task status |
| Contribution | UAV dataset + onboard system + hardware/model benchmark | Auditable dataset engine + vape-specific schema + detection-to-tasking pathway |

## Paper-specific facts to verify before final citation

Verify these against the PDFs before final submission:

- UAVVaste exact annotation count: paper states 3716, local inspected dataset may show 3718 depending on source/version.
- UAVVaste category naming: "rubbish" in local COCO versus "litter/rubbish" in review wording.
- UAVVaste dataset URL may differ between paper and current GitHub organisation.
- Review paper dataset table values, especially TrashNet year/count and UAVVaste annotation count, should be checked against original dataset sources if used as final facts.
- Review paper's future target of open UAV datasets exceeding 5,000 annotated images should be cited carefully as the review authors' recommendation, not as an established standard.
