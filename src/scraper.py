"""
scraper.py — Web image scraper using Bing Images.

Downloads images for positive, negative, and hard-negative queries.
Tags each image with its category and source_type in metadata.

Key design decisions for reliability:
  - Uses Bing Images async endpoint (much less aggressive rate-limiting than DDG)
  - Exponential backoff on failures
  - Conservative inter-query delay (configurable)
  - Graceful degradation: logs failures and continues
"""

import json
import logging
import os
import random
import re
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests
import yaml
from bs4 import BeautifulSoup

from src.metadata import append_record, create_record

logger = logging.getLogger(__name__)

# Realistic browser headers to reduce 403s on direct image downloads
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_IMAGE_DOWNLOAD_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}


def slugify(text: str) -> str:
    """Convert a query string to a filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "_", text)
    return text[:80]


def load_queries(queries_path: str) -> dict[str, list[str]]:
    """Load search queries from YAML file."""
    with open(queries_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    queries = {}
    for category in ("positive", "negative", "hard_negative"):
        queries[category] = data.get(category, [])
        logger.info(f"  Loaded {len(queries[category])} {category} queries")

    return queries


def download_image(url: str, save_path: str, timeout: int = 30) -> bool:
    """Download a single image from URL. Returns True on success."""
    try:
        response = requests.get(
            url, timeout=timeout, stream=True, headers=_IMAGE_DOWNLOAD_HEADERS,
        )
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "image" not in content_type and not url.lower().endswith(
            (".jpg", ".jpeg", ".png", ".webp")
        ):
            logger.debug(f"  Skipping non-image content: {content_type}")
            return False

        with open(save_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # Verify file is not empty / too small
        if os.path.getsize(save_path) < 1024:
            os.remove(save_path)
            logger.debug(f"  Removed tiny file: {save_path}")
            return False

        return True

    except (requests.RequestException, OSError) as e:
        logger.debug(f"  Download failed for {url}: {e}")
        if os.path.exists(save_path):
            os.remove(save_path)
        return False


def _search_bing(
    query: str,
    max_results: int = 50,
    max_retries: int = 3,
    base_delay: float = 3.0,
) -> list[str]:
    """
    Search Bing Images and return a list of direct image URLs.

    Uses the Bing async image search endpoint and parses the HTML response
    to extract the original image URLs embedded in the page metadata.
    """
    all_urls: list[str] = []

    for attempt in range(max_retries):
        try:
            # Bing returns ~35 images per page via the async endpoint
            # We paginate if we need more
            offset = 0
            while len(all_urls) < max_results:
                search_url = (
                    f"https://www.bing.com/images/async"
                    f"?q={urllib.parse.quote(query)}"
                    f"&first={offset}"
                    f"&count={min(max_results - len(all_urls), 35)}"
                )

                response = requests.get(
                    search_url, headers=_HEADERS, timeout=15,
                )

                if response.status_code == 429:
                    raise Exception(f"429 Rate limited on Bing")

                response.raise_for_status()

                soup = BeautifulSoup(response.text, "html.parser")

                # Bing embeds image metadata in <a class="iusc"> tags
                # with a JSON blob in the "m" attribute containing "murl"
                page_urls = []
                for anchor in soup.find_all("a", class_="iusc"):
                    m_data = anchor.get("m", "")
                    if not m_data:
                        continue
                    try:
                        m_json = json.loads(m_data)
                        murl = m_json.get("murl", "")
                        if murl and murl not in all_urls:
                            page_urls.append(murl)
                    except (json.JSONDecodeError, TypeError):
                        continue

                if not page_urls:
                    # No more results on this page
                    break

                all_urls.extend(page_urls)
                offset += len(page_urls)

                # Small delay between pagination requests
                if len(all_urls) < max_results:
                    time.sleep(random.uniform(0.5, 1.5))

            return all_urls[:max_results]

        except Exception as e:
            err_str = str(e).lower()
            is_rate_limit = any(w in err_str for w in ("ratelimit", "429", "too many"))

            if is_rate_limit and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt) + random.uniform(1, 3)
                logger.warning(
                    f"  Rate-limited on attempt {attempt+1}/{max_retries}. "
                    f"Backing off {delay:.1f}s..."
                )
                time.sleep(delay)
                all_urls.clear()
            else:
                logger.error(f"  Search failed for \"{query}\": {e}")
                return []

    return []


def scrape_images(
    queries: dict[str, list[str]],
    output_dir: str,
    log_path: str = None,
    max_per_query: int = 50,
    rate_limit_delay: float = 3.0,
    download_timeout: int = 30,
    backend: str = "bing",
    progress_callback=None,
) -> dict[str, int]:
    """
    Scrape images for all query categories.
    
    Returns a dict of {category: num_downloaded}.
    """
    os.makedirs(output_dir, exist_ok=True)
    url_mapping = {}

    stats: dict[str, int] = {"positive": 0, "negative": 0, "hard_negative": 0}
    total_queries = sum(len(v) for v in queries.values())
    query_num = 0

    if progress_callback:
        progress_callback({"type": "run_started", "total_queries": total_queries})

    for category, query_list in queries.items():
        if category not in stats:
            stats[category] = 0

        logger.info(f"\n{'='*60}")
        logger.info(f"Category: {category} ({len(query_list)} queries)")
        logger.info(f"{'='*60}")

        for query in query_list:
            query_num += 1
            slug = slugify(query)
            logger.info(
                f"\n  [{query_num}/{total_queries}] "
                f"Query: \"{query}\" (slug: {slug})"
            )
            
            if progress_callback:
                progress_callback({
                    "type": "query_started", 
                    "query": query, 
                    "category": category, 
                    "query_num": query_num, 
                    "total_queries": total_queries
                })

            if backend == "bing":
                image_urls = _search_bing(query, max_per_query)
            else:
                logger.error(f"Backend {backend} not supported.")
                image_urls = []

            if progress_callback:
                progress_callback({"type": "urls_found", "count": len(image_urls)})

            if not image_urls:
                logger.warning(f"  No results for \"{query}\"")
                time.sleep(rate_limit_delay)
                continue

            logger.info(f"  Found {len(image_urls)} results")
            downloaded = 0

            for idx, image_url in enumerate(image_urls):
                ext = "jpg"
                for candidate_ext in (".png", ".webp", ".jpeg", ".jpg"):
                    if candidate_ext in image_url.lower():
                        ext = candidate_ext.lstrip(".")
                        break

                filename = f"{slug}_{idx:04d}.{ext}"
                cat_dir = os.path.join(output_dir, category)
                os.makedirs(cat_dir, exist_ok=True)
                save_path = os.path.join(cat_dir, filename)

                if os.path.exists(save_path):
                    logger.debug(f"  Already exists: {filename}")
                    if progress_callback:
                        progress_callback({"type": "duplicate_skipped", "filename": filename})
                    continue

                success = download_image(image_url, save_path, timeout=download_timeout)
                if success:
                    downloaded += 1
                    url_mapping[filename] = {
                        "source_url": image_url,
                        "query": query
                    }
                    # Incrementally save mapping in case of interrupt
                    try:
                        with open(os.path.join(output_dir, "url_mapping.json"), "w", encoding="utf-8") as f:
                            json.dump(url_mapping, f, indent=2, ensure_ascii=False)
                    except Exception:
                        pass

                    if log_path:
                        record = create_record(
                            filename=filename,
                            query=query,
                            source_url=image_url,
                            local_path=os.path.relpath(save_path),
                            category=category,
                            source_type="web",
                            curation_stage="raw",
                        )
                        append_record(log_path, record)
                    logger.debug(f"  ✓ {filename}")
                    if progress_callback:
                        progress_callback({"type": "image_downloaded", "filename": filename})
                else:
                    if progress_callback:
                        progress_callback({"type": "image_failed", "url": image_url})

                time.sleep(random.uniform(0.3, 0.8))

            logger.info(f"  Downloaded {downloaded}/{len(image_urls)} images for \"{query}\"")
            stats[category] += downloaded

            if progress_callback:
                progress_callback({"type": "query_finished", "query": query, "downloaded": downloaded})

            delay = rate_limit_delay + random.uniform(0, 2)
            logger.debug(f"  Waiting {delay:.1f}s before next query...")
            if progress_callback:
                progress_callback({"type": "waiting", "delay": delay})
            time.sleep(delay)

    # Save url mapping JSON
    if url_mapping:
        try:
            mapping_path = os.path.join(output_dir, "url_mapping.json")
            with open(mapping_path, "w", encoding="utf-8") as f:
                json.dump(url_mapping, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved staging URL mapping to {mapping_path}")
        except Exception as e:
            logger.warning(f"Failed to save staging URL mapping: {e}")

    logger.info(f"\n{'='*60}")
    logger.info(f"Scraping complete: {stats}")
    logger.info(f"{'='*60}")

    if progress_callback:
        progress_callback({"type": "run_finished", "stats": stats})

    return stats
