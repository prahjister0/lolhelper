"""
Reddit r/summonerschool scraper — pulls top community tips via the JSON API.

No Playwright needed — Reddit's JSON API works with a plain httpx GET.
Rate limit: 60 req/min (2 requests per champion at most).
"""
from __future__ import annotations

import logging
import time

import httpx

logger = logging.getLogger(__name__)

_HEADERS = {"User-Agent": "lolhelper/1.0 (educational LoL companion tool)"}
_SUBREDDIT = "summonerschool"
_REQUEST_DELAY = 2.0
_MAX_THREADS = 3
_MAX_COMMENT_DEPTH = 3    # top-level comments only
_MAX_CHARS = 2500


def scrape_reddit_tips(champion_id: str) -> str:
    """
    Search r/summonerschool for champion guides and return combined text.
    Returns "" on failure.
    """
    threads = _search_threads(champion_id)
    if not threads:
        return ""

    texts = []
    for thread in threads[:_MAX_THREADS]:
        text = _fetch_thread_text(thread)
        if text:
            texts.append(text)
        time.sleep(_REQUEST_DELAY)

    combined = "\n\n---\n\n".join(texts)
    return combined[:_MAX_CHARS]


def _search_threads(champion_id: str) -> list[dict]:
    """Search Reddit JSON API for summonerschool threads about the champion."""
    url = "https://www.reddit.com/r/summonerschool/search.json"
    params = {
        "q": f"{champion_id} guide tips",
        "sort": "top",
        "t": "year",
        "limit": 5,
        "restrict_sr": "1",
    }
    try:
        time.sleep(_REQUEST_DELAY)
        r = httpx.get(url, params=params, headers=_HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        posts = data.get("data", {}).get("children", [])
        return [p["data"] for p in posts if p.get("data")]
    except Exception as exc:
        logger.warning("Reddit search failed for %s: %s", champion_id, exc)
        return []


def _fetch_thread_text(thread: dict) -> str:
    """Fetch a thread and extract self-text + top comments."""
    permalink = thread.get("permalink", "")
    if not permalink:
        return ""

    url = f"https://www.reddit.com{permalink}.json"
    try:
        r = httpx.get(url, headers=_HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as exc:
        logger.warning("Reddit thread fetch failed: %s", exc)
        return ""

    texts = []

    # Self-text from the post
    try:
        post_data = data[0]["data"]["children"][0]["data"]
        selftext = post_data.get("selftext", "").strip()
        if selftext and selftext != "[removed]":
            texts.append(f"[Post] {post_data.get('title', '')}\n{selftext}")
    except (IndexError, KeyError):
        pass

    # Top-level comments
    try:
        comments = data[1]["data"]["children"]
        for comment in comments[:_MAX_COMMENT_DEPTH]:
            body = comment.get("data", {}).get("body", "").strip()
            if body and body != "[removed]" and len(body) > 30:
                texts.append(f"[Comment] {body}")
    except (IndexError, KeyError):
        pass

    return "\n\n".join(texts)
