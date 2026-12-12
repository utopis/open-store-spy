"""Pure, deterministic change diff engine and best-seller heuristic scorer.

Compares consecutive catalog, tech-stack, and page snapshots to emit structured
competitor change events.
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import datetime
from typing import Any

from app.collectors.page_watcher import build_unified_diff


def compute_bestseller_score(
    bestseller_rank: int | None,
    review_count: int = 0,
    restock_count: int = 0,
    available: bool = True,
) -> float:
    """Compute a 0-100 estimated best-seller heuristic score."""
    if bestseller_rank is not None and bestseller_rank > 0:
        rank_pts = max(5.0, 45.0 - ((bestseller_rank - 1) * 2.5))
    else:
        rank_pts = 10.0

    review_pts = min(30.0, math.log(max(review_count, 0) + 1) * 5.2)
    restock_pts = min(15.0, max(restock_count, 0) * 3.0)
    avail_pts = 10.0 if available else 0.0
    return round(min(100.0, rank_pts + review_pts + restock_pts + avail_pts), 1)


def diff_catalog_snapshots(
    competitor_id: str,
    previous_products: list[dict[str, Any]],
    current_products: list[dict[str, Any]],
    occurred_at: datetime,
) -> list[dict[str, Any]]:
    """Compare previous vs current product catalog state and emit change events."""
    prev_map = {str(p["external_id"]): p for p in previous_products if p.get("removed_at") is None}
    curr_map = {str(p["external_id"]): p for p in current_products}
    events: list[dict[str, Any]] = []

    # 1. New product launches & changes on existing products
    for ext_id, curr in curr_map.items():
        if ext_id not in prev_map:
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "product_launched",
                    "severity": "high",
                    "title": f"New product launched: {curr['title']}",
                    "summary": f"Launched at ${curr['price']:.2f} ({curr.get('product_type') or 'Catalog'}).",
                    "entity_id": ext_id,
                    "old_value": "",
                    "new_value": f"${curr['price']:.2f}",
                    "diff_text": "",
                    "metadata_json": json.dumps({"handle": curr.get("handle", ""), "price": curr["price"]}),
                    "occurred_at": occurred_at,
                }
            )
            continue

        prev = prev_map[ext_id]
        prev_price = float(prev.get("price") or 0)
        curr_price = float(curr.get("price") or 0)
        prev_cmp = prev.get("compare_at_price")
        curr_cmp = curr.get("compare_at_price")
        prev_on_sale = prev_cmp is not None and float(prev_cmp) > prev_price
        curr_on_sale = curr_cmp is not None and float(curr_cmp) > curr_price

        # Sale started / ended via compare_at_price
        if not prev_on_sale and curr_on_sale:
            discount_pct = round(((float(curr_cmp) - curr_price) / float(curr_cmp)) * 100.0, 1)
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "sale_started",
                    "severity": "high",
                    "title": f"Sale started on {curr['title']} (-{discount_pct:.0f}%)",
                    "summary": f"Marked down from ${float(curr_cmp):.2f} to ${curr_price:.2f}.",
                    "entity_id": ext_id,
                    "old_value": f"${prev_price:.2f}",
                    "new_value": f"${curr_price:.2f} (compare at ${float(curr_cmp):.2f})",
                    "diff_text": "",
                    "metadata_json": json.dumps({"discount_pct": discount_pct, "handle": curr.get("handle", "")}),
                    "occurred_at": occurred_at,
                }
            )
        elif prev_on_sale and not curr_on_sale:
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "sale_ended",
                    "severity": "medium",
                    "title": f"Sale ended on {curr['title']}",
                    "summary": f"Compare-at discount removed; current price ${curr_price:.2f}.",
                    "entity_id": ext_id,
                    "old_value": f"${prev_price:.2f} (compare at ${float(prev_cmp):.2f})",
                    "new_value": f"${curr_price:.2f}",
                    "diff_text": "",
                    "metadata_json": json.dumps({"handle": curr.get("handle", "")}),
                    "occurred_at": occurred_at,
                }
            )
        elif abs(curr_price - prev_price) >= 0.50:
            delta = curr_price - prev_price
            direction = "increased" if delta > 0 else "dropped"
            pct = abs(delta / prev_price * 100.0) if prev_price > 0 else 0.0
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "price_change",
                    "severity": "high" if pct >= 10.0 else "medium",
                    "title": f"Price {direction} on {curr['title']} ({'+' if delta > 0 else '-'}{pct:.0f}%)",
                    "summary": f"Price moved from ${prev_price:.2f} to ${curr_price:.2f}.",
                    "entity_id": ext_id,
                    "old_value": f"${prev_price:.2f}",
                    "new_value": f"${curr_price:.2f}",
                    "diff_text": "",
                    "metadata_json": json.dumps({"delta": round(delta, 2), "pct": round(pct, 1)}),
                    "occurred_at": occurred_at,
                }
            )

    # 2. Removed / discontinued products
    for ext_id, prev in prev_map.items():
        if ext_id not in curr_map:
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "product_removed",
                    "severity": "low",
                    "title": f"Product removed: {prev['title']}",
                    "summary": f"No longer listed in public catalog (was ${float(prev.get('price') or 0):.2f}).",
                    "entity_id": ext_id,
                    "old_value": f"${float(prev.get('price') or 0):.2f}",
                    "new_value": "Removed",
                    "diff_text": "",
                    "metadata_json": json.dumps({"handle": prev.get("handle", "")}),
                    "occurred_at": occurred_at,
                }
            )

    return events


def diff_tech_snapshots(
    competitor_id: str,
    previous_apps: list[dict[str, Any]],
    current_apps: list[dict[str, Any]],
    occurred_at: datetime,
) -> list[dict[str, Any]]:
    """Emit app_installed and app_removed events by comparing consecutive tech stacks."""
    prev_by_name = {str(a["name"]): a for a in previous_apps}
    curr_by_name = {str(a["name"]): a for a in current_apps}
    events: list[dict[str, Any]] = []

    for name, app in curr_by_name.items():
        if name not in prev_by_name:
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "app_installed",
                    "severity": "high",
                    "title": f"Installed {name} ({app.get('category', 'App')})",
                    "summary": f"Detected new storefront integration: {name} via {app.get('evidence', 'script fingerprint')}.",
                    "entity_id": name,
                    "old_value": "Not installed",
                    "new_value": name,
                    "diff_text": "",
                    "metadata_json": json.dumps({"category": app.get("category", "")}),
                    "occurred_at": occurred_at,
                }
            )

    for name, app in prev_by_name.items():
        if name not in curr_by_name:
            events.append(
                {
                    "id": str(uuid.uuid4()),
                    "competitor_id": competitor_id,
                    "event_type": "app_removed",
                    "severity": "medium",
                    "title": f"Removed {name} ({app.get('category', 'App')})",
                    "summary": f"No longer detected in storefront HTML/scripts: {name}.",
                    "entity_id": name,
                    "old_value": name,
                    "new_value": "Removed",
                    "diff_text": "",
                    "metadata_json": json.dumps({"category": app.get("category", "")}),
                    "occurred_at": occurred_at,
                }
            )

    return events


def diff_page_snapshots(
    competitor_id: str,
    previous_snapshot: dict[str, Any] | None,
    current_snapshot: dict[str, Any],
    occurred_at: datetime,
) -> list[dict[str, Any]]:
    """Emit page_changed event with unified diff when homepage/offer text changes."""
    if not previous_snapshot:
        return []
    if previous_snapshot.get("content_hash") == current_snapshot.get("content_hash"):
        return []

    old_text = str(previous_snapshot.get("clean_text") or "")
    new_text = str(current_snapshot.get("clean_text") or "")
    diff_text = build_unified_diff(old_text, new_text, label=str(current_snapshot.get("page_type") or "homepage"))

    old_hero = str(previous_snapshot.get("promo_banner") or previous_snapshot.get("hero_text") or "")
    new_hero = str(current_snapshot.get("promo_banner") or current_snapshot.get("hero_text") or "")

    return [
        {
            "id": str(uuid.uuid4()),
            "competitor_id": competitor_id,
            "event_type": "page_changed",
            "severity": "high" if old_hero != new_hero else "medium",
            "title": f"{str(current_snapshot.get('page_type') or 'Homepage').title()} offer/copy updated",
            "summary": (
                f"Offer banner/hero shifted to \"{new_hero[:120]}\""
                if new_hero and new_hero != old_hero
                else f"Detected content changes on {current_snapshot.get('url', '')}."
            ),
            "entity_id": str(current_snapshot.get("url") or ""),
            "old_value": old_hero[:200],
            "new_value": new_hero[:200],
            "diff_text": diff_text,
            "metadata_json": json.dumps(
                {
                    "page_type": current_snapshot.get("page_type", "homepage"),
                    "old_hash": previous_snapshot.get("content_hash", ""),
                    "new_hash": current_snapshot.get("content_hash", ""),
                }
            ),
            "occurred_at": occurred_at,
        }
    ]
