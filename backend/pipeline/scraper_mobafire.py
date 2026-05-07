"""
Mobafire guide scraper — extracts prose strategy text from top-voted guides.

Uses Playwright for JS-rendered guide listings, then BeautifulSoup for body text.
Rate limit: 5 second delay between requests.

Raw text is returned for LLM extraction by extractor.py.
"""
from __future__ import annotations

import asyncio
import logging
import time

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_BASE_URL = "https://www.mobafire.com"
_REQUEST_DELAY = 5.0
_MAX_CHAPTERS = 6          # First N guide chapters only (avoids comment sections)
_MAX_CHARS = 3000          # Truncate before sending to LLM


def scrape_mobafire(champion_id: str) -> str:
    """
    Synchronous entry point — runs async scraper in a new event loop.
    Returns cleaned guide text, or "" on failure.
    """
    try:
        return asyncio.run(_scrape_async(champion_id))
    except Exception as exc:
        logger.warning("Mobafire scrape failed for %s: %s", champion_id, exc)
        return ""


async def _scrape_async(champion_id: str) -> str:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.error("Playwright not installed. Run: playwright install chromium")
        return ""

    champion_slug = champion_id.lower().replace(" ", "-").replace("'", "")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.set_extra_http_headers({
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            })

            # Find the top-voted guide listing page
            listing_url = f"{_BASE_URL}/league-of-legends/{champion_slug}-guide"
            await page.goto(listing_url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

            # Extract first guide link from the listing
            guide_url = await _find_top_guide_url(page)
            if not guide_url:
                logger.warning("Mobafire: no guide found for %s", champion_id)
                return ""

            # Load the guide page
            time.sleep(_REQUEST_DELAY)
            await page.goto(guide_url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

            # Extract guide body text
            html = await page.content()
            return _extract_guide_text(html)

        finally:
            await browser.close()


async def _find_top_guide_url(page) -> str | None:
    """Try multiple selectors to find the top guide link."""
    selectors = [
        "a.guide-preview__name",
        "a.guide-title",
        ".guide-listing a[href*='-guide-']",
        "h2.guide-preview a",
    ]
    for selector in selectors:
        try:
            el = await page.query_selector(selector)
            if el:
                href = await el.get_attribute("href")
                if href:
                    return href if href.startswith("http") else f"{_BASE_URL}{href}"
        except Exception:
            continue
    return None


def _extract_guide_text(html: str) -> str:
    """Parse guide body HTML and return cleaned plain text."""
    soup = BeautifulSoup(html, "lxml")

    # Remove nav, ads, comments, footer
    for tag in soup.select("nav, footer, .guide-comments, .ads, .sidebar, script, style"):
        tag.decompose()

    # Try known content selectors
    content_selectors = [
        ".guide-chapters",
        ".guide-chapter__content",
        ".guide-body",
        "#guide-chapters",
        ".chap-content",
    ]

    texts = []
    for selector in content_selectors:
        sections = soup.select(selector)
        if sections:
            for section in sections[:_MAX_CHAPTERS]:
                text = section.get_text(separator="\n", strip=True)
                if len(text) > 50:  # skip tiny fragments
                    texts.append(text)
            if texts:
                break

    # Fallback: main content area
    if not texts:
        main = soup.find("main") or soup.find("article")
        if main:
            texts = [main.get_text(separator="\n", strip=True)]

    combined = "\n\n".join(texts)
    return combined[:_MAX_CHARS]
