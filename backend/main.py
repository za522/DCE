from __future__ import annotations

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
from .services.collection_service import (
    collection_config,
    force_ingest_duplicate,
    last_run,
    query_suggestions,
    resolve_staged_file,
    resolve_staged_thumbnail,
    scrape_and_ingest,
)
from .services.curation_service import approve_review_image, reject_review_image
from .services.dataset_state_service import dataset_state, metadata_folder_diagnostics
from .services.image_service import (
    get_stage_images,
    resolve_curated_image,
    resolve_image,
    resolve_thumbnail,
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
from .services.script_service import run_script, script_availability


app = FastAPI(title="UAVape Dataset Engine API", version="0.1.0")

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


class QuerySuggestionsRequest(BaseModel):
    category: Literal["positive", "negative", "hard_negative"]
    prompt: str = ""
    provider: str = "None"


class ScrapeAndIngestRequest(BaseModel):
    category: Literal["positive", "negative", "hard_negative"]
    queries: list[str]
    max_images_per_query: int = 2
    rate_limit_delay: float | None = None
    slow_mode: bool = False
    backend: str = "bing"


class ForceIngestRequest(BaseModel):
    candidate_path: str
    matched: dict[str, Any]
    category: Literal["positive", "negative", "hard_negative"]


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
    state = dataset_state()
    pools = split_images_by_annotation()
    return {
        "project_root": str(PROJECT_ROOT),
        "dataset_state": state,
        "review_images": state["review"]["review_queue_count"],
        "rejected_images": state["review"]["rejected_count"],
        "curated_positives": len(pools["all"]),
        "annotated_positives": len(pools["annotated"]),
        "unannotated_positives": len(pools["unannotated"]),
        "coco_images": state["coco"]["coco_images"],
        "coco_annotations": state["coco"]["coco_annotations"],
        "images_with_annotations": state["coco"]["images_with_annotations"],
        "images_needing_annotation": state["annotation"]["unannotated_positive_images"],
        "dataset_composition": state["composition"],
        "review_queue_consistency": {
            "review_folder_files": state["review"]["folder_counts"]["review"],
            "metadata_review_records": state["review"]["metadata_stage_counts"]["review"],
            "matches": state["review"]["folder_counts"]["review"] == state["review"]["metadata_stage_counts"]["review"],
        },
        "yolo_labels": {
            "label_files": state["audit_export"]["yolo_label_file_count"],
            "boxes": state["audit_export"]["yolo_bbox_count"],
        },
        "sam2": sam2_status(),
    }


@app.get("/api/dataset/state")
def get_dataset_state() -> dict[str, Any]:
    return dataset_state()


@app.get("/api/dataset/diagnostics/metadata-files")
def get_metadata_file_diagnostics() -> dict[str, Any]:
    return metadata_folder_diagnostics()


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


@app.get("/api/collection/config")
def get_collection_config() -> dict[str, Any]:
    return collection_config()


@app.post("/api/collection/query-suggestions")
def get_query_suggestions(body: QuerySuggestionsRequest) -> dict[str, Any]:
    try:
        return query_suggestions(body.category, body.prompt, body.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/collection/scrape-and-ingest")
def run_scrape_and_ingest(body: ScrapeAndIngestRequest) -> dict[str, Any]:
    try:
        return scrape_and_ingest(
            category=body.category,
            queries=body.queries,
            max_per_query=body.max_images_per_query,
            rate_limit_delay=body.rate_limit_delay,
            slow_mode=body.slow_mode,
            backend=body.backend,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/collection/last-run")
def get_collection_last_run() -> dict[str, Any]:
    return last_run()


@app.get("/api/collection/staged/{run_id}/{category}/{filename}/file")
def staged_collection_file(run_id: str, category: Literal["positive", "negative", "hard_negative"], filename: str) -> FileResponse:
    try:
        path = resolve_staged_file(run_id, category, filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Staged image not found")
    return FileResponse(path)


@app.get("/api/collection/staged/{run_id}/{category}/{filename}/thumbnail")
def staged_collection_thumbnail(run_id: str, category: Literal["positive", "negative", "hard_negative"], filename: str) -> FileResponse:
    try:
        path = resolve_staged_thumbnail(run_id, category, filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Staged image not found")
    return FileResponse(path)


@app.post("/api/collection/force-ingest")
def force_ingest_collection_duplicate(body: ForceIngestRequest) -> dict[str, Any]:
    try:
        return force_ingest_duplicate(body.candidate_path, body.matched, body.category)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Candidate image not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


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


@app.get("/api/export/status")
def export_status() -> dict[str, Any]:
    return script_availability()


@app.post("/api/audit/annotations")
def run_annotation_audit() -> dict[str, Any]:
    return run_script("annotation_audit")


@app.post("/api/audit/duplicates")
def run_duplicate_audit() -> dict[str, Any]:
    return run_script("duplicate_audit")


@app.post("/api/export/yolo")
def run_yolo_export() -> dict[str, Any]:
    return run_script("yolo_export")


@app.post("/api/export/manifest")
def run_manifest_export() -> dict[str, Any]:
    return run_script("manifest")


@app.post("/api/report/dataset")
def run_dataset_report() -> dict[str, Any]:
    return run_script("dataset_report")
