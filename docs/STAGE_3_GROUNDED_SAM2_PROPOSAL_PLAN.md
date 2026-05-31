# Stage 3 Plan: GroundingDINO + SAM 2 Draft Proposal Workflow

## Purpose

This plan describes a future UAVape annotation workflow that uses image metadata and text prompts to generate draft object proposals automatically, while keeping human review as the source of truth.

The intended pipeline is:

```text
curated image + metadata
-> choose text prompt
-> GroundingDINO proposes object boxes
-> SAM 2 converts boxes into masks
-> draft proposal queue
-> human accepts / rejects / refines
-> accepted proposal becomes COCO annotation
```

This is not automatic labelling. The system should create candidate annotations for review. It must not write accepted COCO annotations unless the user explicitly accepts a proposal.

## Why This Helps UAVape

UAVape currently supports human-prompted SAM 2 annotation. GroundingDINO can add the missing text-prompt detection step by converting phrases such as `disposable vape` into candidate bounding boxes. SAM 2 can then turn those boxes into masks.

This approximates the useful annotation flow people often want from SAM 3:

```text
text prompt -> object proposal -> segmentation mask -> human audit
```

For UAVape, this could speed up annotation of curated positive images and provide a controlled way to inspect hard-negative distractors.

## Scope

In scope:

- Generate draft proposals for curated images.
- Use metadata/category to choose prompts.
- Use GroundingDINO for text-conditioned boxes.
- Use SAM 2 for masks from those boxes.
- Add a proposal review queue before COCO acceptance.
- Allow batch generation from a button.
- Preserve all existing human-audited COCO rules.

Out of scope for the first implementation:

- Automatic acceptance into COCO.
- Automatic curation changes.
- Training a detector from these proposals without review.
- Route planning or cleanup mapping.
- Replacing the existing SAM 2 manual annotation flow.
- Replacing the existing YOLO export workflow.

## Prompt Strategy

### Positive Images

For images marked as `positive`, the system should use vape-focused prompts, for example:

- `disposable vape`
- `vape`
- `e-cigarette`
- `small vape device`
- `discarded vape`

The first implementation should start conservatively with one or two prompts, then log which prompts produce useful proposals.

### Negative And Hard-Negative Images

Negative and hard-negative images should not become vape annotations automatically. They can be used to test whether the proposal system is being fooled by distractors.

Possible prompt groups:

- `highlighter`
- `pen`
- `marker`
- `plastic wrapper`
- `small plastic object`
- `coloured plastic object`
- `cylindrical object`

For hard negatives, the purpose is mainly audit and false-positive analysis:

```text
Does the text-guided proposal system confuse this object with a vape?
```

If these images are reviewed, they should enter a separate proposal review state, not accepted vape COCO annotations.

## Proposed User Flow

1. User opens the Annotate tab.
2. User clicks `Generate AI proposals`.
3. User chooses scope:
   - selected image only
   - all unannotated curated positives
   - all images matching a filter
4. Backend chooses prompts from image metadata/category.
5. GroundingDINO generates candidate boxes.
6. SAM 2 generates masks for the boxes.
7. Proposals are saved as drafts.
8. User opens `Review AI proposals`.
9. For each proposal, user can:
   - accept as COCO annotation
   - reject
   - refine with existing SAM tools
   - mark as missed / poor proposal
   - add review notes
10. Only accepted proposals are written into `coco_master.json`.

## Batch Behaviour

The batch generator should be resumable and auditable.

Recommended behaviour:

- Process images in small batches.
- Show progress: queued, running, succeeded, failed, no proposal.
- Allow stop/pause.
- Do not create duplicate proposals if the same image/prompt already has an active draft.
- Log all failures without stopping the whole batch.
- Keep proposal generation separate from proposal acceptance.

Avoid one long opaque request that silently processes the whole dataset.

## Backend Plan

### New Service

Create a new optional service:

```text
backend/services/grounded_proposal_service.py
```

Responsibilities:

- Load proposal configuration.
- Select prompts from metadata/category.
- Call GroundingDINO.
- Call SAM 2.
- Save draft proposal records.
- Return proposal summaries.

GroundingDINO/SAM dependencies should be optional and isolated. The main FastAPI app should still start even if the proposal environment is unavailable.

### Optional Script Wrapper

Create a script wrapper for easier debugging:

```text
scripts/generate_grounded_sam2_proposals.py
```

Example future command:

```bash
python3 scripts/generate_grounded_sam2_proposals.py \
  --image-id IMAGE_ID \
  --prompt "disposable vape"
```

### Proposed Endpoints

Minimum useful endpoints:

```text
GET  /api/ai-proposals/config
POST /api/ai-proposals/generate
GET  /api/ai-proposals/queue
GET  /api/ai-proposals/{proposal_id}
POST /api/ai-proposals/{proposal_id}/accept
POST /api/ai-proposals/{proposal_id}/reject
```

Possible later endpoints:

```text
POST /api/ai-proposals/batch
POST /api/ai-proposals/{proposal_id}/refine
GET  /api/ai-proposals/stats
```

## Data Storage Plan

Draft proposals should be stored outside the accepted COCO master file until reviewed.

Recommended lightweight storage:

```text
data/annotations/grounded_sam2_proposals.jsonl
```

If preview masks or overlays become large, store them separately:

```text
data/annotations/ai_proposal_artifacts/
```

Large generated artifacts should be ignored by Git unless there is a specific reason to keep a small audit sample.

### Proposal Record Fields

Suggested JSONL fields:

```json
{
  "proposal_id": "uuid",
  "image_id": "uavape-image-id",
  "filename": "image.jpg",
  "local_path": "data/images/curated/image.jpg",
  "image_category": "positive",
  "metadata_snapshot": {},
  "prompt": "disposable vape",
  "prompt_source": "positive_default",
  "dino_model": "groundingdino_variant",
  "sam_model": "sam2_variant",
  "box_xyxy": [0, 0, 0, 0],
  "box_score": 0.0,
  "mask_score": 0.0,
  "mask_encoding": "rle-or-polygon-reference",
  "status": "draft",
  "created_at": "timestamp",
  "reviewed_at": null,
  "review_decision": null,
  "review_notes": null,
  "accepted_coco_annotation_id": null
}
```

Possible statuses:

```text
draft
accepted
rejected
needs_review
refined
failed
no_proposal
```

## Frontend Plan

### Annotate Tab Additions

Add a compact proposal control panel:

- `Generate AI proposals`
- scope selector
- prompt preview
- proposal queue count
- progress/status
- `Review AI proposals`

Suggested copy:

```text
AI proposals are draft annotations. They are not added to COCO until you accept them.
```

### Proposal Review View

Each proposal should show:

- image thumbnail/full view
- mask overlay
- bounding box
- prompt used
- confidence score
- source metadata/category
- buttons:
  - `Accept as COCO annotation`
  - `Reject`
  - `Refine with SAM`
  - `Needs review`

For positives, acceptance creates a vape COCO annotation.

For negatives/hard negatives, proposals should default to rejection/audit unless the user explicitly changes the image category and annotation intent.

## Safety Rules

- Do not auto-accept proposals.
- Do not write to `coco_master.json` unless the user clicks accept.
- Do not delete images.
- Do not move curated/rejected/review files.
- Do not change curation stage.
- Do not overwrite metadata.
- Do not overwrite query config.
- Do not change YOLO export logic.
- Keep existing SAM 2 manual annotation available.
- Create backups before any COCO write.
- Keep proposal logs audit-friendly.

## SAHI / Tiling Note

SAHI is relevant later for small-object UAV imagery because it slices large images into smaller tiles before detection. That can make tiny distant vapes appear larger to the detector.

For this proposal workflow, SAHI could be used in two places later:

1. Proposal generation: run GroundingDINO on tiles for high-resolution images.
2. YOLO inference: run the trained detector on tiles for small-object detection.

It should not be added to the first version unless normal full-image proposals fail on high-resolution or distant vape images.

## Risks

| Risk | Why It Matters | Mitigation |
| --- | --- | --- |
| False proposals | DINO may detect similar objects as vapes | Keep all outputs as draft proposals |
| Missed small vapes | Far-away objects may be too small | Add SAHI/tiling later |
| Heavy dependencies | GroundingDINO/SAM 2 may complicate setup | Use optional external environment |
| Over-trusting AI labels | Could reduce annotation quality | Require human acceptance and logs |
| Negative-image confusion | Distractors may be proposed | Treat as audit evidence, not vape annotations |
| Duplicate proposals | Batch runs may repeat work | Use image_id + prompt + model dedupe |

## Verification Plan

First implementation should be tested on a tiny controlled set.

Minimum tests:

1. Generate proposals for 3 curated positive images.
2. Confirm proposals are saved as drafts only.
3. Confirm COCO is unchanged before acceptance.
4. Accept one proposal and confirm it becomes a valid COCO annotation.
5. Reject one proposal and confirm COCO is unchanged.
6. Run on one hard-negative image and confirm no vape annotation is created automatically.
7. Restart/resume batch and confirm proposals are not duplicated.
8. Run:

```bash
python3 scripts/audit_annotations.py
python3 scripts/export_coco_to_yolo_pool.py
python3 -m compileall -q backend
```

## Dissertation Framing

This should be described as:

```text
text-guided proposal generation with human-audited SAM-assisted annotation
```

Use:

- `draft proposal`
- `human-audited`
- `annotation acceleration`
- `COCO-compatible review workflow`

Avoid:

- `automatic labelling`
- `fully automated annotation`
- `SAM detects vapes`
- `GroundingDINO replaces the annotator`

The strongest dissertation claim is that UAVape can extend from manual SAM prompting toward a semi-automated, auditable annotation pipeline while preserving human control over the accepted dataset.

## Recommended Stage Breakdown

### Stage 3A: Proposal Planning And Environment Check

- Confirm GroundingDINO/SAM 2 install path.
- Run one local image through prompt -> box -> mask manually.
- Document dependency setup.

### Stage 3B: Script-Level Prototype

- Add script wrapper.
- Generate proposal JSON for one image.
- Save draft proposal without touching COCO.

### Stage 3C: Backend Integration

- Add proposal service and endpoints.
- Add queue/list/read/accept/reject operations.
- Keep dependencies optional.

### Stage 3D: Frontend Review Queue

- Add Annotate tab proposal controls.
- Add proposal review UI.
- Add accept/reject/refine actions.

### Stage 3E: Batch Proposal Generation

- Add selected-image and filtered-batch modes.
- Add progress, resume, and logging.

### Stage 3F: Small-Object Improvements

- Evaluate whether SAHI/tiling improves proposals for distant UAV-style images.
- Add only if needed.

