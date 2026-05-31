# Litter Management System Paper Memory Bank

Purpose: this companion memory bank focuses on papers that are useful for UAVape's high-level operational framing: monitoring, detection, geospatial intelligence, heatmaps, cleanup planning, stakeholder decision support, and the difference between perception outputs and real litter-management workflows.

It complements:

- `docs/literature/PAPER_MEMORY_BANK.md`
- `docs/DISSERTATION_DEEP_RESEARCH_SYNTHESIS.md`
- `docs/DISSERTATION_STRUCTURE_AND_VALIDATION_PLAN.md`

Source PDFs analysed:

- `/Users/zainahmad/Downloads/marine ai detecting and GI.pdf`
- `/Users/zainahmad/Downloads/remotesensing-12-01260.pdf`

Important: this document is a structured reading memory and writing aid. It is not final citation text. Check the original PDFs before using exact statistics, methods, or quotations in the dissertation.

## Why These Papers Matter For UAVape

These two papers are not vape-specific and are not identical to UAVape's dataset engine. Their value is structural and methodological:

- They show how litter detection is embedded inside a broader management system.
- They explain why detection alone is not enough: outputs must become maps, monitoring trends, enforcement signals, cleaning schedules, or decision support.
- They provide examples of how authors justify UAV/image-based monitoring through labour cost, spatial coverage, repeatability, and difficult access.
- They show how results are framed for stakeholders: coastal managers, protected-area administrators, law enforcement, conservation teams, and cleanup planners.
- They help UAVape describe its third workstream: future cleanup mapping and tasking.

For UAVape, the transferable argument is:

> Litter detection becomes more valuable when it is transformed into geospatial, temporal, and operational intelligence that helps people decide where to intervene.

## Paper 3: Coastal ecoCystem / governance intelligence paper

Full title: `Autonomous litter surveying and human activity monitoring for governance intelligence in coastal eco-cyber-physical systems`

Authors: Arezoo Nazerdeylami, Babak Majidi, Ali Movaghar

Publication: Ocean and Coastal Management, 2021, 200, 105478

Source file: `/Users/zainahmad/Downloads/marine ai detecting and GI.pdf`

### One-line summary

This paper proposes a smart-coastal-management framework that uses AI and computer vision to classify coastal litter and monitor human/vehicle activity, framing litter detection as part of governance intelligence for real-time decision support, law enforcement, and environmental management.

### What the paper is trying to do

The paper is trying to move beyond "detecting litter in images" into an integrated smart-environment concept. It combines:

1. Environmental problem framing: coastal litter and illegal human/vehicle activity harm coastal ecosystems.
2. Governance framing: coastal managers need real-time intelligence, not just raw images.
3. AI method: train computer vision models for litter classification and activity/object detection.
4. Dataset creation: assemble a large task-specific coastal dataset because existing data is insufficient.
5. Evaluation: report classification/detection accuracy for visible litter and vehicles/objects.
6. Operational vision: use outputs for smart coastal management, law enforcement, behaviour correction, and future robotic cleaning.

### How the paper is organised

| Section | What it does structurally | What it conveys | UAVape insight |
|---|---|---|---|
| Abstract | Condenses problem, framework, dataset, AI methods, results, and intended governance use. | AI can scale coastal monitoring and produce actionable management intelligence. | UAVape can similarly summarise dataset-to-tasking value, while keeping claims narrower. |
| 1. Introduction | Builds the environmental and management problem, then introduces smart coastal governance and eco-cyber-physical systems. | Coastal litter and illegal beach activities need faster, larger-scale monitoring than manual methods can provide. | Useful model for connecting technical perception to stakeholder decision support. |
| 2. Machine intelligence for autonomous litter surveying and human activity monitoring | Explains AI/CNN background, governance intelligence, system architecture, and the dataset/methods. | The technical method is placed inside a management architecture, not presented as an isolated model. | UAVape should do the same: the dataset engine serves a larger cleanup intelligence pipeline. |
| 2.1 Sources of research data | Explains why a new dataset was needed and how it was assembled from beach video, smartphone images, Google/ImageNet, and TrashNet. | Domain-specific litter imagery is scarce, so multiple sources and transfer learning are used. | Strong parallel with UAVape's collection/curation pipeline. |
| 2.2 Pre-processing of the data | Describes augmentation, resizing, train/val/test split, bounding box annotation, and TFRecord conversion. | The paper makes dataset preparation explicit because model performance depends on it. | Supports writing UAVape methodology as data engineering, not just UI/app building. |
| 3. Experimental results and discussions | Compares deep architectures, presents custom CNN, reports accuracy, discusses limitations and applications. | Results are used to assess viability and justify future expansion. | UAVape can treat smoke tests similarly: validation of pipeline readiness, not final performance. |
| 4. Conclusion | Summarises achieved detection/classification, operational usefulness, and limitations. | Larger datasets and better real-world robustness are required. | Useful language for careful claims and future work. |

### Abstract: section memory

The abstract makes the paper's whole logic visible:

- Human impact on coastal ecosystems is increasing with urbanisation, industrialisation, and transportation.
- AI-based automation can support coastal monitoring, data collection, analysis, and decision making.
- The paper proposes a framework for autonomous litter surveying and human activity monitoring in coastal eco-cyber-physical systems.
- It collects a large dataset of more than 20,000 images for smart coastal management scenarios.
- It uses multiple AI methods for litter detection/classification.
- It also monitors humans, vehicles, and boats, including illegal beach access.
- It reports 87% correct classification for fully visible litter and 95% for fully visible vehicles.
- It argues that computer vision can increase the speed and scale of coastal litter surveying.
- It states more training and larger datasets are needed for reliable real-world deployment.

UAVape writing insight:

- The abstract is a good example of joining system purpose, dataset creation, AI method, evaluation, and operational decision support in one compact story.
- UAVape should avoid matching its strong deployment claims unless evidence exists; it can borrow the structure, not the level of operational claim.

### Introduction: detailed structure and key points

The introduction is doing five jobs.

#### 1. Environmental context

It opens with coastal ecosystem health, tourism, fishing communities, pollution, dumping, coastal industry, construction, and water pollution.

Key points:

- Coastal ecosystems matter economically and socially.
- Litter and human activities are framed as major ecosystem health issues.
- Coastal litter is mostly plastic, with single-use packaging especially problematic.
- Litter harms animals, moves into water, damages marine ecosystems, creates health hazards, and reduces tourism/aesthetic value.
- Litter sources include tourism, fishing, cafes, and other human activities.
- Beach litter can be used as an indicator for marine litter because much marine litter originates from land.

UAVape transfer:

- For UAVape, disposable vapes should be introduced not as generic litter but as hazardous micro-e-waste within this broader land-to-environment problem.

#### 2. Existing monitoring and management problem

The paper then explains that visual surveys are common but manual.

Key points:

- Visual survey is a common method for quantifying and characterising beach litter.
- Image processing can support coastal litter analysis.
- Litter colour, class, tidal activity, and position on beach can indicate danger and source.
- Beach litter is spatially patterned, often concentrated in high tideline/backshore areas.
- Manual and labour-based management is hard, expensive, time-consuming, and difficult at large scale.
- Managers need detailed, real-time knowledge of magnitude, source, and impact.

UAVape transfer:

- This supports the argument that the value is not only object detection but structured information for management: where, what, how confident, how urgent, and what action follows.

#### 3. Human activity and law enforcement problem

The paper widens the management problem beyond litter to illegal vehicle/boat activity.

Key points:

- Driving vehicles on beaches damages dunes, vegetation, sediment exchange, biodiversity, and visitor experience.
- Coastal management includes preventive, mitigating, removing, and behaviour-changing measures.
- AI monitoring could assist law enforcement and behaviour correction.

UAVape transfer:

- UAVape should be more cautious here. It can discuss cleanup tasking and stakeholder decision support, but should avoid heavy surveillance/law-enforcement framing unless ethically justified.

#### 4. Smart beach and governance intelligence framing

This is the paper's distinctive conceptual move.

Key points:

- Smart cities use data to model behaviour and support management decisions.
- Smart beaches can similarly use AI and data from cameras/robotic agents.
- Governance Intelligence is framed as decision support for public management.
- Geospatial distributions of litter can be visualised for coastal management.
- Dashboards and region-level models support faster insight.
- The paper introduces ecoCystem: an ecosystem combined with cyber-physical sensors and intelligent agents.

UAVape transfer:

- This strongly supports UAVape's future cleanup mapping layer:
  - detection dots;
  - heatmaps;
  - status dashboards;
  - evidence crops;
  - task queues.
- It also supports saying that "detection becomes governance/cleanup intelligence when converted into spatial and status-aware outputs."

#### 5. Technical contribution setup

The introduction closes by stating what was built.

Key points:

- A dataset of more than 20,000 images was collected.
- Methods include transfer learning on pretrained deep neural networks and a custom CNN inspired by InceptionV3.
- The system detects humans, cars, boats, and litter classes.
- Outputs can support modelling littering behaviour, law enforcement, recommendations, and cleanup planning.

UAVape transfer:

- This is a useful structure for UAVape's methodology: after the problem framing, state the system components, data sources, model/annotation methods, and decision-support outputs.

### Section 2: Machine intelligence for autonomous litter surveying and human activity monitoring

This section performs the role that UAVape's methodology/system architecture chapter can learn from.

What it does:

- Places the technical method inside information technology for coastal management.
- Mentions video surveillance, web portals, robotic agents, UAV marine litter mapping, and beach-cleaning robots.
- Frames computer vision as a possible vision system for robotic or monitoring agents.
- Defines Governance Intelligence as a decision-support layer for management.
- Shows an architecture for linking entities in the coastal environment through cloud computing/networking.
- Introduces CNNs at an accessible level for readers who are not deep learning specialists.
- Reviews related AI/trash classification work and transfer learning.

Key structural insight:

- The paper does not jump straight from "problem" to "model accuracy."
- It inserts an intermediate architecture layer: how data, AI, and governance decisions connect.

UAVape transfer:

- UAVape should similarly include a system architecture chapter before detailed implementation:
  - dataset engine;
  - COCO/YOLO data flow;
  - public dataset inspection;
  - future cleanup mapping layer.

### Section 2.1: Sources of the research data

What this section conveys:

- Real-world coastal scene analysis requires large labelled data.
- Object detection/classification in complex environments is data-hungry.
- Transfer learning can help when labelled task-specific data is limited.
- Their dataset combines several sources:
  - real coastal videos from Chamkhale Beach, Gilan, Iran;
  - smartphone videos/images;
  - 2000 project-specific litter images;
  - Google image search crawler;
  - ImageNet;
  - TrashNet.
- The authors acknowledge a major domain problem:
  - Google/ImageNet images often show clean, undamaged objects on white or synthetic backgrounds;
  - real litter is dirty, damaged, torn, compressed, and visually irregular.

UAVape transfer:

- This maps closely to UAVape's collection problem:
  - public/web images are useful but imperfect;
  - domain-specific real-world imagery is needed;
  - curation and metadata are essential because source images vary in realism.
- It supports explaining why UAVape uses review/curation, positive/negative/hard-negative categories, and failure-mode metadata rather than blindly accepting scraped images.

### Section 2.2: Pre-processing of the data

What this section conveys:

- Data augmentation was used to reduce overfitting and increase variation.
- Augmentations included shearing, rotation, and translation.
- Images were resized to 200 x 200 for the neural network.
- Dataset split: 80% train, 10% validation, 10% test.
- Annotation used LabelImg, producing XML files with class, path, size, and bounding box coordinates.
- XML annotations were converted to TFRecord for TensorFlow.
- Dataset had ten classes, roughly balanced at around 2000 images per class:
  - glass-bottle;
  - metal-can;
  - metal-container;
  - paper-container;
  - paper-cup;
  - plastic-bag;
  - plastic-bottle;
  - plastic-container;
  - plastic-cup;
  - plastic-tire.

UAVape transfer:

- This section is a good example of method transparency:
  - describe data sources;
  - describe cleaning/preprocessing;
  - describe annotation tools and format;
  - describe dataset splits;
  - describe class structure.
- UAVape should do the same for:
  - scrape/staging/ingest;
  - duplicate detection;
  - review/curation;
  - SAM-assisted annotation;
  - COCO master;
  - YOLO pool export.

### Section 3: Experimental results and discussions

What this section does:

- Compares multiple pretrained deep architectures.
- Selects InceptionV3 because model accuracies were broadly comparable and it was simpler.
- Trains a custom smaller CNN inspired by InceptionV3 for litter classification.
- Reports training/validation accuracy and shows example predictions.
- Tests object detection for people, boats, cars, motorcycles, chairs, and other coastal objects.
- Uses IoU to evaluate object detection bounding boxes.
- Discusses limitations and deployment implications.

Key findings:

- Several architectures produced around 90% classification accuracy.
- DenseNet201 reportedly achieved the strongest listed result among compared networks.
- The custom smaller CNN achieved around 89% training accuracy and 87% validation accuracy.
- Fully visible larger litter was classified more accurately.
- Errors were mostly with partially covered, deformed, or damaged litter.
- InceptionV3 transfer learning detected coastal objects/vehicles with around 95% accuracy in the reported setup.
- The authors argue small custom networks may be viable when compute is limited.
- Accuracy depends on lighting, weather, scene complexity, and occlusion.
- Larger, more diverse datasets are needed for robust real-world deployment.

UAVape transfer:

- Useful parallel for discussing why UAVape's YOLO smoke test is not final performance.
- Supports the idea that real-world accuracy will depend on failure modes: visibility, deformation, lighting, background, occlusion.
- Strongly supports UAVape's failure-mode metadata schema.

### Conclusion: section memory

The conclusion states:

- The paper presented an AI framework for autonomous coastal litter surveying and human activity monitoring.
- It achieved reported 87% litter classification accuracy and 95% vehicle/object detection accuracy in the tested conditions.
- It can reduce cost and increase scale/speed of monitoring.
- It can support law enforcement and behaviour correction.
- It is limited by lighting and weather.
- Larger scenario-covering datasets are needed.

UAVape caution:

- This paper makes strong surveillance/law-enforcement claims. UAVape should not copy those claims directly unless ethically and practically justified.
- UAVape can safely use the decision-support logic: evidence-backed map outputs help managers and cleanup teams act.

### Concise answer bank: coastal GI paper

If asked "how did the coastal GI paper structure its argument?", answer:

- It starts with coastal environmental harm and litter as a management problem.
- It expands the issue from litter to human activity and illegal vehicle/boat access.
- It argues manual monitoring is expensive, slow, and hard to scale.
- It introduces smart coastal management and governance intelligence as the broader system frame.
- It then presents AI/computer vision as the technical mechanism inside that governance system.
- It explains dataset creation because task-specific coastal data was not available.
- It describes preprocessing, augmentation, annotation, and train/validation/test split.
- It evaluates models and reports classification/detection accuracy.
- It ends by translating AI outputs back into management uses: monitoring, law enforcement, behaviour correction, and future robotic cleaning.

If asked "what does this paper teach UAVape?", answer:

- Detection should be connected to operational intelligence, not left as raw model output.
- Dashboards, geospatial distribution, and management decisions are legitimate design-engineering outputs.
- Dataset realism matters: clean web images do not fully represent dirty, damaged, partially occluded real litter.
- Failure modes such as lighting, weather, visibility, deformation, and occlusion should be tracked.
- Be careful with surveillance/law-enforcement framing; UAVape's safer framing is cleanup decision support and evidence-backed tasking.

## Paper 4: UAV long-term coastal debris monitoring paper

Full title: `Unmanned Aerial Vehicles for Debris Survey in Coastal Areas: Long-Term Monitoring Programme to Study Spatial and Temporal Accumulation of the Dynamics of Beached Marine Litter`

Authors: Silvia Merlino, Marco Paterni, Andrea Berton, Luciano Massetti

Publication: Remote Sensing, 2020, 12, 1260

Source file: `/Users/zainahmad/Downloads/remotesensing-12-01260.pdf`

### One-line summary

This paper uses repeated low-altitude UAV surveys, orthomosaics, and semi-automatic visual mapping software to monitor spatial and temporal accumulation of beached marine litter in a protected coastal area, comparing UAV-derived results with standard manual surveys.

### What the paper is trying to do

The paper is not primarily an AI object-detection paper. It is a monitoring methodology paper. It asks:

- Can UAV surveys repeatedly map beached marine litter in a protected/isolated coastal area?
- Can georeferenced orthophotos support spatial and temporal accumulation analysis?
- Can UAV monitoring reduce labour and human disturbance?
- How does UAV-derived detection compare with standard manual survey protocols?
- What are the operational limits of UAV litter surveys?

### How the paper is organised

| Section | What it does structurally | What it conveys | UAVape insight |
|---|---|---|---|
| Abstract | States the monitoring gap, UAV method, protected-area study, visual interpretation workflow, and long-term distribution findings. | UAVs can support repeatable georeferenced monitoring and reveal spatial/temporal accumulation. | Useful for future cleanup maps and heatmap/temporal monitoring framing. |
| 1. Introduction | Builds the marine debris problem, explains coastal accumulation, why protected areas are hard to monitor, why UAVs fit, and identifies long-term dynamics as the gap. | The paper gradually narrows from marine litter problem to a precise monitoring-method question. | Good model for argument-led literature review. |
| 2. Materials and Methods | Gives study area, UAV hardware, survey design, image acquisition/processing, waste mapping software, and validation against known objects/manual surveys. | Strong example of transparent field methodology. | UAVape can use similar clarity for dataset pipeline stages and validation benchmarks. |
| 3. Results | Reports flights, orthomosaics, distribution maps, accumulation trends, flood event effects, and comparison with manual surveys. | Results are organised around what the monitoring method reveals, not model accuracy. | Useful for presenting dashboard/heatmap and dataset-state outputs as evidence. |
| 4. Discussion | Interprets accumulation dynamics, small-object limitations, manual vs UAV trade-offs, extreme events, wind/seasonality, time savings, and stakeholder usefulness. | The discussion explains why the method is useful despite imperfect detection. | Important for UAVape: utility can be broader than perfect box-level detection. |
| 5. Conclusions and Further Improvement | Summarises UAV value, limits, and future work including larger areas, ML recognition, weather integration, and operational constraints. | UAVs are valuable but limited by small objects, weather, flight constraints, and manual validation needs. | Good source for cautious future-work language. |

### Abstract: section memory

The abstract conveys:

- UAVs are increasingly accessible environmental monitoring tools.
- Marine debris in open water has been studied more than debris deposited along coasts.
- Coastal accumulation patterns remain less understood.
- UAVs can bridge this gap by increasing data collection while reducing human disturbance in protected areas.
- The study used geo-referenced RGB UAV imagery in a protected marine/coastal area near Pisa, Italy.
- The monitoring programme lasted about ten months.
- Post-processing was based on visual interpretation of images.
- Outputs included localization, identification, spatial distribution, and temporal distribution of debris.
- The method is positioned as useful for isolated/protected areas and for stakeholders.

UAVape transfer:

- This is directly relevant to showing that map/heatmap outputs are not decorative; they are a known way to make litter monitoring useful.

### Introduction: detailed structure and key points

The introduction is very argument-led. It narrows in stages.

#### 1. Broad marine debris problem

Key points:

- Land-sea interfaces are sensitive and affected by human activity.
- Anthropogenic marine debris/marine litter is a growing issue.
- Offshore marine litter is increasingly studied, but coastal deposited litter is less understood.
- Beached marine litter can remain on coasts, fragment, photodegrade, and contribute to meso/microplastics.
- Rivers are important transport pathways from land to sea.

UAVape transfer:

- This is a strong example of connecting small visible litter to longer-term environmental harm.
- UAVape can similarly connect vapes to battery, plastic, metal, e-liquid, and micro-e-waste risk.

#### 2. Need for spatial and temporal mapping

Key points:

- There is an urgent need to map beaches spatially and temporally.
- Monitoring should identify accumulation hotspots, abundance, material type, and possible origin.
- Surveys should be consistent across time and territory.
- Protected marine areas are important but hard to access and clean.

UAVape transfer:

- Strong support for future cleanup mapping:
  - hotspots;
  - repeated detection;
  - spatial distribution;
  - temporal accumulation.

#### 3. Why UAVs fit

Key points:

- Satellite resolution is generally too coarse for beach waste.
- UAVs can provide sub-decimetre resolution.
- Commercial UAVs are accessible, repeatable, programmable, and suitable for orthomosaic generation.
- UAVs reduce human impact in protected areas.
- Existing UAV debris studies vary in processing: visual interpretation, spectral analysis, machine learning.
- The field lacks standardised acquisition/processing protocols.

UAVape transfer:

- Helps justify why image-derived litter mapping is a serious environmental monitoring method, even if UAVape currently uses staged/web imagery.
- Also supports the need for standardised pipeline design.

#### 4. Specific research gap

Key points:

- Most prior UAV work focused on detecting debris stocks in isolated areas.
- Less attention had been paid to long-term dynamics of accumulation in one area.
- Understanding vertical/cross-shore distribution requires repeated monitoring.
- Manual collection/cataloguing is labour-intensive.
- UAVs can reduce monitoring time and staffing.

UAVape transfer:

- Use this as a model for a crisp gap:
  - "Existing work detects litter, but operational use needs repeated, structured, auditable data that can become maps/tasks."

#### 5. Study setup preview

Key points:

- They monitored a selected protected beach area for about a year.
- UAVs captured georeferenced RGB images.
- Post-processing localized and identified litter from orthophotos.
- Software estimated typology, quantity, density, position, and accumulation rate.
- Flight altitude and image resolution were chosen to detect small BML such as caps/cotton buds.

UAVape transfer:

- This is a good methodology preview style: state the full pipeline before the detailed methods.

### Materials and Methods: detailed memory

This section is especially useful for dissertation method writing because it is precise and practical.

#### 2.1 Study area

What it does:

- Defines the exact physical context.
- Explains why the site is appropriate.
- Gives geographic/environmental characteristics.

Key points:

- Study area is a protected sandy beach inside SRPRK near Pisa, Italy.
- It lies between the Arno and Serchio rivers.
- Arno river transport and coastal currents affect debris accumulation.
- The area is protected and has limited tourism, helping isolate naturally transported debris from direct visitor litter.
- The selected strip is about 100 m long and 15 m wide from shoreline toward dunes.

UAVape insight:

- UAVape should clearly define its data domain, even if staged/web/current images are not a single field site.
- If future field data is collected, site context should be documented carefully.

#### 2.2 UAV characteristics

What it does:

- Justifies the sensing platform and data quality.

Key points:

- DJI Phantom 4 Pro v2 used.
- 20 MP camera, nadir gimbal, GPS/GLONASS, stable flight, programmable routes.
- Flight altitude selected to reach very high resolution.
- GSD is calculated from camera geometry and altitude.
- The paper explicitly ties image resolution to smallest detectable litter items.

UAVape insight:

- For future UAVape field collection, GSD/object pixel size should be planned around disposable vape size.
- For current web/staged data, the equivalent is scale-band metadata and image-resolution checks.

#### 2.3 Survey realization

What it does:

- Describes how the monitoring campaign was made repeatable.

Key points:

- Flight plans, takeoff/landing points, resolution, regulations, autonomy, and overlap were all planned.
- 70-80% overlap supported orthomosaic construction.
- Low altitude and stop-and-go capture reduced blur.
- Manual focus and fixed exposure reduced focus/brightness variation.
- Flight plans were memorised for repeated surveys.
- Beach was cleaned at set points, then monitored over time.
- Manual collection and cataloguing followed standard protocols for comparison.
- UAV surveys repeated every 10-15 days for months.

UAVape insight:

- This is a strong example of method repeatability and quality control.
- UAVape should describe repeatability in its own context:
  - staged scrape batches;
  - ingest validation;
  - duplicate rules;
  - metadata logs;
  - audit scripts;
  - COCO backups;
  - YOLO export manifest.

#### 2.4 Image acquisition and processing

What it does:

- Explains how raw UAV imagery becomes usable spatial data.

Key points:

- Drone Harmony used for automatic flight.
- Acquisition took about 21 minutes per survey.
- Photogrammetry and overlap created orthomosaics and digital elevation models.
- Agisoft Photoscan generated 3D spatial data, orthomosaics, and DEM.

UAVape insight:

- This is analogous to UAVape's raw image -> reviewed metadata -> COCO/YOLO transformation.
- Both papers show that raw images are not enough; they need processing into structured outputs.

#### 2.5 Data acquisition from images and data analysis

What it does:

- Describes the custom waste mapping software and validation metrics.

Key points:

- GPS EXIF data helped create georeferenced orthophotos.
- The goal was not just object count but spatial coverage, area, type, dimension, and density.
- A semi-automatic waste mapping software was developed.
- User identifies objects, software can draw shape automatically, manual correction possible.
- User assigns class/material.
- Software outputs number, GPS position, area, principal dimension, material type, size category, and pseudo-colour density map.
- Beach was divided into grid rectangles to compute local density.
- Outputs exported to CSV.
- Validation used known objects of known size placed on the beach.
- Errors were computed for object size estimation and object count estimation.

UAVape insight:

- This is very relevant to cleanup dashboard/wireframes:
  - geospatial map;
  - density heatmap;
  - CSV/manifest;
  - evidence of spatial coverage;
  - user correction/human audit.
- It also mirrors UAVape's human-in-the-loop annotation concept: automated/semi-automated proposal plus user correction.

### Results: detailed memory

The results are organised around monitoring value, not just raw detection.

#### Overall survey output

- 17 recognition flights from April 2019 to January 2020.
- Each flight produced an orthomosaic.
- Visual screening took about 60-80 minutes per orthomosaic using waste mapping software.

#### 3.1 Two-dimensional distribution

What it shows:

- UAV orthomosaics allowed spatial distribution maps of BML.
- Colour/pseudo-colour maps showed percentage surface area covered by debris.
- Results showed accumulation patterns over time.
- Waste accumulated more near the dune zone.
- Long-term monitoring enabled observation of accumulation dynamics from cleaned beach conditions.

UAVape transfer:

- This is the key precedent for heatmaps.
- UAVape cleanup mapping can say heatmaps make repeated detections interpretable for managers.

#### 3.2 Quantity, typology, and accumulation rate

What it shows:

- Waste quantity and accumulation rate varied by size class and time period.
- There was rapid accumulation in the first days after cleaning, then slower growth/equilibrium.
- Extreme events such as river flooding caused bursts of debris accumulation.
- Later monitoring showed return toward pre-event patterns.
- Autumn/winter had higher accumulation than spring/summer in this study.

UAVape transfer:

- Supports adding time/date filters and repeated detection consolidation in future cleanup mapping.
- Shows why detection status over time matters: new, persistent, collected, verified.

#### 3.3 Comparison with standard survey results

What it shows:

- Manual cleaning/cataloguing took about one full day per monitoring date.
- UAV-derived counts detected far fewer total objects than manual survey, mainly because small objects were missed.
- Medium and large object agreement was much better than small object agreement.
- UAV under-detected plastics and multimaterial categories because they were often small/difficult.

Important numerical pattern:

- Total UAV identification compared with manual survey was around 18-22% by item count.
- Medium/large objects had much higher agreement.
- Small objects had much lower agreement.

UAVape transfer:

- Crucial caution: image/UAV methods can miss small or hidden litter.
- For disposable vapes, small-object visibility must be explicitly validated.
- UAVape's failure-mode metadata should include scale, occlusion, clutter, surface, and visibility conditions.

### Discussion: detailed memory

The discussion is very useful because it interprets imperfect technical results in operational terms.

Main points:

- Orthographic maps enabled two-dimensional accumulation analysis that manual counting could not provide.
- BML accumulation near dunes is important because debris can be retained by trunks/vegetation and fragment into microplastics.
- Accumulation dynamics changed over time:
  - rapid initial growth after cleaning;
  - size-dependent changes;
  - later equilibrium;
  - extreme event disruption.
- UAV counting struggled with small objects.
- Reasons for UAV/manual discrepancy:
  - hidden items under trunks/objects;
  - buried items visible to humans but not UAVs;
  - transparent plastic films not detected by camera;
  - manual counting may include objects below protocol threshold.
- Extreme events and weather can change both accumulation and detectability.
- Wind affects distribution, especially low-density materials.
- The study focused more on accumulation dynamics than precise object classification.
- Aerial surveys save time and require fewer people than manual surveys.
- Georeferenced images provide information manual counts cannot provide.
- UAV monitoring could help protected areas plan cleaning campaigns by understanding accumulation timescales.

UAVape transfer:

- This is an excellent model for the Discussion chapter:
  - acknowledge limitations honestly;
  - explain what the method can reveal that manual methods cannot;
  - connect method outputs to management decisions;
  - separate technical accuracy from operational usefulness.

### Conclusions and further improvement: detailed memory

The conclusion states:

- Low-altitude UAVs provided high-resolution data for detecting plastic, metal, and other beached objects.
- Repeatable UAV surveys were useful for studying accumulation dynamics.
- UAV surveys reduce human impact and require fewer people.
- 2D/3D characterisation of monitored areas is valuable.
- Results showed accumulation depends on season, size class, and extreme events.
- UAV/manual comparison was good for medium/large objects but poor for small objects.
- Future work should:
  - expand to more beach stretches;
  - analyse distance from river mouths and obstacles;
  - test different UAVs and higher flight altitudes;
  - scan larger areas at lower resolution with detailed sampling in selected areas;
  - apply machine learning for object recognition;
  - cross-reference debris with weather, sea, wind, and extreme-event data;
  - handle operational constraints such as weather, wind, rain, sea aerosol, sand, lighting, battery, and flight interruptions.

UAVape transfer:

- Strong source for future fieldwork planning:
  - exact spatial mapping;
  - repeated monitoring;
  - weather/failure-mode metadata;
  - stakeholder scheduling of cleanup.

### Concise answer bank: UAV long-term monitoring paper

If asked "how did the UAV long-term monitoring paper structure its argument?", answer:

- It starts with the marine litter problem and the lack of knowledge about beached debris accumulation.
- It explains why spatial and temporal monitoring matters.
- It argues UAVs are useful because satellites are too coarse and manual surveys are labour-intensive.
- It identifies a precise gap: long-term dynamics of beached marine litter accumulation had not been well studied with UAVs.
- It then describes a repeatable UAV survey methodology: study area, UAV, flight planning, orthomosaics, waste mapping software, and validation.
- Results show spatial heatmap-like distribution, accumulation over time, seasonal/event effects, and comparison with manual surveys.
- Discussion explains both value and limitations: UAVs reveal spatial/temporal patterns but miss small/hidden/transparent objects.
- Conclusion recommends larger-area monitoring, machine learning, weather integration, and operational improvements.

If asked "what does this paper teach UAVape?", answer:

- Heatmaps and map distributions are serious environmental monitoring outputs, not just UI decoration.
- Repeated monitoring can reveal accumulation patterns that single-image detection cannot.
- UAV/image methods should be validated against manual/human inspection where possible.
- Small-object detection is a major limitation, which is directly relevant to vape litter.
- Stakeholder value can come from planning cleanup timing and prioritising hotspots.
- Human-in-the-loop tools remain valuable because fully automatic recognition misses edge cases.

## Combined Insights For UAVape's Methodology And Structure

### 1. Structure the methodology as a pipeline, not a model description

Both papers make the system logic visible:

- data acquisition;
- image processing;
- object/litter identification;
- geospatial or management output;
- stakeholder action.

For UAVape, the equivalent method chain is:

```text
Collect/scrape -> staging -> ingest/validate/deduplicate -> Review -> curate positive/negative/hard_negative -> metadata -> SAM-assisted annotation -> COCO master -> audit/export -> YOLO pool -> future detection-to-tasking
```

### 2. Explain why raw images are not enough

The papers show that useful litter management requires:

- structured data;
- spatial location;
- object category/type;
- evidence images;
- temporal monitoring;
- density/hotspot views;
- exportable records;
- human validation.

For UAVape, this supports the claim that the dataset engine is a design-engineering contribution, not clerical preprocessing.

### 3. Make stakeholder usefulness explicit

The coastal GI paper talks about dashboards, governance intelligence, recommendations, and region-level models. The UAV monitoring paper talks about protected-area managers planning cleaning campaigns.

For UAVape, stakeholder outputs should be:

- point map of detections;
- heatmap of vape litter density;
- evidence crop per detection;
- confidence score;
- hazard/status tag;
- cleanup status: uncollected, assigned, collected, verified, not found;
- task queue for cleaners or facilities teams.

### 4. Keep technical claims careful

Both papers expose limitations:

- poor weather and lighting;
- occlusion and partial visibility;
- buried/hidden/transparent litter;
- small-object under-detection;
- need for larger datasets;
- real-world deployment constraints.

For UAVape:

- do not claim robust field detection yet;
- do not claim cleanup deployment;
- do claim a reproducible, auditable dataset/perception pipeline and stakeholder-facing workflow concept.

### 5. Use failure-mode metadata as a bridge

These papers repeatedly mention conditions that affect detection:

- lighting;
- weather;
- occlusion;
- background complexity;
- object deformation/damage;
- size;
- location/zone;
- season/time;
- extreme events.

This directly supports UAVape's metadata schema:

- surface;
- lighting;
- occlusion;
- background clutter;
- condition;
- scale band;
- viewpoint;
- motion blur.

### 6. Use these papers to justify the cleanup mapping wireframes

The wireframes should be presented as a design response to literature-backed operational needs:

- litter must be localised, not just detected;
- managers need spatial overview and hotspots;
- cleaners need evidence, confidence, and task status;
- repeated detections should become actionable patterns;
- false positives and "not found" states must be handled.

### 7. How this changes UAVape's dissertation method section

When writing the methodology, include a short subsection such as:

`From detection outputs to cleanup intelligence`

It can say:

- Prior coastal/UAV litter studies show that litter detection becomes operationally useful when transformed into geospatial distributions, accumulation maps, or management dashboards.
- UAVape therefore includes a future cleanup mapping/workflow concept, kept separate from the current dataset engine.
- The current implemented system produces the structured data needed before such a layer can be trusted: curated images, COCO annotations, YOLO export, metadata, duplicate checks, and audit trails.
- The wireframes test whether future vape detections could become evidence-backed cleanup tasks.

## Quick Comparison Table

| Dimension | Coastal GI paper | UAV long-term monitoring paper | UAVape |
|---|---|---|---|
| Domain | Coastal smart management | Protected coastal beached marine litter | Disposable vape litter as hazardous micro-e-waste |
| Main output | Governance intelligence and AI monitoring framework | Georeferenced orthomosaics, accumulation maps, manual/UAV comparison | Dataset engine, COCO/YOLO data, future cleanup tasking concept |
| Detection style | CNN classification/detection, transfer learning, custom CNN | Semi-automatic visual interpretation of orthomosaics | SAM-assisted human-audited annotation and YOLO export |
| Operational layer | Dashboards, law enforcement, smart beach management | Cleanup planning, protected-area monitoring, accumulation timing | Evidence-backed detection map, heatmap, task queue |
| Key limitation | Needs larger data, weather/light constraints, real-world complexity | Small/hidden/transparent objects missed; weather and UAV constraints | Dataset still growing; smoke test not accuracy; no field deployment yet |
| Best dissertation use | Governance/decision-support framing | Heatmap, spatial-temporal monitoring, manual comparison, small-object caution | Central project contribution |

## Claims UAVape Can Borrow Safely

- Manual litter monitoring is labour-intensive and hard to scale.
- Image-based monitoring can increase speed, coverage, and repeatability.
- Geospatial distribution and heatmaps are useful management outputs.
- Detection systems need human validation and should account for false positives/hidden objects.
- Small-object litter is difficult to detect reliably from aerial imagery.
- Dataset realism and failure modes strongly affect model usefulness.
- Practical litter-management systems need more than a detector: they need monitoring, location, evidence, decision support, and cleanup workflow.

## Claims UAVape Should Avoid Borrowing Directly

- Do not claim law-enforcement automation unless the ethics and stakeholder case are fully developed.
- Do not claim real-time coastal governance or deployed smart-city integration.
- Do not claim field UAV monitoring unless performed.
- Do not claim reliable small-vape detection until validated with a larger dataset.
- Do not claim heatmaps are generated from real detections unless the current prototype/data supports that.

