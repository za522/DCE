# UAVape Cleanup Mapping Wireframe Pack

This folder contains stakeholder-facing wireframes for the future UAVape detection-to-tasking layer.

The wireframes are not production software and are not part of the React/FastAPI dataset engine. They are a design prototype for testing whether vape detections can become useful cleanup decisions for cleaners, facilities teams and councils.

## Core Purpose

Translate vape detections into cleanup-ready decision support:

```text
Dataset construction -> Vape detection -> Cleanup decision support
```

The wireframes test whether users can understand:

- where the vape is
- how confident the detection is
- what evidence supports the detection
- whether the item should be treated as hazardous
- who should collect it
- whether it has been collected or verified

## Files

- `index.html` - standalone interactive wireframe pack
- `stakeholder_feedback_guide.md` - interview script, rating questions and qualitative themes
- `open_design_brief.md` - prompt/brief for regenerating or refining the pack in Open Design

Open `index.html` directly in a browser.

## Screens Included

1. Supervisor Overview
2. Detection Map
3. Hotspot Heatmap
4. Task Queue
5. Evidence Detail
6. Cleaner Mobile Task

## Design Scope

In scope:

- manager dashboard concept
- cleaner mobile task concept
- map points
- hotspot heatmap
- task status workflow
- evidence crop and confidence
- false-positive / not-found handling
- verification workflow

Out of scope:

- live geospatial software
- GPS integration
- real route optimisation
- real-time assignment
- deployed cleanup operations
- claims of robust detector accuracy

## Dissertation Wording

Use:

> I developed stakeholder-facing wireframes to test how detected vape litter could be translated into heatmaps, evidence-backed cleanup tasks and verification workflows.

Avoid:

> I used Open Design.

Open Design is only the prototyping tool. The design-engineering contribution is the workflow concept.
