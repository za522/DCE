from __future__ import annotations

from typing import Any, Literal

import base64
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from .services.coco_service import (
    add_annotation_category,
    annotation_categories,
    annotations_for_filename,
    append_annotation,
    delete_annotation,
    load_coco_master,
    replace_annotation,
    split_images_by_annotation,
    update_annotation_geometry,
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
from .services.curation_service import approve_review_image, reclassify_curated_image, reject_review_image
from .services.dataset_state_service import batch_validation_summaries, dataset_state, metadata_folder_diagnostics
from .services.ai_proposal_service import (
    accept_proposal as accept_ai_proposal,
    create_sam2_box_draft,
    refine_proposal_box,
    generate_text_proposals,
    list_proposals,
    proposal_config,
    prompts_for_filename,
    reject_proposal as reject_ai_proposal,
)
from .services.annotation_session_service import log_annotation_session
from .services.batch_llm_summary_service import (
    generate_batch_llm_summary,
    get_batch_llm_summary,
    latest_batch_llm_summaries,
)
from .services.dataset_delete_service import archive_dataset_image
from .services.image_service import (
    get_curated_images_by_category,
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
from .services.metadata_suggestion_service import (
    attach_metadata_status,
    get_suggestion_status,
    log_metadata_review,
    metadata_review_summary,
    queue_metadata_suggestion,
)
from .services.model_session_service import end_session, session_status, start_session
from .services.project import PROJECT_ROOT
from .services.sam_service import get_proposal, run_proposal, sam2_status
from .services.sam2_review_service import log_sam2_event, sam2_review_summary
from .services.script_service import run_script, script_availability
from .services.synthetic_service import (
    clean_foreground_cutout,
    clean_foreground_cutouts,
    foreground_cleanup_preview,
    generate_synthetic_dataset,
    import_uavvaste_backgrounds,
    promote_generated_image,
    promote_visible_generated_images,
    reject_generated_image,
    render_clean_foreground_preview,
    resolve_background_image,
    reset_generated_decision,
    reset_clean_foreground,
    resolve_foreground_image,
    resolve_generated_image,
    synthetic_assets,
    synthetic_transform_preview,
    synthetic_status,
    upload_background_assets,
    upload_foreground_assets,
)
from .services.upload_service import ingest_uploaded_images, ingest_uploaded_videos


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
    prompt_type: Literal["point", "points", "box"]
    point: dict[str, int] | None = None
    points: list[dict[str, int]] | None = None
    box: list[float] | None = None


class AcceptRequest(BaseModel):
    proposal_id: str | None = None
    proposal: dict[str, Any] | None = None
    interaction: dict[str, Any] | None = None
    category_name: str = "vape"


class ReplaceRequest(BaseModel):
    filename: str
    proposal_id: str | None = None
    proposal: dict[str, Any] | None = None
    category_name: str = "vape"


class AnnotationGeometryPatch(BaseModel):
    bbox: list[float]
    segmentation: list[list[float]] | None = None


class AnnotationClassCreateRequest(BaseModel):
    name: str


class MetadataPatch(BaseModel):
    updates: dict[str, Any]


class MetadataBatchPatch(BaseModel):
    filenames: list[str]
    updates: dict[str, Any]
    overwrite: bool = False


class MetadataSuggestionQueueRequest(BaseModel):
    force: bool = False


class BatchLlmSummaryRequest(BaseModel):
    force: bool = False


class CurationApproveRequest(BaseModel):
    image_category: Literal["positive", "negative", "hard_negative"]


class CuratedReclassifyRequest(BaseModel):
    image_category: Literal["positive", "negative", "hard_negative", "reject"]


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


class SyntheticGenerateRequest(BaseModel):
    count: int = 25
    scale_min: float = 0.04
    scale_max: float = 0.18
    rotation_min: float = -180
    rotation_max: float = 180
    blur_max: float = 1.2
    noise: bool = True
    scale_preset: str = "custom"
    shadow: bool = True
    perspective_warp: bool = True
    partial_occlusion: bool = False
    background_category: str = "any"
    objects_per_image: int = 1
    noise_strength: int = 7
    shadow_strength: int = 65
    shadow_blur_max: float = 8.0
    perspective_strength: float = 8.0
    color_jitter: float = 0.12
    hue_jitter: float = 8.0
    foreground_source: str = "all"
    background_source: str = "all"


class SyntheticCleanCutoutsRequest(BaseModel):
    alpha_threshold: int = 16
    padding: int = 8


class SyntheticPromoteVisibleRequest(BaseModel):
    filenames: list[str] | None = None


class SyntheticTransformPreviewRequest(BaseModel):
    limit: int = 8
    rotation_min: float = -180
    rotation_max: float = 180
    blur_max: float = 1.2
    noise: bool = True
    shadow: bool = True
    perspective_warp: bool = True
    noise_strength: int = 7
    shadow_strength: int = 65
    shadow_blur_max: float = 8.0
    perspective_strength: float = 8.0
    color_jitter: float = 0.12
    hue_jitter: float = 8.0


class SyntheticImportUavvasteRequest(BaseModel):
    source_dir: str | None = None


class SyntheticAssetUploadItem(BaseModel):
    filename: str
    data_base64: str


class SyntheticAssetUploadRequest(BaseModel):
    files: list[SyntheticAssetUploadItem]


class RealImageUploadRequest(BaseModel):
    files: list[SyntheticAssetUploadItem]
    batch_id: str | None = None


class RealVideoUploadRequest(BaseModel):
    files: list[SyntheticAssetUploadItem]
    frame_interval_seconds: float = 1.0
    max_frames: int = 100
    skip_near_duplicates: bool = False
    similarity_threshold: float = 0.96


class AiProposalGenerateRequest(BaseModel):
    filenames: list[str]
    prompts: list[str] | None = None
    limit: int = 20


class AiProposalBoxDraftRequest(BaseModel):
    filename: str
    box_xyxy: list[float]
    prompt: str = "disposable vape"
    prompt_source: str = "manual_box"


class AiProposalRejectRequest(BaseModel):
    reason: str = "user_rejected"


class AiProposalBoxAdjustRequest(BaseModel):
    box_xyxy: list[float]


class ModelSessionRequest(BaseModel):
    mode: Literal["sam2", "grounded_sam2"]


class Sam2ReviewEventRequest(BaseModel):
    event: Literal["proposal_cleared", "polygon_edited"]
    filename: str | None = None
    proposal_id: str | None = None
    proposal: dict[str, Any] | None = None
    reason: str | None = None
    interaction: dict[str, Any] | None = None


class AnnotationSessionLogRequest(BaseModel):
    session: dict[str, Any]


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
        "model_session": session_status(),
    }


@app.get("/api/model-session/status")
def get_model_session_status() -> dict[str, Any]:
    return session_status()


@app.post("/api/model-session/start")
def start_model_session(body: ModelSessionRequest) -> dict[str, Any]:
    try:
        return start_session(body.mode)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/model-session/end")
def end_model_session() -> dict[str, Any]:
    return end_session()


@app.get("/api/dataset/state")
def get_dataset_state() -> dict[str, Any]:
    return dataset_state()


@app.get("/api/dataset/diagnostics/metadata-files")
def get_metadata_file_diagnostics() -> dict[str, Any]:
    return metadata_folder_diagnostics()


@app.get("/api/dataset/batch-validation-summary")
def get_batch_validation_summary() -> dict[str, Any]:
    return batch_validation_summaries()


@app.get("/api/dataset/batch-llm-summaries")
def get_batch_llm_summaries() -> dict[str, Any]:
    return {"ok": True, "summaries": latest_batch_llm_summaries()}


@app.get("/api/dataset/batch-llm-summaries/{batch_key}")
def get_single_batch_llm_summary(batch_key: str) -> dict[str, Any]:
    return get_batch_llm_summary(batch_key)


@app.post("/api/dataset/batch-llm-summaries/{batch_key}")
def post_batch_llm_summary(batch_key: str, body: BatchLlmSummaryRequest | None = None) -> dict[str, Any]:
    try:
        return generate_batch_llm_summary(batch_key, force=bool(body.force) if body else False)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Batch not found")
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/dataset/images/{filename}")
def delete_dataset_image(filename: str) -> dict[str, Any]:
    try:
        return archive_dataset_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")


@app.get("/api/images/curated-positive")
def curated_positive_images() -> dict[str, Any]:
    pools = split_images_by_annotation()
    hard_negatives = get_curated_images_by_category("hard_negative")
    return {
        "all": attach_metadata_status(pools["all"]),
        "annotated": attach_metadata_status(pools["annotated"]),
        "unannotated": attach_metadata_status(pools["unannotated"]),
        "hard_negatives": attach_metadata_status(hard_negatives),
        "counts": {
            "all": len(pools["all"]),
            "annotated": len(pools["annotated"]),
            "unannotated": len(pools["unannotated"]),
            "hard_negatives": len(hard_negatives),
            "coco_annotations": pools["coco_annotation_count"],
        },
    }


@app.get("/api/images")
def images_by_stage(stage: Literal["review", "curated", "rejected"]) -> dict[str, Any]:
    items = attach_metadata_status(get_stage_images(stage))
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
        if body.image_category in {"positive", "hard_negative"}:
            try:
                result["metadata_suggestion"] = queue_metadata_suggestion(filename)
            except Exception as exc:
                result["metadata_suggestion"] = {
                    "filename": filename,
                    "status": "failed",
                    "message": f"Metadata enrichment could not be queued: {exc}",
                }
        else:
            result["metadata_suggestion"] = {
                "filename": filename,
                "status": "not_applicable",
                "message": "Metadata enrichment is queued only for positives and hard negatives.",
            }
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


@app.post("/api/curated/{filename}/reclassify")
def reclassify_curated(filename: str, body: CuratedReclassifyRequest) -> dict[str, Any]:
    try:
        result = reclassify_curated_image(filename, body.image_category)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Curated image not found")
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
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


@app.get("/api/synthetic/status")
def get_synthetic_status(limit: int = 250) -> dict[str, Any]:
    return synthetic_status(limit=limit)


@app.get("/api/synthetic/assets")
def get_synthetic_assets() -> dict[str, Any]:
    return synthetic_assets()


def _decode_upload_items(items: list[SyntheticAssetUploadItem]) -> list[tuple[str, bytes]]:
    decoded = []
    for item in items:
        data = item.data_base64.split(",", 1)[-1]
        decoded.append((item.filename, base64.b64decode(data)))
    return decoded


@app.post("/api/uploads/images")
def upload_real_images(body: RealImageUploadRequest) -> dict[str, Any]:
    try:
        return ingest_uploaded_images(_decode_upload_items(body.files), batch_id=body.batch_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/uploads/videos")
def upload_real_videos(body: RealVideoUploadRequest) -> dict[str, Any]:
    try:
        return ingest_uploaded_videos(
            _decode_upload_items(body.files),
            frame_interval_seconds=body.frame_interval_seconds,
            max_frames=body.max_frames,
            skip_near_duplicates=body.skip_near_duplicates,
            similarity_threshold=body.similarity_threshold,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=501, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/synthetic/assets/foregrounds/upload")
def upload_synthetic_foregrounds(body: SyntheticAssetUploadRequest) -> dict[str, Any]:
    return upload_foreground_assets(_decode_upload_items(body.files))


@app.post("/api/synthetic/assets/backgrounds/upload")
def upload_synthetic_backgrounds(body: SyntheticAssetUploadRequest) -> dict[str, Any]:
    return upload_background_assets(_decode_upload_items(body.files))


@app.post("/api/synthetic/assets/backgrounds/import-uavvaste")
def import_synthetic_uavvaste_backgrounds(body: SyntheticImportUavvasteRequest | None = None) -> dict[str, Any]:
    try:
        return import_uavvaste_backgrounds(body.source_dir if body else None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/synthetic/generate")
def generate_synthetic_images(body: SyntheticGenerateRequest) -> dict[str, Any]:
    try:
        return generate_synthetic_dataset(
            count=body.count,
            scale_min=body.scale_min,
            scale_max=body.scale_max,
            rotation_min=body.rotation_min,
            rotation_max=body.rotation_max,
            blur_max=body.blur_max,
            noise=body.noise,
            scale_preset=body.scale_preset,
            shadow=body.shadow,
            perspective_warp=body.perspective_warp,
            partial_occlusion=body.partial_occlusion,
            background_category=body.background_category,
            objects_per_image=body.objects_per_image,
            noise_strength=body.noise_strength,
            shadow_strength=body.shadow_strength,
            shadow_blur_max=body.shadow_blur_max,
            perspective_strength=body.perspective_strength,
            color_jitter=body.color_jitter,
            hue_jitter=body.hue_jitter,
            foreground_source=body.foreground_source,
            background_source=body.background_source,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/synthetic/transform-preview")
def preview_synthetic_transforms(body: SyntheticTransformPreviewRequest) -> dict[str, Any]:
    try:
        return synthetic_transform_preview(
            limit=body.limit,
            rotation_min=body.rotation_min,
            rotation_max=body.rotation_max,
            blur_max=body.blur_max,
            noise=body.noise,
            shadow=body.shadow,
            perspective_warp=body.perspective_warp,
            noise_strength=body.noise_strength,
            shadow_strength=body.shadow_strength,
            shadow_blur_max=body.shadow_blur_max,
            perspective_strength=body.perspective_strength,
            color_jitter=body.color_jitter,
            hue_jitter=body.hue_jitter,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/synthetic/clean-cutouts")
def clean_synthetic_cutouts(body: SyntheticCleanCutoutsRequest) -> dict[str, Any]:
    return clean_foreground_cutouts(body.alpha_threshold, body.padding, flagged_only=True)


@app.get("/api/synthetic/foreground-cleanup-preview")
def get_synthetic_foreground_cleanup_preview(alpha_threshold: int = 16, padding: int = 8) -> dict[str, Any]:
    return foreground_cleanup_preview(alpha_threshold, padding)


@app.get("/api/synthetic/generated/{filename}/file")
def synthetic_generated_file(filename: str) -> FileResponse:
    try:
        path = resolve_generated_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic image not found")
    return FileResponse(path)


@app.get("/api/synthetic/foregrounds/{filename}/file")
def synthetic_foreground_file(filename: str, cleaned: bool = False) -> FileResponse:
    try:
        path = resolve_foreground_image(filename, cleaned=cleaned)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic foreground not found")
    return FileResponse(path)


@app.get("/api/synthetic/backgrounds/{source}/{filename}/file")
def synthetic_background_file(source: str, filename: str) -> FileResponse:
    try:
        path = resolve_background_image(source, filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic background not found")
    return FileResponse(path)


@app.get("/api/synthetic/foregrounds/{filename}/clean-preview/file")
def synthetic_foreground_clean_preview_file(filename: str, alpha_threshold: int = 16, padding: int = 8) -> Response:
    try:
        content = render_clean_foreground_preview(filename, alpha_threshold, padding)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic foreground not found")
    return Response(content=content, media_type="image/png")


@app.post("/api/synthetic/foregrounds/{filename}/clean")
def clean_synthetic_cutout(filename: str, body: SyntheticCleanCutoutsRequest) -> dict[str, Any]:
    try:
        return clean_foreground_cutout(filename, body.alpha_threshold, body.padding)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic foreground not found")


@app.delete("/api/synthetic/foregrounds/{filename}/clean")
def reset_synthetic_cutout(filename: str) -> dict[str, Any]:
    try:
        return reset_clean_foreground(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Cleaned synthetic foreground not found")


@app.post("/api/synthetic/generated/{filename}/promote")
def promote_synthetic_generated_image(filename: str) -> dict[str, Any]:
    try:
        return promote_generated_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic image or label not found")


@app.post("/api/synthetic/generated/{filename}/reject")
def reject_synthetic_generated_image(filename: str) -> dict[str, Any]:
    try:
        return reject_generated_image(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic image not found")


@app.post("/api/synthetic/generated/{filename}/reset")
def reset_synthetic_generated_decision(filename: str) -> dict[str, Any]:
    try:
        return reset_generated_decision(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Synthetic image not found")


@app.post("/api/synthetic/promote-visible")
def promote_synthetic_visible(body: SyntheticPromoteVisibleRequest | None = None) -> dict[str, Any]:
    return promote_visible_generated_images(body.filenames if body else None)


@app.get("/api/annotations/{filename}")
def get_annotations(filename: str) -> dict[str, Any]:
    coco = load_coco_master()
    anns = annotations_for_filename(coco, filename)
    return {
        "filename": filename,
        "count": len(anns),
        "annotations": anns,
    }


@app.get("/api/annotation-classes")
def get_annotation_classes() -> dict[str, Any]:
    coco = load_coco_master()
    return {"classes": annotation_categories(coco)}


@app.post("/api/annotation-classes")
def create_annotation_class(body: AnnotationClassCreateRequest) -> dict[str, Any]:
    try:
        return {"ok": True, **add_annotation_category(body.name)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/sam2/propose")
def propose_sam2(prompt: SamPrompt) -> dict[str, Any]:
    result = run_proposal(prompt.filename, prompt.prompt_type, prompt.point, prompt.box, prompt.points)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])
    if result.get("proposal"):
        log_sam2_event(
            "proposal_created",
            filename=prompt.filename,
            proposal_id=result.get("proposal_id"),
            proposal=result.get("proposal"),
            extra={"prompt_type": prompt.prompt_type, "point": prompt.point, "points": prompt.points, "box": prompt.box},
        )
    return result


@app.post("/api/sam2/review-event")
def record_sam2_review_event(body: Sam2ReviewEventRequest) -> dict[str, Any]:
    record = log_sam2_event(
        body.event,
        filename=body.filename,
        proposal_id=body.proposal_id,
        proposal=body.proposal,
        reason=body.reason,
        extra={"interaction": body.interaction} if body.interaction else None,
    )
    return {"ok": True, "event": record}


@app.get("/api/sam2/review-summary")
def get_sam2_review_summary() -> dict[str, Any]:
    return sam2_review_summary()


@app.post("/api/annotation-sessions")
def record_annotation_session(body: AnnotationSessionLogRequest) -> dict[str, Any]:
    return {"ok": True, "session": log_annotation_session(body.session)}


@app.get("/api/metadata/review-summary")
def get_metadata_review_summary() -> dict[str, Any]:
    return metadata_review_summary()


@app.get("/api/ai-proposals/config")
def get_ai_proposal_config() -> dict[str, Any]:
    return proposal_config()


@app.get("/api/ai-proposals/prompts/{filename}")
def get_ai_proposal_prompts(filename: str) -> dict[str, Any]:
    try:
        return prompts_for_filename(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")


@app.get("/api/ai-proposals/queue")
def get_ai_proposal_queue(status: str | None = None, filename: str | None = None, limit: int = 100) -> dict[str, Any]:
    return list_proposals(status=status, filename=filename, limit=limit)


@app.post("/api/ai-proposals/generate")
def generate_ai_proposals(body: AiProposalGenerateRequest) -> dict[str, Any]:
    if not body.filenames:
        raise HTTPException(status_code=400, detail="At least one filename is required")
    return generate_text_proposals(body.filenames, body.prompts, body.limit)


@app.post("/api/ai-proposals/box-draft")
def create_ai_box_draft(body: AiProposalBoxDraftRequest) -> dict[str, Any]:
    if len(body.box_xyxy) != 4:
        raise HTTPException(status_code=400, detail="box_xyxy must contain [x1, y1, x2, y2]")
    try:
        result = create_sam2_box_draft(body.filename, body.box_xyxy, body.prompt, body.prompt_source)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")
    return result


@app.post("/api/ai-proposals/{proposal_id}/accept")
def accept_ai_generated_proposal(proposal_id: str) -> dict[str, Any]:
    try:
        result = accept_ai_proposal(proposal_id)
        proposal = result.get("proposal") or {}
        annotation = result.get("annotation") or {}
        log_sam2_event(
            "proposal_accepted",
            filename=annotation.get("image_filename") or proposal.get("filename"),
            proposal_id=proposal_id,
            proposal=proposal.get("proposal"),
            annotation_id=annotation.get("id"),
            extra={"proposal_source": "groundingdino_sam2"},
        )
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proposal not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai-proposals/{proposal_id}/reject")
def reject_ai_generated_proposal(proposal_id: str, body: AiProposalRejectRequest) -> dict[str, Any]:
    try:
        result = reject_ai_proposal(proposal_id, body.reason)
        proposal = result.get("proposal") or {}
        log_sam2_event(
            "proposal_cleared",
            filename=proposal.get("filename"),
            proposal_id=proposal_id,
            proposal=proposal.get("proposal"),
            reason=body.reason,
            extra={"proposal_source": "groundingdino_sam2"},
        )
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proposal not found")


@app.post("/api/ai-proposals/{proposal_id}/box")
def adjust_ai_generated_proposal_box(proposal_id: str, body: AiProposalBoxAdjustRequest) -> dict[str, Any]:
    try:
        return refine_proposal_box(proposal_id, body.box_xyxy)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proposal not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/annotations/{filename}/accept")
def accept_annotation(filename: str, body: AcceptRequest) -> dict[str, Any]:
    proposal = _proposal_from_request(body)
    try:
        result = append_annotation(filename, proposal, body.category_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result.get("annotation", {}).get("source", "sam2") == "sam2":
        annotation_id = result.get("annotation", {}).get("id")
        interaction = {**body.interaction, "annotation_id": annotation_id} if body.interaction else None
        log_sam2_event(
            "proposal_accepted",
            filename=filename,
            proposal_id=proposal.get("proposal_id") or body.proposal_id,
            proposal=proposal,
            annotation_id=annotation_id,
            extra={"interaction": interaction} if interaction else None,
        )
    return {"ok": True, **result}


@app.delete("/api/annotations/{annotation_id}")
def delete_existing_annotation(annotation_id: int) -> dict[str, Any]:
    result = delete_annotation(annotation_id)
    if result.get("removed") == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    deleted = result.get("deleted_annotation") or {}
    if deleted.get("source", "sam2") == "sam2":
        log_sam2_event(
            "accepted_annotation_deleted",
            filename=result.get("filename"),
            annotation_id=annotation_id,
            reason="deleted_after_accept",
            extra={"deleted_bbox": deleted.get("bbox")},
        )
    return {"ok": True, **result}


@app.patch("/api/annotations/{annotation_id}")
def update_existing_annotation_geometry(annotation_id: int, body: AnnotationGeometryPatch) -> dict[str, Any]:
    try:
        result = update_annotation_geometry(annotation_id, body.bbox, body.segmentation)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result.get("updated") == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    log_sam2_event(
        "accepted_annotation_bbox_edited",
        filename=result.get("filename"),
        annotation_id=annotation_id,
        extra={"old_bbox": result.get("old_bbox"), "new_bbox": body.bbox},
    )
    return {"ok": True, **result}


@app.post("/api/annotations/{annotation_id}/replace")
def replace_existing_annotation(annotation_id: int, body: ReplaceRequest) -> dict[str, Any]:
    proposal = _proposal_from_request(body)
    try:
        result = replace_annotation(annotation_id, body.filename, proposal, body.category_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if result.get("removed") == 0:
        raise HTTPException(status_code=404, detail="Annotation not found")
    return {"ok": True, **result}


@app.get("/api/metadata/{filename}")
def get_metadata(filename: str) -> dict[str, Any]:
    record = get_record_by_filename(filename)
    if not record:
        raise HTTPException(status_code=404, detail="Metadata not found")
    return {"filename": filename, "metadata": record, "options": metadata_field_options()}


@app.get("/api/metadata-enrichment/status")
def metadata_enrichment_status() -> dict[str, Any]:
    return {
        "provider": "openai",
        "openai_api_key_present": bool(os.environ.get("OPENAI_API_KEY")),
        "enabled": bool(os.environ.get("OPENAI_API_KEY")),
    }


@app.get("/api/metadata-suggestions/{filename}")
def get_metadata_suggestion(filename: str) -> dict[str, Any]:
    if not get_record_by_filename(filename):
        raise HTTPException(status_code=404, detail="Metadata not found")
    return get_suggestion_status(filename)


@app.post("/api/metadata-suggestions/{filename}/queue")
def queue_metadata_enrichment(filename: str, body: MetadataSuggestionQueueRequest | None = None) -> dict[str, Any]:
    if not get_record_by_filename(filename):
        raise HTTPException(status_code=404, detail="Metadata not found")
    try:
        return queue_metadata_suggestion(filename, force=bool(body.force) if body else False)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Image not found")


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
    review_rows_logged = log_metadata_review(filename, allowed)
    record = get_record_by_filename(filename)
    return {"ok": True, "filename": filename, "updates": allowed, "metadata": record, "metadata_review_rows_logged": review_rows_logged}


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


@app.post("/api/export/yolo-mixed")
def run_mixed_yolo_export() -> dict[str, Any]:
    return run_script("mixed_yolo_export")


@app.post("/api/export/manifest")
def run_manifest_export() -> dict[str, Any]:
    return run_script("manifest")


@app.post("/api/report/dataset")
def run_dataset_report() -> dict[str, Any]:
    return run_script("dataset_report")
