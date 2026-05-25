from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .services.coco_service import (
    annotations_for_filename,
    append_annotation,
    delete_annotation,
    load_coco_master,
    replace_annotation,
    split_images_by_annotation,
)
from .services.curation_service import approve_review_image, reject_review_image
from .services.image_service import (
    get_stage_images,
    list_image_files,
    rejected_dir,
    resolve_curated_image,
    resolve_image,
    resolve_thumbnail,
    review_dir,
)
from .services.metadata_service import (
    batch_update_metadata,
    get_record_by_filename,
    metadata_coverage,
    metadata_field_options,
    update_metadata_for_filename,
    validate_metadata_updates,
)
from .services.project import PROJECT_ROOT
from .services.sam_service import get_proposal, run_proposal, sam2_status


app = FastAPI(title="UAVape Annotation API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SamPrompt(BaseModel):
    filename: str
    prompt_type: Literal["point", "box"]
    point: dict[str, int] | None = None
    box: list[float] | None = None


class AcceptRequest(BaseModel):
    proposal_id: str | None = None
    proposal: dict[str, Any] | None = None


class ReplaceRequest(BaseModel):
    filename: str
    proposal_id: str | None = None
    proposal: dict[str, Any] | None = None


class MetadataPatch(BaseModel):
    updates: dict[str, Any]


class MetadataBatchPatch(BaseModel):
    filenames: list[str]
    updates: dict[str, Any]
    overwrite: bool = False


class CurationApproveRequest(BaseModel):
    image_category: Literal["positive", "negative", "hard_negative"]


def _proposal_from_request(body: AcceptRequest | ReplaceRequest) -> dict[str, Any]:
    if body.proposal_id:
        proposal = get_proposal(body.proposal_id)
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found. Re-run SAM 2.")
        return proposal
    if body.proposal:
        return body.proposal
    raise HTTPException(status_code=400, detail="proposal_id or proposal is required")


@app.get("/api/status")
def status() -> dict[str, Any]:
    pools = split_images_by_annotation()
    coco = load_coco_master()
    return {
        "project_root": str(PROJECT_ROOT),
        "review_images": len(list_image_files(review_dir())),
        "rejected_images": len(list_image_files(rejected_dir())),
        "curated_positives": len(pools["all"]),
        "annotated_positives": len(pools["annotated"]),
        "unannotated_positives": len(pools["unannotated"]),
        "coco_images": len(coco.get("images", [])),
        "coco_annotations": len(coco.get("annotations", [])),
        "sam2": sam2_status(),
    }


@app.get("/api/images/curated-positive")
def curated_positive_images() -> dict[str, Any]:
    pools = split_images_by_annotation()
    return {
        "all": pools["all"],
        "annotated": pools["annotated"],
        "unannotated": pools["unannotated"],
        "counts": {
            "all": len(pools["all"]),
            "annotated": len(pools["annotated"]),
            "unannotated": len(pools["unannotated"]),
            "coco_annotations": pools["coco_annotation_count"],
        },
    }


@app.get("/api/images")
def images_by_stage(stage: Literal["review", "curated", "rejected"]) -> dict[str, Any]:
    items = get_stage_images(stage)
    return {
        "stage": stage,
        "images": items,
        "count": len(items),
    }


@app.get("/api/images/{filename}/file")
def image_file(filename: str) -> FileResponse:
    try:
        path = resolve_curated_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@app.get("/api/images/{filename}/thumbnail")
def image_thumbnail(filename: str) -> FileResponse:
    try:
        path = resolve_thumbnail(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@app.get("/api/images/{stage}/{filename}/file")
def staged_image_file(stage: Literal["review", "curated", "rejected"], filename: str) -> FileResponse:
    try:
        path = resolve_image(filename, stage)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@app.get("/api/images/{stage}/{filename}/thumbnail")
def staged_image_thumbnail(stage: Literal["review", "curated", "rejected"], filename: str) -> FileResponse:
    try:
        path = resolve_thumbnail(filename, stage=stage)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@app.post("/api/curation/{filename}/approve")
def approve_image(filename: str, body: CurationApproveRequest) -> dict[str, Any]:
    try:
        result = approve_review_image(filename, body.image_category)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Review image not found")
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"ok": True, **result}


@app.post("/api/curation/{filename}/reject")
def reject_image(filename: str) -> dict[str, Any]:
    try:
        result = reject_review_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Review image not found")
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"ok": True, **result}


@app.get("/api/annotations/{filename}")
def get_annotations(filename: str) -> dict[str, Any]:
    coco = load_coco_master()
    anns = annotations_for_filename(coco, filename)
    return {
        "filename": filename,
        "count": len(anns),
        "annotations": anns,
    }


@app.post("/api/sam2/propose")
def propose_sam2(prompt: SamPrompt) -> dict[str, Any]:
    result = run_proposal(prompt.filename, prompt.prompt_type, prompt.point, prompt.box)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/api/annotations/{filename}/accept")
def accept_annotation(filename: str, body: AcceptRequest) -> dict[str, Any]:
    proposal = _proposal_from_request(body)
    result = append_annotation(filename, proposal)
    return {"ok": True, **result}


@app.delete("/api/annotations/{annotation_id}")
def delete_existing_annotation(annotation_id: int) -> dict[str, Any]:
    result = delete_annotation(annotation_id)
    if result.get("removed") == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"ok": True, **result}


@app.post("/api/annotations/{annotation_id}/replace")
def replace_existing_annotation(annotation_id: int, body: ReplaceRequest) -> dict[str, Any]:
    proposal = _proposal_from_request(body)
    result = replace_annotation(annotation_id, body.filename, proposal)
    if result.get("removed") == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"ok": True, **result}


@app.get("/api/metadata/{filename}")
def get_metadata(filename: str) -> dict[str, Any]:
    record = get_record_by_filename(filename)
    if not record:
        raise HTTPException(status_code=404, detail="Metadata not found")
    return {"filename": filename, "metadata": record, "options": metadata_field_options()}


@app.patch("/api/metadata/{filename}")
def patch_metadata(filename: str, body: MetadataPatch) -> dict[str, Any]:
    allowed, errors = validate_metadata_updates(body.updates)
    if errors:
        raise HTTPException(status_code=400, detail=errors)
    if not allowed:
        raise HTTPException(status_code=400, detail="No valid metadata fields supplied")
    updated = update_metadata_for_filename(filename, allowed)
    if not updated:
        raise HTTPException(status_code=404, detail="Metadata not found")
    record = get_record_by_filename(filename)
    return {"ok": True, "filename": filename, "updates": allowed, "metadata": record}


@app.get("/api/metadata/coverage/summary")
def get_metadata_coverage() -> dict[str, Any]:
    return metadata_coverage()


@app.patch("/api/metadata/batch/apply")
def patch_metadata_batch(body: MetadataBatchPatch) -> dict[str, Any]:
    unique_filenames = list(dict.fromkeys(body.filenames))
    if not unique_filenames:
        raise HTTPException(status_code=400, detail="At least one filename is required")
    result = batch_update_metadata(unique_filenames, body.updates, body.overwrite)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("errors", ["Batch metadata update failed"]))
    return result


def _run_script(script_name: str) -> dict[str, Any]:
    script = PROJECT_ROOT / "scripts" / script_name
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


@app.post("/api/audit/annotations")
def run_annotation_audit() -> dict[str, Any]:
    return _run_script("audit_annotations.py")


@app.post("/api/export/yolo")
def run_yolo_export() -> dict[str, Any]:
    return _run_script("convert_coco_to_yolo.py")
