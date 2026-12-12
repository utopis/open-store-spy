"""Meta Ad Library collector, normalizer, and velocity tracker.

Adapted from `utopis/open-ad-spy` (MIT) to run natively inside Open Store Spy.
Supports:
  1. Self-hosted `meta-ads-collector` (`AsyncMetaAdsCollector`) when installed (`uv pip install -e ".[meta]"`).
  2. Optional Apify Meta Ad Library Actor fallback when `APIFY_API_TOKEN` is configured.
  3. Silent-block guard: if a live fetch returns 0 ads for a brand that already has active ads,
     existing active ads are preserved rather than falsely marked stopped.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.db import Database
from app.sql_runner import run_sql_models


@dataclass
class NormalizedMetaAd:
    ad_archive_id: str
    page_id: str = ""
    page_name: str = ""
    is_active: bool = True
    display_format: str = "IMAGE"
    body: str = ""
    headline: str = ""
    cta_text: str = ""
    landing_url: str = ""
    media_type: str = "image"
    media_url: str = ""
    thumb_url: str = ""
    publisher_platforms: list[str] = field(default_factory=lambda: ["facebook", "instagram"])
    start_date: datetime | None = None
    end_date: datetime | None = None


def classify_winner_tier(days_running: int) -> str:
    """Classify an ad by days running (mirrors open-ad-spy thresholds)."""
    if days_running >= 90:
        return "evergreen"
    if days_running >= 60:
        return "gold"
    if days_running >= 30:
        return "winner"
    if days_running >= 8:
        return "testing"
    return "new"


def compute_days_running(
    start_date: datetime | None,
    end_date: datetime | None,
    is_active: bool,
    now: datetime | None = None,
) -> int:
    """Compute inclusive days running for an ad."""
    if not start_date:
        return 0
    ref = now or datetime.now(timezone.utc)
    if start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=timezone.utc)
    end_ref = ref if is_active or end_date is None else end_date
    if end_ref.tzinfo is None:
        end_ref = end_ref.replace(tzinfo=timezone.utc)
    delta = (end_ref - start_date).days
    return max(1, delta)


def _extract_text(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("text")
    return str(value).strip() if isinstance(value, str) else ""


def _parse_epoch(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=timezone.utc)
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError, OverflowError):
        return None


def normalize_meta_record(rec: dict[str, Any]) -> NormalizedMetaAd | None:
    """Parse one Meta Ad Library record (self-hosted raw_data or Apify item)."""
    ad_id = str(rec.get("ad_archive_id") or rec.get("id") or "").strip()
    if not ad_id:
        return None

    snap = rec.get("snapshot") if isinstance(rec.get("snapshot"), dict) else rec
    cards = snap.get("cards") or []
    first_card = cards[0] if cards and isinstance(cards[0], dict) else {}

    videos = snap.get("videos") or []
    images = snap.get("images") or []
    first_video = videos[0] if videos and isinstance(videos[0], dict) else {}
    first_image = images[0] if images and isinstance(images[0], dict) else {}

    video_url = (
        first_card.get("video_hd_url")
        or first_card.get("video_sd_url")
        or first_video.get("video_hd_url")
        or first_video.get("video_sd_url")
        or ""
    )
    image_url = (
        first_card.get("original_image_url")
        or first_card.get("resized_image_url")
        or first_image.get("original_image_url")
        or first_image.get("resized_image_url")
        or ""
    )
    thumb_url = (
        first_card.get("video_preview_image_url")
        or first_video.get("video_preview_image_url")
        or image_url
        or ""
    )

    display_format = str(snap.get("display_format") or "").upper().strip()
    if not display_format:
        if len(cards) > 1:
            display_format = "CAROUSEL"
        elif video_url:
            display_format = "VIDEO"
        else:
            display_format = "IMAGE"

    media_type = "video" if (video_url or display_format == "VIDEO") else "carousel" if display_format == "CAROUSEL" else "image"
    media_url = video_url or image_url

    platforms = rec.get("publisher_platform") or rec.get("publisher_platforms") or ["facebook", "instagram"]
    if isinstance(platforms, str):
        platforms = [platforms]
    platforms = [str(p).lower() for p in platforms if p]

    is_active = rec.get("is_active")
    if is_active is None:
        status = str(rec.get("ad_status") or "").upper()
        is_active = status != "INACTIVE"
    is_active = bool(is_active)

    body = _extract_text(first_card.get("body")) or _extract_text(snap.get("body"))
    headline = str(first_card.get("title") or snap.get("title") or "").strip()
    cta_text = str(first_card.get("cta_text") or snap.get("cta_text") or "Shop Now").strip()
    landing_url = str(first_card.get("link_url") or snap.get("link_url") or "").strip()

    return NormalizedMetaAd(
        ad_archive_id=ad_id,
        page_id=str(rec.get("page_id") or snap.get("page_id") or "").strip(),
        page_name=str(rec.get("page_name") or snap.get("page_name") or "").strip(),
        is_active=is_active,
        display_format=display_format,
        body=body,
        headline=headline,
        cta_text=cta_text,
        landing_url=landing_url,
        media_type=media_type,
        media_url=media_url,
        thumb_url=thumb_url,
        publisher_platforms=platforms or ["facebook", "instagram"],
        start_date=_parse_epoch(rec.get("start_date")),
        end_date=None if is_active else _parse_epoch(rec.get("end_date")),
    )


async def _collect_via_self_hosted(page_id: str, country: str, max_ads: int) -> list[NormalizedMetaAd]:
    """Use optional `meta-ads-collector` package if installed."""
    from meta_ads_collector import AsyncMetaAdsCollector  # type: ignore[import-not-found]

    ads: list[NormalizedMetaAd] = []
    async with AsyncMetaAdsCollector(rate_limit_delay=1.5, jitter=0.8) as collector:
        async for ad in collector.search(
            page_ids=[page_id],
            country=country,
            active_status="ACTIVE",
            max_results=max_ads,
        ):
            raw = getattr(ad, "raw_data", None)
            if isinstance(raw, dict) and (raw.get("ad_archive_id") or raw.get("id")):
                parsed = normalize_meta_record(raw)
                if parsed:
                    ads.append(parsed)
            else:
                ad_id = str(getattr(ad, "id", "") or "").strip()
                if not ad_id:
                    continue
                creatives = getattr(ad, "creatives", None) or []
                first = creatives[0] if creatives else None
                page = getattr(ad, "page", None)
                video_url = getattr(first, "video_url", "") or ""
                image_url = getattr(first, "image_url", "") or ""
                thumb_url = getattr(first, "thumbnail_url", "") or image_url
                ads.append(
                    NormalizedMetaAd(
                        ad_archive_id=ad_id,
                        page_id=str(getattr(page, "id", "") or page_id),
                        page_name=str(getattr(page, "name", "") or ""),
                        is_active=bool(getattr(ad, "is_active", True)),
                        display_format="VIDEO" if video_url else "IMAGE",
                        body=str(getattr(first, "body", "") or ""),
                        headline=str(getattr(first, "title", "") or ""),
                        cta_text=str(getattr(first, "cta_text", "") or "Shop Now"),
                        landing_url=str(getattr(first, "link_url", "") or ""),
                        media_type="video" if video_url else "image",
                        media_url=video_url or image_url,
                        thumb_url=thumb_url,
                        publisher_platforms=list(getattr(ad, "publisher_platforms", None) or ["facebook", "instagram"]),
                        start_date=getattr(ad, "delivery_start_time", None),
                        end_date=None if getattr(ad, "is_active", True) else getattr(ad, "delivery_stop_time", None),
                    )
                )
    return ads


async def _collect_via_apify(page_id: str, country: str, apify_token: str, max_ads: int) -> list[NormalizedMetaAd]:
    """Optional Apify Facebook Ads Scraper fallback."""
    ad_lib_url = (
        f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all"
        f"&country={country}&view_all_page_id={page_id}"
    )
    endpoint = (
        "https://api.apify.com/v2/acts/apify~facebook-ads-scraper/run-sync-get-dataset-items"
        f"?token={apify_token}"
    )
    payload = {"startUrls": [{"url": ad_lib_url}], "resultsLimit": max_ads}
    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(endpoint, json=payload)
        resp.raise_for_status()
        items = resp.json()
    if not isinstance(items, list):
        return []
    out: list[NormalizedMetaAd] = []
    for item in items:
        if isinstance(item, dict):
            parsed = normalize_meta_record(item)
            if parsed:
                out.append(parsed)
    return out


async def collect_meta_ads_for_page(
    page_id: str,
    country: str = "US",
    apify_token: str = "",
    max_ads: int = 100,
) -> dict[str, Any]:
    """Fetch live Meta Ad Library ads via self-hosted collector or Apify fallback."""
    clean_page_id = page_id.strip()
    if not clean_page_id:
        return {"source": "none", "ads": [], "warning": "No Meta Page ID configured for this competitor."}

    # 1. Try self-hosted meta-ads-collector first
    try:
        ads = await asyncio.wait_for(_collect_via_self_hosted(clean_page_id, country, max_ads), timeout=60.0)
        return {"source": "meta-ads-collector", "ads": ads, "warning": ""}
    except ImportError:
        pass
    except Exception as exc:
        if not apify_token.strip():
            return {
                "source": "meta-ads-collector",
                "ads": [],
                "warning": f"Meta Ad Library request did not return ads ({exc}). Try again or configure APIFY_API_TOKEN in Settings.",
            }

    # 2. Try Apify fallback if token is set
    if apify_token.strip():
        try:
            ads = await _collect_via_apify(clean_page_id, country, apify_token.strip(), max_ads)
            return {"source": "apify", "ads": ads, "warning": ""}
        except Exception as exc:
            return {"source": "apify", "ads": [], "warning": f"Apify Meta Ad Library pull failed: {exc}"}

    return {
        "source": "unconfigured",
        "ads": [],
        "warning": "Install optional self-hosted collector (`uv pip install -e '.[meta]'`) or set APIFY_API_TOKEN in Settings to pull live Meta ads.",
    }


async def sync_competitor_meta_ads(db: Database, competitor_id: str) -> dict[str, Any]:
    """Pull live Meta ads for a competitor, update velocity snapshot, and emit change events."""
    comp = db.fetch_one("SELECT * FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise ValueError(f"Competitor {competitor_id} not found")

    if str(comp["domain"]).endswith(".example"):
        return {
            "competitor_id": competitor_id,
            "status": "skipped_demo_domain",
            "message": "Demo .example brands use seeded 90-day Meta ads & velocity snapshots. Add a real store with a Meta Page ID to sync live ads.",
            "ads_synced": 0,
            "new_ads": 0,
            "stopped_ads": 0,
        }

    page_id = str(comp.get("meta_page_id") or "").strip()
    if not page_id:
        return {
            "competitor_id": competitor_id,
            "status": "missing_page_id",
            "message": "Add a Meta Page ID to this store first to sync live Meta Ad Library creatives.",
            "ads_synced": 0,
            "new_ads": 0,
            "stopped_ads": 0,
        }

    settings = get_settings()
    country = str(comp.get("meta_country") or settings.meta_ad_country or "US").upper()
    result = await collect_meta_ads_for_page(
        page_id=page_id,
        country=country,
        apify_token=settings.apify_api_token,
    )
    fetched: list[NormalizedMetaAd] = result["ads"]
    warning: str = result.get("warning") or ""

    existing_rows = db.fetch_all("SELECT * FROM meta_ads WHERE competitor_id = ?", [competitor_id])
    existing_by_archive = {str(r["ad_archive_id"]): r for r in existing_rows}
    prev_active_ids = {str(r["ad_archive_id"]) for r in existing_rows if r.get("is_active")}

    # Silent-block guard (same pattern as open-ad-spy): never wipe active ads on an empty blocked read
    if not fetched and prev_active_ids:
        return {
            "competitor_id": competitor_id,
            "status": "warning",
            "source": result["source"],
            "message": warning or "Meta Ad Library returned 0 ads; existing active ads were preserved.",
            "ads_synced": 0,
            "new_ads": 0,
            "stopped_ads": 0,
        }

    if not fetched and warning:
        return {
            "competitor_id": competitor_id,
            "status": "warning",
            "source": result["source"],
            "message": warning,
            "ads_synced": 0,
            "new_ads": 0,
            "stopped_ads": 0,
        }

    now = datetime.now(timezone.utc)
    seen_archive_ids: set[str] = set()
    new_ads_count = 0

    for ad in fetched:
        seen_archive_ids.add(ad.ad_archive_id)
        existing = existing_by_archive.get(ad.ad_archive_id)
        start_dt = ad.start_date or (existing["start_date"] if existing and existing.get("start_date") else now)
        days_running = compute_days_running(start_dt, ad.end_date, ad.is_active, now=now)
        tier = classify_winner_tier(days_running)
        platforms_json = json.dumps(ad.publisher_platforms)

        if existing:
            db.execute(
                """
                UPDATE meta_ads
                SET page_id = ?, page_name = ?, is_active = ?, display_format = ?,
                    body = ?, headline = ?, cta_text = ?, landing_url = ?,
                    media_type = ?, media_url = ?, thumb_url = ?, publisher_platforms = ?,
                    start_date = ?, end_date = ?, days_running = ?, winner_tier = ?, last_seen_at = ?
                WHERE id = ?
                """,
                [
                    ad.page_id or page_id,
                    ad.page_name or comp["name"],
                    ad.is_active,
                    ad.display_format,
                    ad.body,
                    ad.headline,
                    ad.cta_text,
                    ad.landing_url,
                    ad.media_type,
                    ad.media_url,
                    ad.thumb_url,
                    platforms_json,
                    start_dt,
                    ad.end_date,
                    days_running,
                    tier,
                    now,
                    existing["id"],
                ],
            )
        else:
            new_ads_count += 1
            db.execute(
                """
                INSERT INTO meta_ads
                    (id, competitor_id, ad_archive_id, page_id, page_name, is_active, display_format,
                     body, headline, cta_text, landing_url, media_type, media_url, thumb_url,
                     publisher_platforms, start_date, end_date, days_running, winner_tier, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    str(uuid.uuid4()),
                    competitor_id,
                    ad.ad_archive_id,
                    ad.page_id or page_id,
                    ad.page_name or comp["name"],
                    ad.is_active,
                    ad.display_format,
                    ad.body,
                    ad.headline,
                    ad.cta_text,
                    ad.landing_url,
                    ad.media_type,
                    ad.media_url,
                    ad.thumb_url,
                    platforms_json,
                    start_dt,
                    ad.end_date,
                    days_running,
                    tier,
                    now,
                    now,
                ],
            )

    stopped_ads_count = 0
    for archive_id, row in existing_by_archive.items():
        if row.get("is_active") and archive_id not in seen_archive_ids:
            stopped_ads_count += 1
            db.execute(
                "UPDATE meta_ads SET is_active = FALSE, end_date = ?, last_seen_at = ? WHERE id = ?",
                [now, now, row["id"]],
            )

    # Record velocity snapshot
    stats = db.fetch_one(
        """
        SELECT
            COUNT(*) FILTER (WHERE is_active) AS active_cnt,
            COUNT(*) FILTER (WHERE is_active AND winner_tier IN ('winner', 'gold', 'evergreen')) AS winner_cnt,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'gold') AS gold_cnt,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'evergreen') AS evergreen_cnt
        FROM meta_ads
        WHERE competitor_id = ?
        """,
        [competitor_id],
    ) or {}

    active_cnt = int(stats.get("active_cnt") or 0)
    winner_cnt = int(stats.get("winner_cnt") or 0)
    gold_cnt = int(stats.get("gold_cnt") or 0)
    evergreen_cnt = int(stats.get("evergreen_cnt") or 0)

    db.execute(
        """
        INSERT INTO ad_velocity_snapshots
            (id, competitor_id, scanned_at, active_ad_count, new_ads_count, stopped_ads_count,
             winner_count, gold_count, evergreen_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            str(uuid.uuid4()),
            competitor_id,
            now,
            active_cnt,
            new_ads_count,
            stopped_ads_count,
            winner_cnt,
            gold_cnt,
            evergreen_cnt,
        ],
    )

    if new_ads_count > 0:
        event_type = "ad_surge" if new_ads_count >= 5 else "ad_launched"
        severity = "high" if new_ads_count >= 5 else "medium"
        title = (
            f"Meta Ad Surge: +{new_ads_count} new ads launched"
            if new_ads_count >= 5
            else f"Launched {new_ads_count} new Meta ad{'s' if new_ads_count > 1 else ''}"
        )
        db.execute(
            """
            INSERT INTO change_events
                (id, competitor_id, event_type, severity, title, summary, entity_id, old_value, new_value, diff_text, metadata_json, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
            """,
            [
                str(uuid.uuid4()),
                competitor_id,
                event_type,
                severity,
                title,
                f"{comp['name']} now has {active_cnt} active Meta ads ({winner_cnt} running 30d+).",
                page_id,
                str(len(prev_active_ids)),
                str(active_cnt),
                json.dumps({"new_ads": new_ads_count, "stopped_ads": stopped_ads_count, "source": result["source"]}),
                now,
            ],
        )

    run_sql_models(db)

    return {
        "competitor_id": competitor_id,
        "status": "completed",
        "source": result["source"],
        "ads_synced": len(fetched),
        "active_ads": active_cnt,
        "new_ads": new_ads_count,
        "stopped_ads": stopped_ads_count,
        "message": f"Synced {len(fetched)} Meta ads ({new_ads_count} new, {stopped_ads_count} stopped).",
    }
