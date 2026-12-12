"""Live competitor scan pipeline orchestrating catalog, tech, and page collectors.

Uses dlt-compatible resource extraction, updates DuckDB tables, runs the change diff
engine, refreshes ./models/*.sql views, and dispatches configured alerts.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.collectors.alerts import dispatch_change_alerts
from app.collectors.change_engine import (
    diff_catalog_snapshots,
    diff_page_snapshots,
    diff_tech_snapshots,
)
from app.collectors.meta_ads import sync_competitor_meta_ads
from app.collectors.page_watcher import snapshot_page
from app.collectors.shopify_catalog import fetch_shopify_catalog, shopify_products_resource
from app.collectors.tech_detector import detect_tech_from_response, fetch_domain_intel
from app.config import get_settings
from app.db import Database
from app.sql_runner import run_sql_models


async def scan_competitor_live(db: Database, competitor_id: str) -> dict[str, Any]:
    """Execute a full live scan (catalog + tech stack + homepage diff) for one store."""
    comp = db.fetch_one("SELECT * FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise ValueError(f"Competitor {competitor_id} not found")

    if str(comp["domain"]).endswith(".example"):
        return {
            "competitor_id": competitor_id,
            "status": "skipped_demo_domain",
            "message": "Demo .example domains use seeded historical snapshots. Add a real domain to run live scans.",
            "events_created": 0,
        }

    settings = get_settings()
    proxy = settings.crawlee_proxy_url.strip() or None
    now = datetime.now(timezone.utc)
    all_events: list[dict[str, Any]] = []

    # 1. Fetch homepage HTML + headers (used for both page diff and tech detection)
    try:
        page_snap = await snapshot_page(comp["store_url"], page_type="homepage", proxy_url=proxy)
    except Exception as exc:
        return {
            "competitor_id": competitor_id,
            "status": "error",
            "message": f"Could not reach {comp['domain']}: {exc}",
            "products_scraped": 0,
            "tech_detected": 0,
            "events_created": 0,
        }
    prev_page = db.fetch_one(
        """
        SELECT * FROM page_snapshots
        WHERE competitor_id = ? AND page_type = 'homepage'
        ORDER BY scanned_at DESC LIMIT 1
        """,
        [competitor_id],
    )
    new_page_dict = {
        "id": str(uuid.uuid4()),
        "competitor_id": competitor_id,
        "page_type": "homepage",
        "url": page_snap.url,
        "scanned_at": now,
        "content_hash": page_snap.content_hash,
        "title": page_snap.title,
        "hero_text": page_snap.hero_text,
        "promo_banner": page_snap.promo_banner,
        "clean_text": page_snap.clean_text,
    }
    db.execute(
        """
        INSERT INTO page_snapshots
            (id, competitor_id, page_type, url, scanned_at, content_hash, title, hero_text, promo_banner, clean_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            new_page_dict["id"],
            competitor_id,
            new_page_dict["page_type"],
            new_page_dict["url"],
            now,
            new_page_dict["content_hash"],
            new_page_dict["title"],
            new_page_dict["hero_text"],
            new_page_dict["promo_banner"],
            new_page_dict["clean_text"],
        ],
    )
    all_events.extend(diff_page_snapshots(competitor_id, prev_page, new_page_dict, now))

    # 2. Tech stack detection + domain intel
    detected_tech = detect_tech_from_response(page_snap.raw_html, page_snap.headers)
    detected_dicts = [t.to_dict() for t in detected_tech]
    prev_tech_rows = db.fetch_all(
        "SELECT app_name AS name, category, confidence, evidence FROM competitor_tech_current WHERE competitor_id = ?",
        [competitor_id],
    )
    if prev_tech_rows:
        all_events.extend(diff_tech_snapshots(competitor_id, prev_tech_rows, detected_dicts, now))

    db.execute(
        "INSERT INTO tech_snapshots (id, competitor_id, scanned_at, detected_apps_json) VALUES (?, ?, ?, ?)",
        [str(uuid.uuid4()), competitor_id, now, json.dumps(detected_dicts)],
    )
    db.execute("DELETE FROM competitor_tech_current WHERE competitor_id = ?", [competitor_id])
    for tech in detected_tech:
        db.execute(
            """
            INSERT INTO competitor_tech_current
                (competitor_id, app_name, category, confidence, evidence, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [competitor_id, tech.name, tech.category, tech.confidence, tech.evidence, now, now],
        )

    intel = await fetch_domain_intel(
        comp["domain"],
        headers=page_snap.headers,
        html=page_snap.raw_html,
        webcheck_url=settings.webcheck_url,
    )
    db.execute(
        """
        UPDATE competitors
        SET last_scanned_at = ?, dns_provider = ?, ssl_issuer = ?, hosting = ?, theme_name = ?
        WHERE id = ?
        """,
        [now, intel["dns_provider"], intel["ssl_issuer"], intel["hosting"], intel["theme_name"], competitor_id],
    )

    # 3. Shopify catalog scrape + dlt-normalized product ingestion + diff
    catalog = await fetch_shopify_catalog(comp["store_url"], comp["domain"], proxy_url=proxy)
    prev_products = db.fetch_all("SELECT * FROM products WHERE competitor_id = ?", [competitor_id])
    normalized_curr = list(shopify_products_resource(catalog.products, competitor_id))

    if prev_products and normalized_curr:
        all_events.extend(diff_catalog_snapshots(competitor_id, prev_products, normalized_curr, now))

    metrics = catalog.summary_metrics
    db.execute(
        """
        INSERT INTO catalog_snapshots
            (id, competitor_id, scanned_at, product_count, avg_price, median_price, min_price, max_price, on_sale_count, avg_discount_pct, collections_count, raw_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            str(uuid.uuid4()),
            competitor_id,
            now,
            metrics["product_count"],
            metrics["avg_price"],
            metrics["median_price"],
            metrics["min_price"],
            metrics["max_price"],
            metrics["on_sale_count"],
            metrics["avg_discount_pct"],
            metrics["collections_count"],
            catalog.raw_hash,
        ],
    )

    prev_by_ext = {str(p["external_id"]): p for p in prev_products}
    seen_exts: set[str] = set()
    for item in normalized_curr:
        ext_id = str(item["external_id"])
        seen_exts.add(ext_id)
        existing = prev_by_ext.get(ext_id)
        prod_id = existing["id"] if existing else str(uuid.uuid4())
        restock_count = int(existing.get("restock_count") or 0) if existing else 0
        if existing and not existing.get("available") and item["available"]:
            restock_count += 1

        if existing:
            db.execute(
                """
                UPDATE products
                SET title = ?, product_type = ?, vendor = ?, price = ?, compare_at_price = ?,
                    available = ?, variants_count = ?, images_count = ?, tags = ?,
                    bestseller_rank = ?, restock_count = ?, last_seen_at = ?, removed_at = NULL,
                    product_url = ?, image_url = ?
                WHERE id = ?
                """,
                [
                    item["title"],
                    item["product_type"],
                    item["vendor"],
                    item["price"],
                    item["compare_at_price"],
                    item["available"],
                    item["variants_count"],
                    item["images_count"],
                    item["tags"],
                    item["bestseller_rank"],
                    restock_count,
                    now,
                    item["product_url"],
                    item["image_url"],
                    prod_id,
                ],
            )
        else:
            db.execute(
                """
                INSERT INTO products
                    (id, competitor_id, external_id, handle, title, product_type, vendor, price, compare_at_price,
                     currency, available, variants_count, images_count, tags, bestseller_rank, review_count,
                     restock_count, first_seen_at, last_seen_at, removed_at, product_url, image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'USD', ?, ?, ?, ?, ?, 0, 0, ?, ?, NULL, ?, ?)
                """,
                [
                    prod_id,
                    competitor_id,
                    ext_id,
                    item["handle"],
                    item["title"],
                    item["product_type"],
                    item["vendor"],
                    item["price"],
                    item["compare_at_price"],
                    item["available"],
                    item["variants_count"],
                    item["images_count"],
                    item["tags"],
                    item["bestseller_rank"],
                    now,
                    now,
                    item["product_url"],
                    item["image_url"],
                ],
            )

        db.execute(
            """
            INSERT INTO product_price_history
                (id, competitor_id, product_id, recorded_at, price, compare_at_price, available, bestseller_rank)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                str(uuid.uuid4()),
                competitor_id,
                prod_id,
                now,
                item["price"],
                item["compare_at_price"],
                item["available"],
                item["bestseller_rank"],
            ],
        )

    # Mark missing products as removed
    if normalized_curr:
        for ext_id, existing in prev_by_ext.items():
            if ext_id not in seen_exts and existing.get("removed_at") is None:
                db.execute("UPDATE products SET removed_at = ? WHERE id = ?", [now, existing["id"]])

    # 4. Persist emitted change events
    for ev in all_events:
        db.execute(
            """
            INSERT INTO change_events
                (id, competitor_id, event_type, severity, title, summary, entity_id, old_value, new_value, diff_text, metadata_json, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ev["id"],
                ev["competitor_id"],
                ev["event_type"],
                ev["severity"],
                ev["title"],
                ev["summary"],
                ev["entity_id"],
                ev["old_value"],
                ev["new_value"],
                ev["diff_text"],
                ev["metadata_json"],
                ev["occurred_at"],
            ],
        )

    meta_ads_result: dict[str, Any] | None = None
    if str(comp.get("meta_page_id") or "").strip():
        meta_ads_result = await sync_competitor_meta_ads(db, competitor_id)

    run_sql_models(db)
    alerts_result = await dispatch_change_alerts(db, all_events, comp["name"])

    return {
        "competitor_id": competitor_id,
        "status": "completed",
        "products_scraped": len(normalized_curr),
        "tech_detected": len(detected_tech),
        "events_created": len(all_events),
        "catalog_source": catalog.source,
        "meta_ads": meta_ads_result,
        "alerts": alerts_result,
    }
