# Open Design Brief: UAVape Cleanup Mapping Wireframe Pack

Use this brief in Open Design when generating or refining the wireframe pack.

Recommended Open Design skills:

- `wireframe-sketch` for first-pass structure
- `dashboard` for manager/council/facilities screens
- `mobile-app` for cleaner task screens
- `critique` for review and refinement

## Prompt

Create a stakeholder-facing wireframe pack called:

> UAVape Cleanup Mapping Wireframe Pack

Purpose:

Translate disposable vape detections into cleanup-ready decision support for cleaners, facilities teams and councils.

This is not production geospatial software and not route optimisation. It is a user-centred design prototype for stakeholder feedback.

Core story:

```text
Dataset construction -> Vape detection -> Cleanup decision support
```

Design two user modes:

1. Manager / council / facilities dashboard
   - map of detections
   - heatmap of hotspots
   - filters by date, confidence and status
   - priority zones
   - task queue
   - progress summary

2. Cleaner mobile view
   - assigned tasks
   - nearest or priority item
   - evidence crop
   - simple location guidance
   - mark collected
   - not found
   - needs review
   - optional verification photo state

Trust must be a central design theme. Every task should expose:

- detection crop
- confidence score
- location estimate
- status
- hazard label
- false-positive or not-found action
- verification option

Create six screens:

1. Supervisor Overview
   - map summary
   - heatmap toggle
   - task count
   - hotspot summary
   - progress/status cards

2. Detection Map
   - individual detection dots
   - confidence/status filters
   - date/time filter
   - selected detection preview

3. Hotspot Heatmap
   - density view of vape-litter clusters
   - priority zones
   - manager-oriented interpretation

4. Task Queue
   - prioritised cleanup items
   - statuses: uncollected, assigned, collected, verified
   - assigned team/cleaner if used
   - confidence/hazard badges

5. Evidence Detail
   - evidence crop
   - confidence score
   - timestamp
   - location estimate
   - hazard label
   - false-positive / needs-review option

6. Cleaner Mobile Task
   - assigned item
   - evidence crop
   - simple location guidance
   - action buttons: collected, not found, needs review
   - optional verification photo state

Visual style:

- clean operational interface
- restrained colour palette
- status colours that are understandable without being alarmist
- dense enough for operational work, but not cluttered
- no marketing-style landing page
- no route optimisation claims

Dissertation wording:

Use:

> I developed stakeholder-facing wireframes to test how detected vape litter could be translated into heatmaps, evidence-backed cleanup tasks and verification workflows.

Avoid:

> I used Open Design.

The design-engineering contribution is the workflow concept, not the tool.

