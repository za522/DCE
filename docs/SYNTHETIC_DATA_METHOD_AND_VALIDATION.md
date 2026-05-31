# Synthetic Data Method And Validation Notes

This note records the reasoning behind the UAVape synthetic dataset workflow so it can be reused when writing the dissertation methods chapter. It explains why the project uses a controlled copy-paste generation method, what parameters are exposed, how generated samples are reviewed before training, and how the method can be evaluated without contaminating the real annotation set.

## Method Summary

UAVape uses a copy-paste synthetic data pipeline for disposable vape litter detection. The pipeline takes transparent vape foreground cutouts, pastes them onto real empty background images, applies controlled visual randomisation, and writes automatic YOLO bounding-box labels from the pasted object location.

The synthetic data is deliberately kept separate from the real curated COCO annotation pool. Generated samples must be reviewed and promoted before they are allowed into a YOLO training export. This gives a clean experimental comparison between:

- real data only
- real data plus reviewed synthetic data

The goal is not to pretend the pasted images are real. The goal is to expand the range of scale, orientation, background, lighting, and object appearance seen during training while preserving a clear audit trail.

## Why Use Copy-Paste Synthetic Data

Disposable vape litter is a small, visually varied object class. Real UAV-style images are costly to gather and label, and many useful failure cases are under-represented: small objects, unusual angles, grass or curb backgrounds, shadows, blur, and low-resolution appearances.

Copy-paste synthesis is a practical first step because:

- it is cheaper and faster than 3D simulation;
- it gives automatic labels because the pasted object position is known;
- it can reuse real target-domain backgrounds;
- it can be controlled and ablated in experiments;
- it avoids modifying the human-reviewed COCO source of truth.

This is a better v1 choice than full Omniverse/Unity simulation because the project can quickly test whether synthetic augmentation improves real validation performance before investing in complex 3D assets, lighting, materials, and rendering.

## Current UAVape Flow

The implemented workflow is:

1. Prepare vape foreground cutouts.
2. Prepare empty real backgrounds from likely deployment contexts.
3. Clean foreground cutouts if needed.
4. Generate synthetic images and YOLO labels.
5. Review generated images visually.
6. Promote useful images or reject poor images.
7. Build a mixed YOLO export only from real labels plus promoted synthetic labels.

Important directories:

- Foreground cutouts: `data/synthetic/foregrounds/vape_cutouts/`
- Cleaned cutouts: `data/synthetic/foregrounds/vape_cutouts_cleaned/`
- Backgrounds: `data/synthetic/backgrounds/`
- Generated images: `data/synthetic/generated/images/`
- Generated labels: `data/synthetic/generated/labels/`
- Synthetic metadata: `data/synthetic/generated/synthetic_metadata.jsonl`
- Review decisions: `data/synthetic/generated/synthetic_review_log.jsonl`
- Promoted synthetic images: `data/synthetic/promoted/images/`
- Promoted synthetic labels: `data/synthetic/promoted/labels/`
- Promotion manifest: `data/synthetic/promoted/synthetic_promotion_manifest.csv`
- Mixed YOLO export: `data/yolo_export_mixed/`

## Cutout Cleaning Rationale

The foreground cutout controls the quality of the pasted object and the accuracy of its automatic bounding box. The box is computed from non-transparent pixels in the cutout. If the cutout has faint leftover white or background pixels around the object, the generated YOLO box can become too large. If cleanup is too aggressive, part of the vape can be clipped.

The UI therefore shows:

- original cutout on a checkerboard transparency background;
- cleaned preview on a checkerboard transparency background;
- bounding box before cleanup;
- bounding box after cleanup.

Original files are never overwritten. Cleanup writes a cleaned copy only. Synthetic generation prefers the cleaned copy when it exists; otherwise it uses the original.

Plain-English parameter meaning:

- Alpha threshold: how transparent a pixel must be before it is ignored. Raising it removes faint leftover background pixels.
- Padding: extra pixels kept around the detected object box. Raising it protects against clipping the vape.

## Generation Parameters

The generator exposes bounded controls so randomisation is deliberate rather than arbitrary.

## How YOLO Sees These Synthetic Images

YOLO does not understand a vape in the same way a human does. It learns from the RGB pixel values in the training images. During training, early network layers tend to respond to low-level patterns such as edges, colour contrasts, corners, textures, and local gradients. Deeper layers combine these patterns into more object-like features and learn which image regions are likely to contain a vape.

This matters for synthetic data because the generator is not only making pictures for a human reviewer. It is changing the pixel conditions that YOLO will learn from. A useful synthetic image should therefore vary the visual evidence that the detector might otherwise memorise too narrowly:

- object size in the image;
- object orientation;
- colour and saturation;
- sharpness or blur;
- lighting and shadow;
- background texture;
- partial occlusion;
- object placement and composition.

The aim is not to make every synthetic image dramatically different to the human eye. Some changes, such as mild colour jitter or light noise, are intentionally subtle because real camera variation is often subtle. The purpose is to stop the detector from treating exact colours, exact edge sharpness, or exact foreground cutout artefacts as reliable shortcuts.

However, synthetic variation is only useful if it remains plausible. Extreme or fake-looking transformations can create a domain gap, where the model learns synthetic artefacts instead of features that transfer to real UAV imagery.

## Parameter Motivation For The Dissertation

This section records the practical rationale behind each parameter in plain language. These points can be adapted directly into the dissertation methods chapter.

### Scale

Scale is controlled by a preset or custom min/max range. The scale is based on the pasted vape's longest side, not only its width, because long thin vape pens can otherwise appear too large.

Method rationale: scale is important because UAV imagery changes the apparent size of litter. A vape photographed from higher altitude occupies fewer pixels, while close inspection images show more object detail. Training only on one scale risks making the detector sensitive to that particular object size.

YOLO relevance: object size changes the number of pixels available for detection. Small vapes force the model to rely on coarse shape, colour contrast, and context; larger vapes expose more texture and device detail.

Recommended presets:

- UAV high: 1-4% of image size
- UAV medium: 3-8%
- Close inspection: 8-18%

Use UAV medium as the default starting point. UAV high is useful for drone-like small-object detection but may make objects too small to judge visually in early tests. Close inspection is useful for lower-altitude or ground-level images.

### Rotation

Rotation is randomised because UAV yaw and object orientation are not controlled. Vapes can lie at arbitrary angles relative to the camera frame.

Method rationale: disposable vapes may appear horizontal, vertical, diagonal, upside down, or partially rotated depending on how they are discarded and how the UAV camera is oriented. Random rotation stops the model from associating "vape" with one dominant direction.

YOLO relevance: rotation changes edge orientation and the spatial arrangement of object parts. This is important for long thin vape pens and rectangular disposable vapes because their silhouette can look quite different after rotation.

### Blur

Blur simulates motion blur, focus softness, and resolution loss. A small blur range is useful, but too much blur can create unrealistic images or remove object details.

Method rationale: UAV footage and lower-quality images may contain motion blur, focus blur, compression softness, or small-object resolution loss. Blur is one of the most visible transformations and is likely to matter for detection because it directly weakens edges and textural detail.

YOLO relevance: YOLO relies heavily on local edges, colour boundaries, and texture gradients. If all training objects are sharp but real UAV objects are soft or blurred, recall may drop. Adding moderate blur encourages the detector to recognise the broader object shape even when fine detail is missing.

Recommended starting range:

- Max blur: 0.8-1.5 px

### Noise

Light noise simulates sensor noise, compression artefacts, and lower-quality capture conditions. It should be subtle.

Method rationale: real images can contain camera noise, JPEG artefacts, and small random pixel variation. Noise should not dominate the image; it is included to make the synthetic data less perfectly clean.

YOLO relevance: noise changes pixel-level texture. Subtle noise can reduce over-reliance on perfectly clean pasted edges or unusually smooth product cutouts. It is not expected to create large visible changes in the preview.

Recommended starting range:

- Noise strength: 5-10

### Colour And Hue

Colour jitter changes brightness, saturation, and contrast. Hue shift changes the vape colour slightly. These controls help reduce overfitting to the exact 15 cutout images, but they should stay realistic because the class identity is still a vape, not an arbitrary coloured object.

Method rationale: disposable vapes appear in many colours, including black, silver, white, red, pink, green, blue, yellow, and multi-colour gradients. With a small number of foreground cutouts, there is a risk that YOLO learns the exact colours of the collected examples rather than the wider vape category. Colour jitter and hue shift are included to represent this colour diversity without needing a real photograph of every possible device colour.

YOLO relevance: YOLO learns from RGB pixels, so colour can become a shortcut. Mild colour variation makes the detector less dependent on one exact shade, such as dark red or bright pink. The change may look small to a human, but it still changes the pixel distribution seen during training.

Design caution: colour changes should remain plausible. The purpose is to represent realistic vape colour variation, not to create unnatural objects that no longer resemble the target class.

Recommended starting ranges:

- Colour jitter: 10-20%
- Hue shift: 5-15 degrees

### Shadow

A soft shadow helps the pasted vape sit on the background instead of looking like a sticker. Shadow should usually be on, but extreme shadows can teach the model unrealistic edges.

Method rationale: pasted cutouts can look artificial if they have no contact shadow. A soft shadow makes the object appear more physically present on pavement, grass, or road backgrounds.

YOLO relevance: shadow affects the local contrast around the object and can reduce the "floating sticker" appearance of synthetic samples. In the cutout-only transform preview, shadow may look minor or uninformative because there is no real surface. Its usefulness is better judged in a full-scene preview.

Recommended starting range:

- Shadow strength: 50-70
- Shadow blur: 8-16 px

### Perspective Warp

Perspective warp slightly skews the foreground so it looks less flat and better matches oblique camera views. It should remain subtle.

Method rationale: real vapes may be viewed from a slight angle rather than perfectly front-on or top-down. Perspective warp adds small shape variation so the pasted object is not always a flat product-style cutout.

YOLO relevance: perspective changes the silhouette and relative proportions of object parts. This can help the detector avoid memorising the exact rectangular outline of a cutout.

Design caution: strong perspective warp can make the object look deformed or unrealistic. It should remain a small transformation.

Recommended starting range:

- Perspective strength: 5-10%

### Partial Occlusion

Partial occlusion can simulate grass, leaves, debris, or scene clutter covering part of the vape. It should be introduced after basic synthetic quality is acceptable, because occlusion can easily create confusing labels if overused.

Method rationale: litter is often partly covered by grass, leaves, dirt, shadows, curb edges, or other debris. Occlusion tests whether the detector can still recognise a vape when the full object is not visible.

YOLO relevance: occlusion hides some of the pixels the model might normally use. This can improve robustness, but if overused it can make labels ambiguous because the box still covers an object that is not fully visible.

Design caution: this parameter is not well represented in the cutout-only transform preview. It should be evaluated in a full synthetic scene, ideally with bbox zoom.

Recommended v1 setting:

- Off by default
- Enable for a separate robustness experiment

### Background Category

Backgrounds can be filtered using filename tags:

- any
- pavement
- grass
- curb/road
- far/UAV

This is useful because synthetic samples should resemble the intended deployment environment. For UAVape, pavement, curb/road, grass, and far/UAV-style backgrounds are more relevant than generic indoor scenes unless the dissertation scope explicitly includes indoor inspection.

Method rationale: background choice matters because object detectors can learn context. A vape on pavement, grass, curb, or road surface is more relevant to UAVape than a vape pasted onto an arbitrary background.

YOLO relevance: YOLO sees the whole image region around the object, not just the object itself. Background texture and contrast affect how easy the vape is to separate from the scene. Matching the deployment context reduces domain gap.

### Objects Per Image

The generator can paste up to three vapes per image and writes one YOLO label row per object. The default should remain one object per image because most litter scenes are sparse and because multiple objects increase the chance of unrealistic compositions.

Method rationale: most litter scenes may contain one vape, but some images can contain multiple discarded items. This parameter allows controlled generation of multi-object scenes.

YOLO relevance: multiple objects add label density and composition variety. However, too many pasted objects can make the synthetic set less realistic, so this should be used sparingly.

Recommended v1 setting:

- Objects per image: 1
- Use 2-3 only for a separate stress-test set.

## Review And Promotion Rule

Synthetic images are automatically labelled, but they are not automatically trusted.

Generated images begin with status `generated`. The user can:

- promote selected images;
- promote all visible images;
- reject selected images;
- reset a decision.

Only promoted images are copied to the synthetic training pool. Rejected images are excluded from mixed export. This protects the real annotation set and makes the experiment auditable.

COCO remains the source of truth for real human-reviewed annotations. Synthetic data is exported only through the synthetic YOLO pool or the mixed YOLO export.

## Overfitting And Domain Gap Risks

Synthetic data can help, but it can also harm. The main risks are:

- pasted edges or halos become shortcuts;
- backgrounds are too repetitive;
- cutout foregrounds are too few;
- scale distribution does not match UAV imagery;
- generated objects look too clean compared with real litter;
- colour or perspective randomisation becomes unrealistic;
- the detector learns synthetic artefacts rather than vape features.

The concern is not simply that the generator can produce many combinations. A large number of combinations can be useful if the images remain realistic and varied in ways that match the real deployment domain. The main risk is repeated synthetic structure: the same foreground cutouts, pasted edges, halos, shadows, or backgrounds appearing so often that YOLO learns those generator-specific artefacts.

For that reason, the synthetic dataset should be treated as an experimental augmentation source, not as a replacement for real data.

The safeguards in UAVape are:

- keep synthetic data separate from real COCO annotations;
- clean cutouts before generation;
- use real empty backgrounds from the target domain;
- use bounded randomisation rather than extreme randomisation;
- visually review samples before promotion;
- log generation settings and promotion decisions;
- compare real-only training against real-plus-synthetic training;
- report negative results if synthetic data does not improve real validation performance.

Recommended practical control: do not blindly generate thousands of synthetic images from a small set of cutouts. Start with small batches, inspect them, promote only realistic samples, and keep the synthetic-to-real ratio moderate. A sensible initial experiment is approximately 20-40% synthetic relative to the real training set, then adjust based on real validation performance.

## Suggested Dissertation Experiment Design

The dissertation can evaluate synthetic data as an experimental variable rather than assuming it is beneficial.

Suggested training conditions:

1. Real only baseline.
2. Real plus conservative synthetic.
3. Real plus moderate domain-randomised synthetic.
4. Optional: real plus aggressive synthetic as a stress test.

Suggested evaluation:

- mAP;
- precision;
- recall;
- false positives;
- false negatives;
- small-object performance;
- qualitative failure cases.

The key claim should be conditional: synthetic data is useful only if it improves performance on held-out real validation images. If it does not improve performance, the dissertation can still discuss the result as evidence of domain gap or unrealistic synthesis.

## Recommended Initial UAVape Settings

For the next controlled test run:

- Scale preset: UAV medium
- Min vape size: 3%
- Max vape size: 8%
- Objects per image: 1
- Shadow: on
- Shadow strength: 50-70
- Shadow blur: 8-16 px
- Perspective warp: on
- Perspective strength: 5-10%
- Partial occlusion: off
- Max blur: 0.8-1.5 px
- Light noise: on
- Noise strength: 5-10
- Colour jitter: 10-20%
- Hue shift: 5-15 degrees
- Background category: any for first test, then separate pavement/grass/curb/far-UAV experiments

Generate small batches first, inspect them, then promote only realistic samples. Avoid making thousands of images before validating whether the visual quality and scale distribution are sensible.

## Synthetic Asset Diversity Plan

The tuning parameters are useful, but they should not be treated as the main source of dataset diversity. They are controlled augmentation parameters. The stronger source of meaningful variation is the set of foreground vape cutouts and real background images.

Current asset state:

- Vape foreground cutouts: approximately 15
- Background images: approximately 14
- Base foreground-background pairings: 15 x 14 = 210

The generator can create many more images than 210 because it also randomises scale, rotation, blur, colour, hue, noise, shadow, perspective, placement, and optional occlusion. However, generating thousands of images from only 15 vapes and 14 backgrounds would risk repeating the same foregrounds and contexts too often. In that case, YOLO may learn repeated synthetic artefacts, repeated cutout appearances, or repeated background patterns rather than robust vape features.

Short-term plan with current assets:

- Generate 100-250 candidate synthetic images.
- Review them visually in the Synthetic Review panel.
- Promote only realistic samples.
- Use roughly 50-150 promoted synthetic images in the first mixed training experiment.
- Keep synthetic data at approximately 20-40% of the real training set for the first experiment.
- Compare real-only training against real-plus-synthetic training before scaling further.

Medium-term asset target:

- Vape foreground cutouts: 30-50 total
- Background images: 50-100 total
- Background categories: pavement, curb/road, grass, and far/UAV overhead
- Vape variation: different device types, colours, lengths, shapes, brands, and viewing angles

A strong practical target for the dissertation would be:

- 40 vape cutouts
- 80 backgrounds
- 40 x 80 = 3,200 base foreground-background pairings

With that asset pool, it becomes more defensible to generate 500-1,000 candidate synthetic images, review them, promote the realistic subset, and test whether they improve held-out real validation performance.

The methodological principle is: increase asset diversity first, then use tuning parameters to add controlled variation. Do not rely on extreme parameter changes to compensate for a small foreground/background pool.

## Current UI Checkpoint And Next Step

This is the checkpoint to return to when resuming synthetic dataset work later.

Current implemented state:

- The synthetic generator supports foreground cutouts, cleaned cutouts, real backgrounds, automatic YOLO labels, synthetic review, promotion/rejection, and mixed YOLO export.
- Sliders now exist for scale, blur, noise, shadow, perspective, colour jitter, hue shift, occlusion, and objects per image.
- The `Transform Preview` button shows a large before/after view of each vape cutout using the current slider settings.
- The generated synthetic image overlay shows the full image plus a zoomed crop around the YOLO bounding box.
- Synthetic data still remains separate from the real COCO annotation set.

Important interpretation:

- The transform preview is useful for checking foreground changes only.
- It does not fully prove whether a synthetic training image is useful because it does not show the final object on the target background.
- Shadow, occlusion, background category, scale, and placement are better evaluated in the full generated scene.

Next planned app step:

- Add a `Same Scene A/B Preview` for synthetic generation.
- It should use the same background, same vape, same placement, and same scale.
- Left side: baseline paste with no augmentation.
- Right side: current tuned settings.
- Underneath or beside it: zoomed bbox crops for both versions.
- This will directly answer whether the current parameters create useful, realistic variation in the actual YOLO training image.

Next methodological step:

- Generate a small conservative synthetic batch.
- Review and promote only realistic samples.
- Train/evaluate a real-only baseline.
- Train/evaluate a real plus promoted-synthetic model.
- Keep synthetic data only if it improves held-out real validation performance or gives useful dissertation evidence about domain gap.
- Before generating large synthetic sets, expand the asset pool toward 30-50 vape cutouts and 50-100 backgrounds.
- Treat foreground/background diversity as the primary source of dataset breadth, with tuning parameters as controlled augmentation.

One-sentence resume prompt:

> Resume the UAVape synthetic dataset work from `docs/SYNTHETIC_DATA_METHOD_AND_VALIDATION.md`, especially the `Current UI Checkpoint And Next Step` section, and implement the Same Scene A/B Preview.

## References And How They Support The Method

| Reference | Relevance to UAVape |
| --- | --- |
| Dwibedi, Misra, and Hebert, [Cut, Paste and Learn: Surprisingly Easy Synthesis for Instance Detection](https://arxiv.org/abs/1708.01642) | Supports the core idea of cutting object instances and pasting them on backgrounds to create labelled instance-detection data with low annotation cost. Also motivates care around paste artefacts. |
| Ghiasi et al., [Simple Copy-Paste is a Strong Data Augmentation Method for Instance Segmentation](https://arxiv.org/abs/2012.07177) | Shows that simple copy-paste augmentation can be effective, especially for data-efficient learning and rare categories. Supports using copy-paste as a serious baseline rather than a toy method. |
| Tobin et al., [Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World](https://arxiv.org/abs/1703.06907) | Supports the principle of randomising visual factors so the real world appears as one variation within a broader training distribution. This informs bounded randomisation of scale, lighting, colour, blur, and viewpoint. |
| Park et al., [Background Instance-Based Copy-Paste Data Augmentation for Object Detection](https://www.mdpi.com/2079-9292/12/18/3781) | Supports using background-aware copy-paste for object detection and motivates the use of relevant real backgrounds rather than arbitrary scenes. |
| Man and Chahl, [A Review of Synthetic Image Data and Its Use in Computer Vision](https://pmc.ncbi.nlm.nih.gov/articles/PMC9698631/) | Provides a broad justification for synthetic image data where labelled real data is difficult to obtain, while also highlighting domain gap and data bias risks. |
| Wolf et al., [Automatic Detection of Marine Litter: A General Framework to Leverage Synthetic Data](https://www.mdpi.com/2072-4292/14/23/6102) | Relevant environmental-litter example showing synthetic data as a way to support detection where labelled real-world litter data is limited. |
| Chen et al., [Randomize to Generalize: Domain Randomization for Runway FOD Detection](https://arxiv.org/abs/2309.13264) | Relevant foreign-object-debris detection example. Supports the idea of combining object assets with limited background images and using randomisation to improve generalisation in a detection task. |
| UAV small-object detection literature, e.g. [HawkEye YOLOv10 for Small Object Detection in UAV Imagery](https://www.mdpi.com/2504-446X/8/12/713) | Supports the broader challenge: UAV imagery creates scale variation and small-object detection difficulties, so data handling and augmentation are methodologically important. |

## Dissertation Wording Seed

The following paragraph can be adapted for the methods chapter:

To address limited real UAV-style vape litter imagery, this project implemented a controlled copy-paste synthetic data pipeline. Transparent vape cutouts were composited onto real empty backgrounds from plausible deployment environments, with bounded randomisation of scale, rotation, blur, noise, colour, lighting, shadow, and perspective. Since synthetic imagery can introduce paste artefacts and domain gap, generated samples were not added directly to the human-reviewed COCO annotation set. Instead, each generated image was automatically labelled in YOLO format, reviewed through a separate synthetic review interface, and only promoted samples were eligible for mixed YOLO export. This design allowed a controlled comparison between real-only and real-plus-synthetic training while preserving the integrity of the real annotation dataset.
