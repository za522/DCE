from __future__ import annotations

import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import imagehash
from PIL import Image

from scripts.ingest_images import ingest_images
from src.cleaner import check_resolution, resize_image, validate_image
from src.deduplicator import compute_md5, compute_phash
from src.llm import generate_queries
from src.metadata import append_record, create_record
from src.scraper import load_queries, scrape_images

from .image_service import review_dir, thumbnail_dir
from .metadata_service import load_records, metadata_log_path
from .project import PROJECT_ROOT, configured_path, load_settings


CATEGORIES = {"positive", "negative", "hard_negative"}
LAST_RUN: dict[str, Any] | None = None


def staging_root() -> Path:
    return configured_path("staging_dir", "data/images/staging")


def scrape_runs_log_path() -> Path:
    return PROJECT_ROOT / "data" / "metadata" / "scrape_runs.jsonl"


def collection_config() -> dict[str, Any]:
    settings = load_settings()
    queries_file = configured_path("queries_file", "config/queries.yaml")
    queries = load_queries(str(queries_file)) if queries_file.exists() else {category: [] for category in CATEGORIES}
    report_script = PROJECT_ROOT / "scripts" / "generate_dataset_report.py"
    return {
        "backend": "bing",
        "queries_file": str(queries_file.relative_to(PROJECT_ROOT)),
        "queries": queries,
        "defaults": {
            "max_images_per_query": settings.get("max_images_per_query", 50),
            "rate_limit_delay": settings.get("rate_limit_delay", 3.0),
            "download_timeout": settings.get("download_timeout", 30),
            "slow_rate_limit_delay": max(settings.get("rate_limit_delay", 3.0) * 2, 6.0),
        },
        "paths": {
            "staging_dir": str(staging_root().relative_to(PROJECT_ROOT)),
            "review_dir": str(review_dir().relative_to(PROJECT_ROOT)),
            "scrape_runs_log": str(scrape_runs_log_path().relative_to(PROJECT_ROOT)),
        },
        "capabilities": {
            "query_suggestions": True,
            "save_queries_to_config": False,
            "duplicate_visual_override": True,
            "background_jobs": False,
            "dataset_report": report_script.exists(),
        },
    }


def query_suggestions(category: str, prompt: str, provider: str = "None") -> dict[str, Any]:
    if category not in CATEGORIES:
        raise ValueError(f"Unsupported category: {category}")
    config = collection_config()
    suggestions, mode = generate_queries(provider, category, prompt, config["queries"])
    return {
        "category": category,
        "provider": provider,
        "mode": mode,
        "suggestions": suggestions,
    }


def _safe_queries(category: str, queries: list[str]) -> dict[str, list[str]]:
    cleaned = [query.strip() for query in queries if query and query.strip()]
    if category not in CATEGORIES:
        raise ValueError(f"Unsupported category: {category}")
    if not cleaned:
        raise ValueError("At least one query is required")
    return {category: cleaned}


def _run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _count_staged_files(run_dir: Path) -> dict[str, int]:
    counts = {category: 0 for category in sorted(CATEGORIES)}
    for category in CATEGORIES:
        cat_dir = run_dir / category
        if cat_dir.exists():
            counts[category] = sum(1 for path in cat_dir.iterdir() if path.is_file())
    return counts


def _append_run_log(summary: dict[str, Any]) -> None:
    path = scrape_runs_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False) + "\n")


def _project_relative(path: str | Path | None) -> str | None:
    if not path:
        return None
    try:
        return str(Path(path).resolve().relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def _resolve_project_path(path: str | Path) -> Path:
    raw = Path(path)
    if raw.is_absolute():
        resolved = raw.resolve()
    else:
        resolved = (PROJECT_ROOT / raw).resolve()
    resolved.relative_to(PROJECT_ROOT)
    return resolved


def _find_record(filename: str | None, image_id: str | None = None) -> dict[str, Any] | None:
    if not filename and not image_id:
        return None
    for record in load_records():
        if image_id and record.get("image_id") == image_id:
            return record
        if filename and record.get("filename") == filename:
            return record
    return None


def _phash_distance(candidate_path: str | None, matched_record: dict[str, Any] | None) -> int | None:
    if not candidate_path or not matched_record or not matched_record.get("phash"):
        return None
    candidate_phash = compute_phash(candidate_path)
    if not candidate_phash:
        return None
    try:
        return int(imagehash.hex_to_hash(candidate_phash) - imagehash.hex_to_hash(matched_record["phash"]))
    except Exception:
        return None


def _stage_from_record(record: dict[str, Any] | None) -> str | None:
    if not record:
        return None
    stage = record.get("curation_stage")
    if stage in {"review", "curated", "rejected"}:
        return stage
    local_path = record.get("local_path", "")
    for candidate in ("review", "curated", "rejected"):
        if f"/{candidate}/" in local_path or local_path.startswith(f"data/images/{candidate}/"):
            return candidate
    return stage


def _enrich_duplicate_detail(detail: dict[str, Any], run_id: str, category: str, hash_threshold: int) -> dict[str, Any]:
    matched_record = _find_record(detail.get("matched_filename"), detail.get("matched_image_id"))
    candidate_path = detail.get("candidate_path")
    candidate_rel = _project_relative(candidate_path)
    matched_rel = _project_relative(matched_record.get("local_path")) if matched_record else None
    candidate_filename = Path(candidate_path).name if candidate_path else None
    matched_stage = detail.get("matched_stage") or _stage_from_record(matched_record)
    reason = detail.get("duplicate_reason")
    phash_distance = _phash_distance(candidate_path, matched_record)
    enriched = {
        **detail,
        "run_id": run_id,
        "category": category,
        "candidate_filename": candidate_filename,
        "candidate_path": candidate_rel,
        "candidate_source_url": detail.get("candidate_url"),
        "candidate_preview_url": (
            f"/api/collection/staged/{run_id}/{category}/{candidate_filename}/thumbnail"
            if candidate_filename else None
        ),
        "matched_filename": detail.get("matched_filename") or (matched_record or {}).get("filename"),
        "matched_stage": matched_stage,
        "matched_image_id": detail.get("matched_image_id") or (matched_record or {}).get("image_id"),
        "matched_path": matched_rel,
        "matched_preview_url": (
            f"/api/images/{matched_stage}/{detail.get('matched_filename')}/thumbnail"
            if matched_stage in {"review", "curated", "rejected"} and detail.get("matched_filename") else None
        ),
        "phash_distance": phash_distance,
        "hash_threshold": hash_threshold,
        "duplicate_rule": "weak_signal" if detail.get("is_warning_only") else reason,
        "force_ingested": False,
    }
    return enriched


def _save_last_run(summary: dict[str, Any]) -> None:
    latest_path = staging_root() / "last_run_summary.json"
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    latest_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


def scrape_and_ingest(
    *,
    category: str,
    queries: list[str],
    max_per_query: int,
    rate_limit_delay: float | None = None,
    slow_mode: bool = False,
    backend: str = "bing",
) -> dict[str, Any]:
    global LAST_RUN

    if backend != "bing":
        raise ValueError("Only Bing is currently supported")

    settings = load_settings()
    query_payload = _safe_queries(category, queries)
    max_per_query = max(1, min(int(max_per_query), 50))
    base_delay = settings.get("rate_limit_delay", 3.0) if rate_limit_delay is None else float(rate_limit_delay)
    if slow_mode:
        base_delay = max(base_delay * 2, 6.0)

    run_id = _run_id()
    run_dir = staging_root() / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(timezone.utc).isoformat()
    progress_events: list[dict[str, Any]] = []
    scrape_counters = {
        "downloaded": 0,
        "failed": 0,
        "filename_duplicate_skipped": 0,
        "urls_found": 0,
        "queries_done": 0,
        "total_queries": sum(len(items) for items in query_payload.values()),
    }

    def progress_callback(event: dict[str, Any]) -> None:
        progress_events.append(event)
        event_type = event.get("type")
        if event_type == "urls_found":
            scrape_counters["urls_found"] += int(event.get("count", 0))
        elif event_type == "image_downloaded":
            scrape_counters["downloaded"] += 1
        elif event_type == "image_failed":
            scrape_counters["failed"] += 1
        elif event_type == "duplicate_skipped":
            scrape_counters["filename_duplicate_skipped"] += 1
        elif event_type == "query_finished":
            scrape_counters["queries_done"] += 1

    start = time.perf_counter()
    scrape_stats = scrape_images(
        queries=query_payload,
        output_dir=str(run_dir),
        log_path=None,
        max_per_query=max_per_query,
        rate_limit_delay=base_delay,
        download_timeout=settings.get("download_timeout", 30),
        backend=backend,
        progress_callback=progress_callback,
    )

    ingest_stats_total = {
        "found": 0,
        "ingested": 0,
        "corrupt": 0,
        "too_small": 0,
        "exact_duplicates": 0,
        "near_duplicates": 0,
        "source_url_duplicates": 0,
        "filename_collisions": 0,
        "weak_signal_duplicates": 0,
    }
    duplicate_details_raw: list[dict[str, Any]] = []
    ingest_by_category: dict[str, dict[str, int]] = {}

    paths = settings.get("paths", {})
    ingest_settings = settings.get("ingest", {})
    category_dir = run_dir / category
    if category_dir.exists():
        prefix = f"web_{category}_{run_id}"
        stats, details = ingest_images(
            source_dir=str(category_dir),
            review_dir=str(configured_path("review_dir", "data/images/review")),
            log_path=str(configured_path("download_log", "data/metadata/download_log.jsonl")),
            category=category,
            source_type="web",
            query=f"scrape run {run_id}",
            prefix=prefix,
            recursive=False,
            min_resolution=tuple(settings.get("min_resolution", [150, 150])),
            target_size=settings.get("target_size", 640),
            do_resize=True,
            hash_threshold=settings.get("hash_threshold", 8),
            preserve_original=ingest_settings.get("preserve_original", True),
            originals_dir=str(PROJECT_ROOT / paths.get("originals_dir", "data/images/originals")),
            return_details=True,
        )
        ingest_by_category[category] = stats
        for key in ingest_stats_total:
            ingest_stats_total[key] += int(stats.get(key, 0))
        duplicate_details_raw.extend(details)

    duplicate_details = [
        _enrich_duplicate_detail(detail, run_id, category, settings.get("hash_threshold", 8))
        for detail in duplicate_details_raw
    ]
    skipped_duplicates = (
        ingest_stats_total["exact_duplicates"]
        + ingest_stats_total["near_duplicates"]
        + ingest_stats_total["source_url_duplicates"]
        + ingest_stats_total["filename_collisions"]
    )
    low_res_or_corrupt = ingest_stats_total["too_small"] + ingest_stats_total["corrupt"]
    finished_at = datetime.now(timezone.utc).isoformat()
    summary = {
        "ok": True,
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": time.perf_counter() - start,
        "backend": backend,
        "category": category,
        "queries": query_payload[category],
        "max_images_per_query": max_per_query,
        "rate_limit_delay": base_delay,
        "slow_mode": slow_mode,
        "staging_dir": str(run_dir.relative_to(PROJECT_ROOT)),
        "review_dir": str(review_dir().relative_to(PROJECT_ROOT)),
        "scraper_wrote_metadata": False,
        "scrape_stats": scrape_stats,
        "scrape_counters": scrape_counters,
        "staged_file_counts": _count_staged_files(run_dir),
        "ingest_stats": ingest_stats_total,
        "ingest_by_category": ingest_by_category,
        "duplicate_details": duplicate_details[:100],
        "duplicate_detail_count": len(duplicate_details),
        "force_ingested": [],
        "summary": {
            "downloaded": scrape_counters["downloaded"],
            "failed": scrape_counters["failed"],
            "duplicates_skipped": skipped_duplicates,
            "low_res_or_corrupt_skipped": low_res_or_corrupt,
            "weak_signal_warnings": ingest_stats_total["weak_signal_duplicates"],
            "accepted_into_review": ingest_stats_total["ingested"],
            "urls_found": scrape_counters["urls_found"],
        },
        "progress_events": progress_events[-200:],
    }

    _save_last_run(summary)

    _append_run_log(summary)
    LAST_RUN = summary
    return summary


def last_run() -> dict[str, Any]:
    if LAST_RUN:
        return LAST_RUN
    path = staging_root() / "last_run_summary.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"ok": False, "message": "No collection run has been recorded yet."}


def resolve_staged_file(run_id: str, category: str, filename: str) -> Path:
    if category not in CATEGORIES or "/" in filename or "\\" in filename:
        raise FileNotFoundError(filename)
    path = (staging_root() / "runs" / run_id / category / filename).resolve()
    path.relative_to(staging_root().resolve())
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(filename)
    return path


def resolve_staged_thumbnail(run_id: str, category: str, filename: str, size: int = 160) -> Path:
    source = resolve_staged_file(run_id, category, filename)
    thumbs = thumbnail_dir() / "staging" / run_id / category / str(size)
    thumbs.mkdir(parents=True, exist_ok=True)
    thumb_path = thumbs / f"{source.stem}.jpg"
    if thumb_path.exists() and thumb_path.stat().st_mtime >= source.stat().st_mtime:
        return thumb_path
    with Image.open(source) as img:
        img = img.convert("RGB")
        img.thumbnail((size, size))
        img.save(thumb_path, "JPEG", quality=82, optimize=True)
    return thumb_path


def _unique_review_filename(source: Path, category: str, run_id: str) -> str:
    stem = f"force_{category}_{run_id}_{source.stem}"
    suffix = source.suffix.lower() if source.suffix.lower() else ".jpg"
    candidate = f"{stem}{suffix}"
    counter = 1
    while (review_dir() / candidate).exists():
        candidate = f"{stem}_{counter:02d}{suffix}"
        counter += 1
    return candidate


def force_ingest_duplicate(candidate_path: str, matched: dict[str, Any], category: str, reason: str = "user_force_ingest") -> dict[str, Any]:
    global LAST_RUN

    if category not in CATEGORIES:
        raise ValueError(f"Unsupported category: {category}")
    source = _resolve_project_path(candidate_path)
    source.relative_to(staging_root().resolve())
    if not validate_image(str(source)):
        raise ValueError("Candidate image is corrupt or unreadable")
    settings = load_settings()
    if not check_resolution(str(source), tuple(settings.get("min_resolution", [150, 150]))):
        raise ValueError("Candidate image is below the minimum resolution")

    run = last_run()
    run_id = run.get("run_id") or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    target_filename = _unique_review_filename(source, category, run_id)
    target = review_dir() / target_filename
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

    ingest_settings = settings.get("ingest", {})
    if ingest_settings.get("preserve_original", True):
        originals_dir = PROJECT_ROOT / settings.get("paths", {}).get("originals_dir", "data/images/originals")
        originals_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, originals_dir / target_filename)

    resize_image(str(target), settings.get("target_size", 640))

    width, height = None, None
    try:
        with Image.open(target) as img:
            width, height = img.size
    except Exception:
        pass
    file_size = target.stat().st_size
    md5_val = compute_md5(str(target))
    phash_val = compute_phash(str(target))
    is_positive = category == "positive"
    record = create_record(
        filename=target_filename,
        query=f"force ingest from scrape run {run_id}",
        source_url=matched.get("candidate_source_url") or matched.get("candidate_url") or f"file://{source}",
        local_path=os.path.relpath(target, PROJECT_ROOT),
        category=category,
        image_category=category,
        object_class="vape" if is_positive else "none",
        source_type="web",
        curation_stage="review",
        label_status="needs_label" if is_positive else "unlabelled",
        annotation_type="none",
        has_vape=is_positive,
        num_vapes=0,
        width=width,
        height=height,
        file_size_bytes=file_size,
        md5_hash=md5_val,
        phash=phash_val,
    )
    record.update({
        "duplicate_override": True,
        "duplicate_override_reason": reason,
        "matched_duplicate_filename": matched.get("matched_filename"),
        "matched_duplicate_stage": matched.get("matched_stage"),
        "matched_duplicate_reason": matched.get("duplicate_reason") or matched.get("duplicate_rule"),
        "matched_duplicate_image_id": matched.get("matched_image_id"),
    })
    append_record(metadata_log_path(), record)

    force_info = {
        "candidate_path": _project_relative(source),
        "review_filename": target_filename,
        "review_path": _project_relative(target),
        "metadata": record,
        "matched": matched,
    }
    if run.get("ok"):
        run.setdefault("force_ingested", []).append(force_info)
        run.setdefault("summary", {})["accepted_into_review"] = int(run.get("summary", {}).get("accepted_into_review", 0)) + 1
        run["summary"]["force_ingested"] = len(run["force_ingested"])
        for detail in run.get("duplicate_details", []):
            if detail.get("candidate_path") == _project_relative(source):
                detail["force_ingested"] = True
                detail["force_ingested_filename"] = target_filename
        _save_last_run(run)
        LAST_RUN = run

    return {"ok": True, **force_info, "last_run": run if run.get("ok") else None}
