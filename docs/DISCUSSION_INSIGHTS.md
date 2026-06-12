# Discussion Insights And Nuanced Methodology Notes

This document collects useful discussion points that are not just implementation details. These are the kinds of insights that can strengthen the dissertation discussion, limitations, and methodology justification.

## UAVVaste: Transfer Learning And Anchor Boxes

The UAVVaste paper describes a training procedure where models are first pretrained on COCO and then trained on UAVVaste. In simple terms, this means the detector does not start from nothing. COCO pretraining gives the model general visual knowledge about edges, textures, shapes, objectness, and common visual patterns. Fine-tuning on UAVVaste then adapts that model to aerial litter imagery.

This matters because UAVVaste objects are very different from many COCO objects. COCO contains common everyday objects that are often larger and photographed from normal human viewpoints. UAVVaste contains small rubbish objects seen from UAV/aerial viewpoints. Therefore, the paper adapts the detector to the target dataset rather than assuming COCO is already a perfect match.

For older YOLO versions such as YOLOv2, YOLOv3, and YOLOv4, this adaptation included generating anchor boxes with k-means clustering using IoU as the distance/similarity criterion. Anchor boxes are default bounding-box shapes that the detector starts from when predicting objects. If the default anchors are based on COCO, they may fit people, cars, dogs, and household objects better than tiny aerial litter. K-means anchor generation adapts those starting box shapes to the actual object sizes in the target dataset.

For UAVape, the transferable idea is not necessarily "we must manually generate anchors", because newer Ultralytics YOLO versions such as YOLOv8/YOLO11 use a more modern anchor-free detection design. The stronger methodological point is:

> The detector and training setup should be adapted to the target object scale and viewpoint, because disposable vape litter is small, visually variable, and domain-shifted from generic COCO imagery.

So UAVVaste supports several UAVape design choices:

- use COCO-pretrained YOLO rather than training from scratch;
- inspect object-size distributions before training;
- report small-object-sensitive metrics, not just headline mAP;
- consider image size, tiling, and scale-aware evaluation if vapes are small in the frame;
- preserve a distinction between generic pretraining data and target-domain vape-litter data.

## COCO Pretraining Versus Domain-Specific Fine-Tuning

COCO pretraining is useful because it gives the model general visual features. However, COCO does not adequately represent UAVape's deployment target:

- disposable vapes are small and elongated;
- vape colours and shapes vary widely;
- target scenes include pavement, grass, roads, curbs, indoor floors, and clutter;
- many hard negatives can look similar, such as pens, batteries, wrappers, cigarette butts, sticks, and cables;
- UAV/overhead imagery changes object scale and perspective.

Therefore, UAVape should frame training as domain adaptation:

```text
general visual pretraining -> vape/litter-specific fine-tuning -> real target-domain evaluation
```

This also explains why synthetic and external data are useful but should be handled carefully. They can improve training diversity, but validation/test should remain close to the real target domain when making the final performance claim.

## Litter Clusters And Evaluation Metrics

The UAVVaste paper makes an important practical point: litter often appears in clusters. Standard object-detection metrics evaluate individual boxes. This means that if a cluster contains several pieces of litter, missing one item or predicting an extra item can reduce mAP/precision/recall even if the system still finds the cluster location.

For cleanup or environmental monitoring, the useful output is not always perfect instance counting. If the system identifies the location of a litter cluster on a map, a cleanup team may remove all nearby litter at that location. In that operational sense, a slightly imperfect set of boxes may still be practically useful.

For UAVape, this is a strong discussion nuance. Disposable vapes may appear:

- alone as individual hazardous micro-e-waste items;
- near other litter such as wrappers, cigarette butts, cans, and packaging;
- in cluttered areas where exact box boundaries are difficult;
- as part of a broader cleanup hotspot.

Therefore, the dissertation can separate two evaluation perspectives:

| Perspective | Question | Useful metrics |
|---|---|---|
| Object-detection accuracy | Did the model detect each vape instance correctly? | precision, recall, mAP@50, mAP@50:95, false positives, false negatives |
| Cleanup/tasking usefulness | Did the system identify the right location or hotspot for intervention? | detection presence per image/tile, cluster-level recall, map hotspot accuracy, evidence crops |

This does not mean standard metrics should be ignored. They are still necessary for comparison and technical credibility. The nuance is that mAP may understate practical usefulness when the downstream task is locating cleanup targets rather than perfectly counting every item.

## How This Applies To UAVape

UAVape should still report normal detection metrics because they are standard and comparable. However, the discussion should explain that the project is not only about drawing perfect boxes. The broader value is turning fragmented vape-litter imagery into a pipeline that can support:

- detection;
- audit/review;
- false-positive analysis;
- geospatial mapping;
- cleanup prioritisation;
- future task generation.

This is especially relevant because the project scope has shifted away from building a physical robot and toward upstream perception and dataset infrastructure.

## Suggested Dissertation Framing

Possible wording:

> Prior UAV litter work shows that object-detection metrics are essential but not the only measure of operational usefulness. UAVVaste notes that litter often appears in clusters, where missed or additional detections can reduce standard metrics despite still identifying the cleanup location. UAVape therefore reports standard YOLO metrics for technical comparability, while also framing the detector as part of a wider cleanup-intelligence pipeline where image-level, tile-level, and map-level localisation may be practically meaningful.

Another possible wording:

> The use of COCO-pretrained models follows prior UAV litter detection practice, but UAVape treats COCO as a general visual starting point rather than a domain match. Disposable vape litter differs in scale, appearance, viewpoint, and environmental context. As in UAVVaste, this motivates target-domain dataset construction, object-size inspection, and evaluation beyond headline mAP.

## Open Evaluation Ideas For Later

These are not required immediately, but they are useful future discussion or experiment ideas:

- Compare real-only training against real + synthetic and real + external training.
- Keep synthetic/external data train-only for main experiments, so validation/test remain target-domain real data.
- Add size-stratified evaluation for small/medium/large vape boxes.
- Add hard-negative evaluation for visually similar non-vape objects.
- Consider tile-level or image-level detection success as an additional practical metric.
- If geotagged or UAV footage is later available, evaluate hotspot/cluster localisation rather than only individual object boxes.
