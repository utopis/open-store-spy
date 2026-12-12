"""Homepage & offer page snapshotter, difflib diff generator, and changedetection.io adapter.

Inspired by dgtlmoon/changedetection.io (Apache-2.0).
"""

from __future__ import annotations

import difflib
import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from bs4 import BeautifulSoup


@dataclass
class PageSnapshotResult:
    page_type: str
    url: str
    scanned_at: datetime
    content_hash: str
    title: str
    hero_text: str
    promo_banner: str
    clean_text: str
    raw_html: str = ""
    headers: dict[str, str] | None = None


def extract_page_copy(html: str) -> tuple[str, str, str, str]:
    """Extract title, hero heading, announcement/promo banner, and clean normalized text."""
    soup = BeautifulSoup(html or "", "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    # Announcement / promo bar heuristics
    promo_banner = ""
    promo_selectors = [
        "[class*='announcement']",
        "[class*='promo']",
        "[class*='banner']",
        "[id*='announcement']",
    ]
    for selector in promo_selectors:
        el = soup.select_one(selector)
        if el:
            txt = " ".join(el.get_text(" ", strip=True).split())
            if 6 <= len(txt) <= 220:
                promo_banner = txt
                break

    # Hero headline heuristic
    hero_text = ""
    h1 = soup.find("h1")
    if h1:
        hero_text = " ".join(h1.get_text(" ", strip=True).split())[:240]
    elif soup.find("h2"):
        hero_text = " ".join(soup.find("h2").get_text(" ", strip=True).split())[:240]

    # Clean visible text for stable change detection
    for tag in soup(["script", "style", "noscript", "svg", "iframe"]):
        tag.decompose()

    lines: list[str] = []
    for raw_line in soup.get_text("\n").splitlines():
        cleaned = re.sub(r"\s+", " ", raw_line).strip()
        if len(cleaned) >= 3:
            lines.append(cleaned)

    # Deduplicate consecutive identical lines and cap size
    deduped: list[str] = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)
        if len(deduped) >= 80:
            break

    clean_text = "\n".join(deduped)
    return title, hero_text, promo_banner, clean_text


def compute_content_hash(clean_text: str) -> str:
    return hashlib.sha256(clean_text.encode("utf-8")).hexdigest()[:24]


def build_unified_diff(old_text: str, new_text: str, label: str = "homepage") -> str:
    """Return a clean unified diff string between consecutive page snapshots."""
    old_lines = (old_text or "").splitlines()
    new_lines = (new_text or "").splitlines()
    diff = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"{label} (previous)",
            tofile=f"{label} (current)",
            lineterm="",
            n=2,
        )
    )
    return "\n".join(diff[:160])


def build_side_by_side_diff(old_text: str, new_text: str) -> list[dict[str, str]]:
    """Build structured side-by-side diff rows for the UI diff viewer."""
    old_lines = (old_text or "").splitlines()
    new_lines = (new_text or "").splitlines()
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    rows: list[dict[str, str]] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for idx in range(i2 - i1):
                rows.append({"type": "equal", "left": old_lines[i1 + idx], "right": new_lines[j1 + idx]})
        elif tag == "replace":
            max_len = max(i2 - i1, j2 - j1)
            for idx in range(max_len):
                left = old_lines[i1 + idx] if i1 + idx < i2 else ""
                right = new_lines[j1 + idx] if j1 + idx < j2 else ""
                rows.append({"type": "changed", "left": left, "right": right})
        elif tag == "delete":
            for idx in range(i1, i2):
                rows.append({"type": "removed", "left": old_lines[idx], "right": ""})
        elif tag == "insert":
            for idx in range(j1, j2):
                rows.append({"type": "added", "left": "", "right": new_lines[idx]})

    return rows[:200]


async def snapshot_page(
    url: str,
    page_type: str = "homepage",
    proxy_url: str | None = None,
    timeout: float = 15.0,
) -> PageSnapshotResult:
    """Fetch a live webpage and produce a normalized snapshot."""
    kwargs: dict[str, Any] = {
        "headers": {
            "User-Agent": "Mozilla/5.0 (compatible; OpenTrendtrackBot/1.0)",
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
        },
        "timeout": timeout,
        "follow_redirects": True,
    }
    if proxy_url:
        kwargs["proxy"] = proxy_url

    async with httpx.AsyncClient(**kwargs) as client:
        resp = await client.get(url)
        html = resp.text
        headers = dict(resp.headers)

    title, hero_text, promo_banner, clean_text = extract_page_copy(html)
    return PageSnapshotResult(
        page_type=page_type,
        url=url,
        scanned_at=datetime.now(timezone.utc),
        content_hash=compute_content_hash(clean_text),
        title=title,
        hero_text=hero_text,
        promo_banner=promo_banner,
        clean_text=clean_text,
        raw_html=html,
        headers=headers,
    )


class ChangeDetectionClient:
    """Optional adapter for an external dgtlmoon/changedetection.io instance."""

    def __init__(self, base_url: str, api_key: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.api_key)

    async def register_watch(self, url: str, tag: str, webhook_url: str = "") -> str | None:
        """Register a URL watch in changedetection.io via POST /api/v1/watch."""
        if not self.enabled:
            return None
        payload: dict[str, Any] = {"url": url, "tag": tag}
        if webhook_url:
            payload["notification_urls"] = [f"json://{webhook_url}"]
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/v1/watch",
                    headers={"x-api-key": self.api_key},
                    json=payload,
                )
                if resp.status_code in (200, 201):
                    return str(resp.json().get("uuid") or "")
        except Exception:
            return None
        return None
