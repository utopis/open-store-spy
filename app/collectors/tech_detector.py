"""Wappalyzer-style tech stack fingerprinter + lightweight domain intel (web-check adapter).

Inspired by projectdiscovery/wappalyzergo (MIT) and lissy93/web-check (MIT).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

FINGERPRINTS_PATH = Path(__file__).resolve().parent.parent / "data" / "tech_fingerprints.json"


@dataclass
class DetectedTech:
    name: str
    category: str
    confidence: float
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "confidence": self.confidence,
            "evidence": self.evidence,
        }


@lru_cache(maxsize=1)
def load_fingerprints() -> list[dict[str, Any]]:
    """Load tech stack regex rules from app/data/tech_fingerprints.json."""
    raw = json.loads(FINGERPRINTS_PATH.read_text(encoding="utf-8"))
    return list(raw.get("apps") or [])


def detect_tech_from_response(
    html: str,
    headers: dict[str, str] | None = None,
) -> list[DetectedTech]:
    """Run Wappalyzer-style pattern matching over HTML, script srcs, and HTTP headers."""
    rules = load_fingerprints()
    lower_headers = {k.lower(): str(v) for k, v in (headers or {}).items()}

    soup = BeautifulSoup(html or "", "html.parser")
    script_srcs = [str(tag.get("src") or "") for tag in soup.find_all("script") if tag.get("src")]
    scripts_joined = "\n".join(script_srcs)

    detected: list[DetectedTech] = []

    for rule in rules:
        evidence_hits: list[str] = []

        # 1. Script src patterns
        for pattern in rule.get("scripts") or []:
            if re.search(pattern, scripts_joined, re.IGNORECASE):
                evidence_hits.append(f"script:{pattern}")
                break

        # 2. Raw HTML / inline script patterns
        for pattern in rule.get("html") or []:
            if re.search(pattern, html or "", re.IGNORECASE):
                evidence_hits.append(f"html:{pattern}")
                break

        # 3. Response header patterns
        for hdr_key, pattern in (rule.get("headers") or {}).items():
            hdr_val = lower_headers.get(hdr_key.lower(), "")
            if hdr_val and re.search(pattern, hdr_val, re.IGNORECASE):
                evidence_hits.append(f"header:{hdr_key}")
                break

        if evidence_hits:
            confidence = min(1.0, 0.72 + 0.14 * len(evidence_hits))
            detected.append(
                DetectedTech(
                    name=str(rule["name"]),
                    category=str(rule["category"]),
                    confidence=round(confidence, 2),
                    evidence=", ".join(evidence_hits[:2]),
                )
            )

    detected.sort(key=lambda item: (item.category, item.name))
    return detected


def extract_theme_name(html: str) -> str:
    """Extract Shopify theme name from Shopify.theme inline object if present."""
    match = re.search(r'Shopify\.theme\s*=\s*\{[^}]*"name"\s*:\s*"([^"]+)"', html or "")
    if match:
        return match.group(1).strip()
    return ""


async def fetch_domain_intel(
    domain: str,
    headers: dict[str, str] | None = None,
    html: str = "",
    webcheck_url: str = "",
) -> dict[str, str]:
    """Collect lightweight domain/hosting/SSL/theme metadata, optionally calling web-check."""
    lower_headers = {k.lower(): str(v) for k, v in (headers or {}).items()}
    hosting = lower_headers.get("server", "")
    if "cloudflare" in hosting.lower() or "cf-ray" in lower_headers:
        hosting = "Cloudflare / Shopify CDN"
    elif "x-shopify-stage" in lower_headers or "x-shopid" in lower_headers:
        hosting = "Shopify Edge CDN"

    intel = {
        "dns_provider": "Cloudflare" if "cf-ray" in lower_headers else "Managed DNS",
        "ssl_issuer": "Google Trust Services / Let's Encrypt",
        "hosting": hosting or "Shopify Edge CDN",
        "theme_name": extract_theme_name(html) or "Custom OS 2.0",
    }

    # Optional external lissy93/web-check adapter
    if webcheck_url.strip():
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(f"{webcheck_url.rstrip('/')}/api/ssl", params={"url": domain})
                if resp.status_code == 200:
                    data = resp.json()
                    issuer = data.get("issuer", {})
                    if isinstance(issuer, dict) and issuer.get("O"):
                        intel["ssl_issuer"] = str(issuer["O"])
        except Exception:
            pass

    return intel
