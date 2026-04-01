"""Fetch HTML, CSS, and asset URLs from a given URL."""

from __future__ import annotations

import requests
from bs4 import BeautifulSoup

from pageclone.output.schema import PageContent
from pageclone.utils.url_utils import normalize_url, resolve_url

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

TIMEOUT = 30


def fetch_page(url: str) -> PageContent:
    """Fetch a page and return its content with CSS and asset URLs."""
    url = normalize_url(url)

    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    html = response.text

    soup = BeautifulSoup(html, "lxml")
    css_sheets = _extract_css(soup, url)
    asset_urls = _extract_asset_urls(soup, url)

    return PageContent(
        html=html,
        css_sheets=css_sheets,
        asset_urls=asset_urls,
        base_url=url,
    )


def _extract_css(soup: BeautifulSoup, base_url: str) -> list[str]:
    """Extract all CSS: inline <style> blocks and external <link> stylesheets."""
    sheets: list[str] = []

    # Inline <style> blocks
    for style_tag in soup.find_all("style"):
        text = style_tag.get_text(strip=True)
        if text:
            sheets.append(text)

    # External <link rel="stylesheet">
    for link in soup.find_all("link", rel="stylesheet"):
        href = link.get("href")
        if not href:
            continue
        css_url = resolve_url(base_url, href)
        try:
            resp = requests.get(css_url, headers=DEFAULT_HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            sheets.append(resp.text)
        except requests.RequestException:
            continue

    return sheets


def _extract_asset_urls(soup: BeautifulSoup, base_url: str) -> list[str]:
    """Extract image and other asset URLs from the page."""
    urls: list[str] = []

    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src:
            urls.append(resolve_url(base_url, src))

    for source in soup.find_all("source"):
        srcset = source.get("srcset")
        if srcset:
            # Take the first URL from srcset
            first_src = srcset.split(",")[0].strip().split(" ")[0]
            if first_src:
                urls.append(resolve_url(base_url, first_src))

    for video in soup.find_all("video"):
        src = video.get("src")
        if src:
            urls.append(resolve_url(base_url, src))

    return urls
