"""All REST API endpoints (/api/*) and inbound webhooks (/webhooks/change)."""

from __future__ import annotations

import csv
import io
import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import __version__
from app.collectors.alerts import build_weekly_digest, dispatch_change_alerts
from app.collectors.change_engine import diff_page_snapshots
from app.collectors.dlt_pipeline import scan_competitor_live
from app.collectors.mailpit_poller import poll_mailpit_inbox
from app.collectors.meta_ads import sync_competitor_meta_ads
from app.collectors.page_watcher import (
    ChangeDetectionClient,
    build_side_by_side_diff,
    compute_content_hash,
)
from app.config import (
    INTEGRATION_SPECS,
    get_settings,
    mask_value,
    read_env_map,
    write_env_updates,
)
from app.db import Database, get_db
from app.seed import seed_demo_data
from app.sql_runner import run_sql_models

api_router = APIRouter(prefix="/api", tags=["api"])
webhook_router = APIRouter(tags=["webhooks"])


# ---------- Pydantic Schemas ----------


class AddCompetitorRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=300)
    name: str | None = Field(default=None, max_length=120)
    category: str = Field(default="DTC Brand", max_length=80)
    meta_page_id: str = Field(default="", max_length=64)
    meta_country: str = Field(default="US", max_length=8)
    scan_now: bool = Field(default=False)


class UpdateCompetitorRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=80)
    meta_page_id: str | None = Field(default=None, max_length=64)
    meta_country: str | None = Field(default=None, max_length=8)


class CreateBoardRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=400)


class UpdateBoardRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=400)


class SaveBoardAdRequest(BaseModel):
    ad_id: str = Field(..., min_length=1, max_length=120)
    note: str = Field(default="", max_length=500)


class CreateAlertRuleRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    event_types: list[str] = Field(..., min_length=1)
    channel: str = Field(default="slack")
    enabled: bool = Field(default=True)


class UpdateAlertRuleRequest(BaseModel):
    enabled: bool | None = None
    name: str | None = None
    event_types: list[str] | None = None
    channel: str | None = None


class SaveSettingsRequest(BaseModel):
    values: dict[str, str]


class ChangeWebhookPayload(BaseModel):
    watch_url: str = Field(default="", alias="watch_url")
    url: str = Field(default="")
    watch_title: str = Field(default="")
    current_snapshot: str = Field(default="")
    diff: str = Field(default="")
    domain: str = Field(default="")


# ---------- Helpers ----------

DOMAIN_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
ALLOWED_ALERT_CHANNELS = {"slack", "email", "webhook"}
ALLOWED_ALERT_EVENT_TYPES = {
    "all",
    "product_launched",
    "product_removed",
    "sale_started",
    "sale_ended",
    "price_change",
    "app_installed",
    "app_removed",
    "page_changed",
    "email_received",
    "ad_launched",
    "ad_surge",
}


def normalize_store_url(raw_url: str) -> tuple[str, str]:
    """Return (domain, https_url) from user input like 'brand.com' or 'https://www.brand.com/foo'."""
    cleaned = raw_url.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Store URL is required")
    if " " in cleaned:
        raise HTTPException(status_code=400, detail=f"Invalid store domain: {raw_url}")
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    try:
        parsed = urlparse(cleaned)
        hostname = (parsed.hostname or "").lower().strip()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid store URL: {raw_url}") from exc
    domain = hostname[4:] if hostname.startswith("www.") else hostname
    if not domain or not DOMAIN_RE.match(domain):
        raise HTTPException(status_code=400, detail=f"Invalid store domain: {raw_url}")
    return domain, f"https://{domain}"


def _validate_alert_fields(
    name: str | None = None,
    channel: str | None = None,
    event_types: list[str] | None = None,
) -> tuple[str | None, str | None, str | None]:
    clean_name: str | None = None
    if name is not None:
        clean_name = name.strip()
        if len(clean_name) < 2 or len(clean_name) > 120:
            raise HTTPException(status_code=400, detail="Alert rule name must be between 2 and 120 characters.")

    clean_channel: str | None = None
    if channel is not None:
        clean_channel = channel.strip().lower()
        if clean_channel not in ALLOWED_ALERT_CHANNELS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid alert channel '{channel}'. Must be one of: slack, email, webhook.",
            )

    clean_types_str: str | None = None
    if event_types is not None:
        cleaned = [t.strip().lower() for t in event_types if t and t.strip()]
        if not cleaned:
            raise HTTPException(status_code=400, detail="At least one event type is required.")
        invalid = [t for t in cleaned if t not in ALLOWED_ALERT_EVENT_TYPES]
        if invalid:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid event type(s): {', '.join(invalid)}",
            )
        clean_types_str = ",".join(dict.fromkeys(cleaned))

    return clean_name, clean_channel, clean_types_str


def _serialize_value(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.isoformat()
    if hasattr(val, "isoformat"):
        return val.isoformat()
    return val


def _serialize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: _serialize_value(v) for k, v in row.items()} for row in rows]


def _csv_response(rows: list[dict[str, Any]], filename: str, columns: list[str] | None = None) -> StreamingResponse:
    buf = io.StringIO()
    if columns is None:
        columns = list(rows[0].keys()) if rows else ["empty"]
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _serialize_value(row.get(k, "")) for k in columns})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _date_cutoff(db: Database, days: int) -> datetime:
    row = db.fetch_one("SELECT COALESCE(MAX(occurred_at), CURRENT_TIMESTAMP) AS max_dt FROM change_events")
    max_dt = row["max_dt"] if row and row.get("max_dt") else datetime.now(timezone.utc)
    return max_dt - timedelta(days=max(1, days))


def _attach_tech_chips(db: Database, competitors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tech_rows = db.fetch_all(
        "SELECT competitor_id, app_name, category, confidence FROM competitor_tech_current ORDER BY app_name"
    )
    by_comp: dict[str, list[dict[str, Any]]] = {}
    for tr in tech_rows:
        by_comp.setdefault(tr["competitor_id"], []).append(
            {"name": tr["app_name"], "category": tr["category"], "confidence": tr["confidence"]}
        )
    result = _serialize_rows(competitors)
    for comp in result:
        comp["tech_stack"] = by_comp.get(comp["id"], [])
    return result


# ---------- Health & Dashboard ----------


@api_router.get("/health")
def health(db: Database = Depends(get_db)) -> dict[str, Any]:
    comp_cnt = int((db.fetch_one("SELECT COUNT(*) AS c FROM competitors") or {}).get("c") or 0)
    ev_cnt = int((db.fetch_one("SELECT COUNT(*) AS c FROM change_events") or {}).get("c") or 0)
    prod_cnt = int((db.fetch_one("SELECT COUNT(*) AS c FROM products") or {}).get("c") or 0)
    ads_cnt = int((db.fetch_one("SELECT COUNT(*) AS c FROM meta_ads WHERE is_active") or {}).get("c") or 0)
    mode = "demo" if db.is_demo_mode() else "live"
    return {
        "status": "ok",
        "mode": mode,
        "version": __version__,
        "competitors_count": comp_cnt,
        "products_count": prod_cnt,
        "events_count": ev_cnt,
        "active_ads_count": ads_cnt,
    }


@api_router.get("/dashboard/overview")
def dashboard_overview(
    days: int = Query(default=30, ge=1, le=365),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    cutoff = _date_cutoff(db, days)
    mode = "demo" if db.is_demo_mode() else "live"

    comp_stats = db.fetch_one(
        """
        SELECT
            COUNT(*) AS tracked_stores,
            COALESCE(SUM(product_count), 0) AS total_products,
            ROUND(COALESCE(AVG(avg_price), 0), 2) AS avg_catalog_price,
            COALESCE(SUM(on_sale_count), 0) AS active_sale_skus,
            ROUND(COALESCE(AVG(NULLIF(avg_discount_pct, 0)), 0), 1) AS avg_discount_pct,
            COALESCE(SUM(active_ads_count), 0) AS active_ads_count,
            COALESCE(SUM(winner_ads_count), 0) AS winner_ads_count
        FROM stg_competitors
        """
    ) or {}

    event_counts = db.fetch_one(
        """
        SELECT
            COUNT(*) AS total_events,
            SUM(CASE WHEN event_type = 'product_launched' THEN 1 ELSE 0 END) AS new_launches,
            SUM(CASE WHEN event_type IN ('sale_started', 'price_change') THEN 1 ELSE 0 END) AS price_promo_moves,
            SUM(CASE WHEN event_type IN ('app_installed', 'app_removed') THEN 1 ELSE 0 END) AS tech_changes,
            SUM(CASE WHEN event_type = 'page_changed' THEN 1 ELSE 0 END) AS page_changes
        FROM stg_events
        WHERE occurred_at >= ?
        """,
        [cutoff],
    ) or {}

    velocity = db.fetch_all(
        """
        SELECT
            CAST(event_date AS VARCHAR) AS date,
            COUNT(*) AS total,
            SUM(CASE WHEN event_type = 'product_launched' THEN 1 ELSE 0 END) AS launches,
            SUM(CASE WHEN event_type IN ('price_change', 'sale_started', 'sale_ended') THEN 1 ELSE 0 END) AS pricing,
            SUM(CASE WHEN event_type IN ('app_installed', 'app_removed', 'page_changed') THEN 1 ELSE 0 END) AS site_tech
        FROM stg_events
        WHERE occurred_at >= ?
        GROUP BY event_date
        ORDER BY event_date ASC
        """,
        [cutoff],
    )

    recent_events = db.fetch_all(
        """
        SELECT id, competitor_id, competitor_name, competitor_domain, event_type, severity,
               title, summary, old_value, new_value, occurred_at
        FROM stg_events
        WHERE occurred_at >= ?
        ORDER BY occurred_at DESC
        LIMIT 8
        """,
        [cutoff],
    )

    return {
        "mode": mode,
        "days": days,
        "kpis": {
            "tracked_stores": int(comp_stats.get("tracked_stores") or 0),
            "total_products": int(comp_stats.get("total_products") or 0),
            "avg_catalog_price": float(comp_stats.get("avg_catalog_price") or 0.0),
            "active_sale_skus": int(comp_stats.get("active_sale_skus") or 0),
            "avg_discount_pct": float(comp_stats.get("avg_discount_pct") or 0.0),
            "active_ads_count": int(comp_stats.get("active_ads_count") or 0),
            "winner_ads_count": int(comp_stats.get("winner_ads_count") or 0),
            "total_events": int(event_counts.get("total_events") or 0),
            "new_launches": int(event_counts.get("new_launches") or 0),
            "price_promo_moves": int(event_counts.get("price_promo_moves") or 0),
            "tech_changes": int(event_counts.get("tech_changes") or 0),
            "page_changes": int(event_counts.get("page_changes") or 0),
        },
        "velocity": _serialize_rows(velocity),
        "recent_events": _serialize_rows(recent_events),
    }


# ---------- Competitors (Watchlist & Store Detail) ----------


@api_router.get("/competitors")
def list_competitors(
    search: str = Query(default=""),
    category: str = Query(default=""),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: list[Any] = []
    if search.strip():
        clauses.append("(LOWER(name) LIKE ? OR LOWER(domain) LIKE ?)")
        pattern = f"%{search.strip().lower()}%"
        params.extend([pattern, pattern])
    if category.strip() and category.lower() != "all":
        clauses.append("category = ?")
        params.append(category.strip())

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = db.fetch_all(f"SELECT * FROM stg_competitors {where} ORDER BY events_30d DESC, name ASC", params)
    items = _attach_tech_chips(db, rows)
    categories = [r["category"] for r in db.fetch_all("SELECT DISTINCT category FROM competitors ORDER BY category")]
    return {"items": items, "categories": categories, "total": len(items)}


@api_router.get("/competitors/export.csv")
def export_competitors_csv(
    search: str = Query(default=""),
    category: str = Query(default=""),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    clauses: list[str] = []
    params: list[Any] = []
    if search.strip():
        clauses.append("(LOWER(name) LIKE ? OR LOWER(domain) LIKE ?)")
        pattern = f"%{search.strip().lower()}%"
        params.extend([pattern, pattern])
    if category.strip() and category.lower() != "all":
        clauses.append("category = ?")
        params.append(category.strip())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = db.fetch_all(f"SELECT * FROM stg_competitors {where} ORDER BY name ASC", params)
    items = _attach_tech_chips(db, rows)
    cols = [
        "name",
        "domain",
        "category",
        "product_count",
        "avg_price",
        "on_sale_count",
        "avg_discount_pct",
        "tech_count",
        "tech_stack",
        "events_30d",
        "last_change_at",
        "last_event_title",
    ]
    flat = []
    for item in items:
        flat.append(
            {
                "name": item["name"],
                "domain": item["domain"],
                "category": item["category"],
                "product_count": item["product_count"],
                "avg_price": item["avg_price"],
                "on_sale_count": item["on_sale_count"],
                "avg_discount_pct": item["avg_discount_pct"],
                "tech_count": item["tech_count"],
                "tech_stack": "; ".join(t["name"] for t in item["tech_stack"]),
                "events_30d": item["events_30d"],
                "last_change_at": item["last_change_at"],
                "last_event_title": item["last_event_title"],
            }
        )
    return _csv_response(flat, "open-store-spy-watchlist.csv", columns=cols)


@api_router.post("/competitors")
async def add_competitor(payload: AddCompetitorRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    domain, store_url = normalize_store_url(payload.url)
    existing = db.fetch_one("SELECT id FROM competitors WHERE domain = ?", [domain])
    if existing:
        raise HTTPException(status_code=409, detail=f"Competitor {domain} is already being watched.")

    comp_id = f"comp-{uuid.uuid4().hex[:10]}"
    display_name = (payload.name or "").strip() or domain.split(".")[0].replace("-", " ").title()
    now = datetime.now(timezone.utc)
    is_demo = domain.endswith(".example")

    watch_ids: list[str] = []
    settings = get_settings()
    if settings.changedetection_url.strip() and settings.changedetection_api_key.strip() and not is_demo:
        cd_client = ChangeDetectionClient(settings.changedetection_url, settings.changedetection_api_key)
        webhook_target = f"http://localhost:{settings.port}/webhooks/change"
        for watch_url in [store_url, f"{store_url}/collections/all"]:
            wid = await cd_client.register_watch(watch_url, tag=domain, webhook_url=webhook_target)
            if wid:
                watch_ids.append(wid)

    clean_page_id = re.sub(r"[^0-9]", "", (payload.meta_page_id or "").strip())
    clean_country = ((payload.meta_country or "US").strip().upper() or "US")[:4]

    db.execute(
        """
        INSERT INTO competitors
            (id, domain, name, category, store_url, status, is_demo, created_at, last_scanned_at,
             dns_provider, ssl_issuer, hosting, theme_name, changedetection_watch_ids, meta_page_id, meta_country)
        VALUES (?, ?, ?, ?, ?, 'active', ?, ?, NULL, '', '', '', '', ?, ?, ?)
        """,
        [
            comp_id,
            domain,
            display_name,
            payload.category.strip() or "DTC Brand",
            store_url,
            is_demo,
            now,
            json.dumps(watch_ids),
            clean_page_id,
            clean_country,
        ],
    )
    run_sql_models(db)

    scan_result = None
    if payload.scan_now and not is_demo:
        scan_result = await scan_competitor_live(db, comp_id)

    row = db.fetch_one("SELECT * FROM stg_competitors WHERE id = ?", [comp_id])
    item = _attach_tech_chips(db, [row])[0] if row else {"id": comp_id, "domain": domain}
    return {"item": item, "watch_ids": watch_ids, "scan_result": scan_result}


@api_router.patch("/competitors/{competitor_id}")
def update_competitor(
    competitor_id: str,
    payload: UpdateCompetitorRequest,
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    existing = db.fetch_one("SELECT * FROM competitors WHERE id = ?", [competitor_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Competitor not found")

    new_name = payload.name.strip() if payload.name is not None and payload.name.strip() else existing["name"]
    new_cat = payload.category.strip() if payload.category is not None and payload.category.strip() else existing["category"]
    new_page_id = (
        re.sub(r"[^0-9]", "", payload.meta_page_id.strip())
        if payload.meta_page_id is not None
        else str(existing.get("meta_page_id") or "")
    )
    new_country = (
        (payload.meta_country.strip().upper() or "US")[:4]
        if payload.meta_country is not None
        else str(existing.get("meta_country") or "US")
    )

    db.execute(
        "UPDATE competitors SET name = ?, category = ?, meta_page_id = ?, meta_country = ? WHERE id = ?",
        [new_name, new_cat, new_page_id, new_country, competitor_id],
    )
    run_sql_models(db)
    row = db.fetch_one("SELECT * FROM stg_competitors WHERE id = ?", [competitor_id])
    item = _attach_tech_chips(db, [row])[0] if row else {"id": competitor_id}
    return {"item": item}


@api_router.delete("/competitors/{competitor_id}")
def delete_competitor(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT id, name FROM competitors WHERE id = ?", [competitor_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Competitor not found")
    db.execute(
        "DELETE FROM swipe_board_ads WHERE ad_id IN (SELECT id FROM meta_ads WHERE competitor_id = ?)",
        [competitor_id],
    )
    for table in [
        "ad_velocity_snapshots",
        "meta_ads",
        "email_events",
        "change_events",
        "page_snapshots",
        "competitor_tech_current",
        "tech_snapshots",
        "product_price_history",
        "products",
        "catalog_snapshots",
    ]:
        db.execute(f"DELETE FROM {table} WHERE competitor_id = ?", [competitor_id])
    db.execute("DELETE FROM competitors WHERE id = ?", [competitor_id])
    return {"deleted": True, "id": competitor_id}


@api_router.post("/competitors/{competitor_id}/scan")
async def trigger_competitor_scan(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return await scan_competitor_live(db, competitor_id)


@api_router.get("/competitors/{competitor_id}")
def get_competitor_detail(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    comp = db.fetch_one("SELECT * FROM stg_competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    tech_stack = db.fetch_all(
        """
        SELECT app_name AS name, category, confidence, evidence, first_seen_at, last_seen_at
        FROM competitor_tech_current
        WHERE competitor_id = ?
        ORDER BY category, app_name
        """,
        [competitor_id],
    )
    tech_history = db.fetch_all(
        """
        SELECT id, event_type, title, summary, old_value, new_value, occurred_at
        FROM change_events
        WHERE competitor_id = ? AND event_type IN ('app_installed', 'app_removed')
        ORDER BY occurred_at DESC
        """,
        [competitor_id],
    )
    price_trend = db.fetch_all(
        """
        SELECT CAST(snapshot_date AS VARCHAR) AS date, avg_price, median_price, product_count, on_sale_count, pct_on_sale, avg_discount_pct
        FROM mart_price_promo_trends
        WHERE competitor_id = ?
        ORDER BY snapshot_date ASC
        """,
        [competitor_id],
    )
    return {
        "competitor": _serialize_rows([comp])[0],
        "tech_stack": _serialize_rows(tech_stack),
        "tech_history": _serialize_rows(tech_history),
        "price_trend": _serialize_rows(price_trend),
    }


@api_router.get("/competitors/{competitor_id}/products")
def get_competitor_products(
    competitor_id: str,
    search: str = Query(default=""),
    on_sale_only: bool = Query(default=False),
    sort_by: str = Query(default="bestseller_score"),
    sort_dir: str = Query(default="desc"),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    allowed_sorts = {
        "bestseller_score": "bestseller_score",
        "price": "price",
        "discount_pct": "discount_pct",
        "review_count": "review_count",
        "first_seen_at": "first_seen_at",
        "title": "title",
    }
    order_col = allowed_sorts.get(sort_by, "bestseller_score")
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"

    clauses = ["competitor_id = ?"]
    params: list[Any] = [competitor_id]
    if search.strip():
        clauses.append("(LOWER(title) LIKE ? OR LOWER(product_type) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat])
    if on_sale_only:
        clauses.append("discount_pct > 0")

    rows = db.fetch_all(
        f"SELECT * FROM mart_bestsellers WHERE {' AND '.join(clauses)} ORDER BY {order_col} {direction}, title ASC",
        params,
    )

    # Attach 90d price sparklines
    hist_rows = db.fetch_all(
        """
        SELECT product_id, CAST(recorded_at AS DATE) AS dt, price, compare_at_price
        FROM product_price_history
        WHERE competitor_id = ?
        ORDER BY recorded_at ASC
        """,
        [competitor_id],
    )
    spark_map: dict[str, list[dict[str, Any]]] = {}
    for h in hist_rows:
        spark_map.setdefault(h["product_id"], []).append(
            {"date": str(h["dt"]), "price": float(h["price"]), "compare_at": h["compare_at_price"]}
        )

    items = _serialize_rows(rows)
    for item in items:
        item["price_history"] = spark_map.get(item["id"], [])

    return {"items": items, "total": len(items)}


@api_router.get("/competitors/{competitor_id}/products/export.csv")
def export_competitor_products_csv(
    competitor_id: str,
    search: str = Query(default=""),
    on_sale_only: bool = Query(default=False),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    clauses = ["competitor_id = ?"]
    params: list[Any] = [competitor_id]
    if search.strip():
        clauses.append("(LOWER(title) LIKE ? OR LOWER(product_type) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat])
    if on_sale_only:
        clauses.append("discount_pct > 0")

    rows = db.fetch_all(
        f"SELECT * FROM mart_bestsellers WHERE {' AND '.join(clauses)} ORDER BY bestseller_score DESC",
        params,
    )
    cols = [
        "title",
        "product_type",
        "price",
        "compare_at_price",
        "discount_pct",
        "bestseller_score",
        "bestseller_rank",
        "review_count",
        "restock_count",
        "available",
        "variants_count",
        "first_seen_at",
        "product_url",
    ]
    return _csv_response(rows, f"open-store-spy-products-{competitor_id}.csv", columns=cols)


@api_router.get("/competitors/{competitor_id}/timeline")
def get_competitor_timeline(
    competitor_id: str,
    event_type: str = Query(default="all"),
    days: int = Query(default=90, ge=1, le=365),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    cutoff = _date_cutoff(db, days)
    clauses = ["competitor_id = ?", "occurred_at >= ?"]
    params: list[Any] = [competitor_id, cutoff]
    if event_type and event_type != "all":
        clauses.append("event_type = ?")
        params.append(event_type)

    rows = db.fetch_all(
        f"SELECT * FROM stg_events WHERE {' AND '.join(clauses)} ORDER BY occurred_at DESC LIMIT 200",
        params,
    )
    return {"items": _serialize_rows(rows), "total": len(rows)}


@api_router.get("/competitors/{competitor_id}/pages")
def get_competitor_page_diffs(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    snaps = db.fetch_all(
        """
        SELECT id, page_type, url, scanned_at, content_hash, title, hero_text, promo_banner, clean_text
        FROM page_snapshots
        WHERE competitor_id = ?
        ORDER BY scanned_at DESC
        """,
        [competitor_id],
    )
    serialized = _serialize_rows(snaps)
    comparisons: list[dict[str, Any]] = []
    for idx in range(len(serialized) - 1):
        newer = serialized[idx]
        older = serialized[idx + 1]
        if newer["page_type"] != older["page_type"]:
            continue
        comparisons.append(
            {
                "id": f"{older['id']}->{newer['id']}",
                "page_type": newer["page_type"],
                "url": newer["url"],
                "previous_scanned_at": older["scanned_at"],
                "current_scanned_at": newer["scanned_at"],
                "previous_banner": older["promo_banner"],
                "current_banner": newer["promo_banner"],
                "previous_hero": older["hero_text"],
                "current_hero": newer["hero_text"],
                "side_by_side": build_side_by_side_diff(older["clean_text"], newer["clean_text"]),
            }
        )
    return {"snapshots": serialized, "comparisons": comparisons}


@api_router.get("/competitors/{competitor_id}/emails")
def get_competitor_emails(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    emails = db.fetch_all(
        """
        SELECT id, sender, subject, offer_percent, discount_code, preview_text, received_at
        FROM email_events
        WHERE competitor_id = ?
        ORDER BY received_at DESC
        """,
        [competitor_id],
    )
    calendar = db.fetch_all(
        """
        SELECT CAST(send_date AS VARCHAR) AS date, emails_sent, max_offer_pct, subjects, discount_codes
        FROM mart_email_calendar
        WHERE competitor_id = ?
        ORDER BY send_date ASC
        """,
        [competitor_id],
    )
    return {"emails": _serialize_rows(emails), "calendar": _serialize_rows(calendar)}


# ---------- Global Change Feed ----------


@api_router.get("/events")
def list_events(
    event_type: str = Query(default="all"),
    competitor_id: str = Query(default="all"),
    severity: str = Query(default="all"),
    days: int = Query(default=90, ge=1, le=365),
    search: str = Query(default=""),
    limit: int = Query(default=150, ge=1, le=500),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    cutoff = _date_cutoff(db, days)
    clauses = ["occurred_at >= ?"]
    params: list[Any] = [cutoff]

    if event_type and event_type != "all":
        clauses.append("event_type = ?")
        params.append(event_type)
    if competitor_id and competitor_id != "all":
        clauses.append("competitor_id = ?")
        params.append(competitor_id)
    if severity and severity != "all":
        clauses.append("severity = ?")
        params.append(severity)
    if search.strip():
        clauses.append("(LOWER(title) LIKE ? OR LOWER(summary) LIKE ? OR LOWER(competitor_name) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat, pat])

    rows = db.fetch_all(
        f"SELECT * FROM stg_events WHERE {' AND '.join(clauses)} ORDER BY occurred_at DESC LIMIT ?",
        [*params, limit],
    )
    return {"items": _serialize_rows(rows), "total": len(rows)}


@api_router.get("/events/export.csv")
def export_events_csv(
    event_type: str = Query(default="all"),
    competitor_id: str = Query(default="all"),
    severity: str = Query(default="all"),
    search: str = Query(default=""),
    days: int = Query(default=90, ge=1, le=365),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    cutoff = _date_cutoff(db, days)
    clauses = ["occurred_at >= ?"]
    params: list[Any] = [cutoff]
    if event_type and event_type != "all":
        clauses.append("event_type = ?")
        params.append(event_type)
    if competitor_id and competitor_id != "all":
        clauses.append("competitor_id = ?")
        params.append(competitor_id)
    if severity and severity != "all":
        clauses.append("severity = ?")
        params.append(severity)
    if search.strip():
        clauses.append("(LOWER(title) LIKE ? OR LOWER(summary) LIKE ? OR LOWER(competitor_name) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat, pat])
    rows = db.fetch_all(
        f"SELECT * FROM stg_events WHERE {' AND '.join(clauses)} ORDER BY occurred_at DESC",
        params,
    )
    cols = [
        "occurred_at",
        "competitor_name",
        "competitor_domain",
        "event_type",
        "severity",
        "title",
        "summary",
        "old_value",
        "new_value",
    ]
    return _csv_response(rows, "open-store-spy-change-feed.csv", columns=cols)


# ---------- Analytics (Price/Promo, Tech Leaderboard, Email Calendar) ----------


@api_router.get("/analytics/price-promo")
def analytics_price_promo(
    days: int = Query(default=90, ge=7, le=365),
    competitor_id: str = Query(default="all"),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    max_row = db.fetch_one("SELECT COALESCE(MAX(snapshot_date), CURRENT_DATE) AS max_d FROM mart_price_promo_trends")
    max_d = max_row["max_d"] if max_row and max_row.get("max_d") else datetime.now(timezone.utc).date()
    cutoff_date = max_d - timedelta(days=days)

    clauses = ["snapshot_date >= ?"]
    params: list[Any] = [cutoff_date]
    if competitor_id and competitor_id != "all":
        clauses.append("competitor_id = ?")
        params.append(competitor_id)

    per_store = db.fetch_all(
        f"""
        SELECT CAST(snapshot_date AS VARCHAR) AS date, competitor_id, competitor_name,
               avg_price, median_price, product_count, on_sale_count, pct_on_sale, avg_discount_pct
        FROM mart_price_promo_trends
        WHERE {' AND '.join(clauses)}
        ORDER BY snapshot_date ASC, competitor_name ASC
        """,
        params,
    )

    global_daily = db.fetch_all(
        f"""
        SELECT
            CAST(snapshot_date AS VARCHAR) AS date,
            ROUND(AVG(avg_price), 2) AS avg_price,
            ROUND(AVG(pct_on_sale), 1) AS pct_on_sale,
            SUM(on_sale_count) AS total_on_sale,
            ROUND(AVG(NULLIF(avg_discount_pct, 0)), 1) AS avg_discount_pct
        FROM mart_price_promo_trends
        WHERE {' AND '.join(clauses)}
        GROUP BY snapshot_date
        ORDER BY snapshot_date ASC
        """,
        params,
    )

    promo_clauses = ["event_type IN ('sale_started', 'sale_ended', 'price_change')", "event_date >= ?"]
    promo_params: list[Any] = [cutoff_date]
    if competitor_id and competitor_id != "all":
        promo_clauses.append("competitor_id = ?")
        promo_params.append(competitor_id)

    promo_events = db.fetch_all(
        f"""
        SELECT id, competitor_id, competitor_name, event_type, severity, title, summary, old_value, new_value, occurred_at
        FROM stg_events
        WHERE {' AND '.join(promo_clauses)}
        ORDER BY occurred_at DESC
        LIMIT 80
        """,
        promo_params,
    )

    return {
        "days": days,
        "global_daily": _serialize_rows(global_daily),
        "per_store": _serialize_rows(per_store),
        "promo_events": _serialize_rows(promo_events),
    }


@api_router.get("/analytics/price-promo/export.csv")
def export_price_promo_csv(
    days: int = Query(default=90, ge=7, le=365),
    competitor_id: str = Query(default="all"),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    max_row = db.fetch_one("SELECT COALESCE(MAX(snapshot_date), CURRENT_DATE) AS max_d FROM mart_price_promo_trends")
    max_d = max_row["max_d"] if max_row and max_row.get("max_d") else datetime.now(timezone.utc).date()
    cutoff_date = max_d - timedelta(days=days)

    clauses = ["snapshot_date >= ?"]
    params: list[Any] = [cutoff_date]
    if competitor_id and competitor_id != "all":
        clauses.append("competitor_id = ?")
        params.append(competitor_id)

    rows = db.fetch_all(
        f"""
        SELECT CAST(snapshot_date AS VARCHAR) AS date, competitor_name, competitor_domain,
               avg_price, median_price, product_count, on_sale_count, pct_on_sale, avg_discount_pct
        FROM mart_price_promo_trends
        WHERE {' AND '.join(clauses)}
        ORDER BY snapshot_date DESC, competitor_name ASC
        """,
        params,
    )
    cols = [
        "date",
        "competitor_name",
        "competitor_domain",
        "avg_price",
        "median_price",
        "product_count",
        "on_sale_count",
        "pct_on_sale",
        "avg_discount_pct",
    ]
    return _csv_response(rows, "open-store-spy-price-promo-trends.csv", columns=cols)


@api_router.get("/analytics/tech-leaderboard")
def analytics_tech_leaderboard(
    category: str = Query(default="all"),
    search: str = Query(default=""),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: list[Any] = []
    if category and category != "all":
        clauses.append("category = ?")
        params.append(category)
    if search.strip():
        clauses.append("(LOWER(app_name) LIKE ? OR LOWER(store_names) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    items = db.fetch_all(f"SELECT * FROM mart_tech_leaderboard {where}", params)
    categories = [r["category"] for r in db.fetch_all("SELECT DISTINCT category FROM mart_tech_leaderboard ORDER BY category")]
    recent_swaps = db.fetch_all(
        """
        SELECT id, competitor_id, competitor_name, event_type, title, summary, occurred_at
        FROM stg_events
        WHERE event_type IN ('app_installed', 'app_removed')
        ORDER BY occurred_at DESC
        LIMIT 20
        """
    )
    return {
        "items": _serialize_rows(items),
        "categories": categories,
        "recent_swaps": _serialize_rows(recent_swaps),
    }


@api_router.get("/analytics/tech-leaderboard/export.csv")
def export_tech_leaderboard_csv(
    category: str = Query(default="all"),
    search: str = Query(default=""),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    clauses: list[str] = []
    params: list[Any] = []
    if category and category != "all":
        clauses.append("category = ?")
        params.append(category)
    if search.strip():
        clauses.append("(LOWER(app_name) LIKE ? OR LOWER(store_names) LIKE ?)")
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = db.fetch_all(f"SELECT * FROM mart_tech_leaderboard {where}", params)
    cols = ["app_name", "category", "store_count", "adoption_pct", "store_names", "avg_confidence"]
    return _csv_response(rows, "open-store-spy-tech-leaderboard.csv", columns=cols)


@api_router.get("/analytics/email-calendar")
def analytics_email_calendar(db: Database = Depends(get_db)) -> dict[str, Any]:
    rows = db.fetch_all(
        """
        SELECT CAST(send_date AS VARCHAR) AS date, competitor_id, competitor_name,
               emails_sent, max_offer_pct, subjects, discount_codes
        FROM mart_email_calendar
        ORDER BY send_date DESC
        """
    )
    return {"items": _serialize_rows(rows), "total": len(rows)}


@api_router.get("/analytics/email-calendar/export.csv")
def export_email_calendar_csv(db: Database = Depends(get_db)) -> StreamingResponse:
    rows = db.fetch_all(
        """
        SELECT CAST(send_date AS VARCHAR) AS date, competitor_name, competitor_domain,
               emails_sent, max_offer_pct, discount_codes, subjects
        FROM mart_email_calendar
        ORDER BY send_date DESC
        """
    )
    cols = ["date", "competitor_name", "competitor_domain", "emails_sent", "max_offer_pct", "discount_codes", "subjects"]
    return _csv_response(rows, "open-store-spy-email-calendar.csv", columns=cols)


# ---------- Alerts & Weekly Digest ----------


@api_router.get("/alerts")
def list_alerts(db: Database = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    rules = db.fetch_all("SELECT * FROM alert_rules ORDER BY created_at DESC")
    digest = build_weekly_digest(db)
    return {
        "rules": _serialize_rows(rules),
        "channels_configured": {
            "slack": bool(settings.slack_webhook_url.strip()),
            "email": bool(settings.resend_api_key.strip() and settings.alert_email_to.strip()),
            "webhook": bool(settings.alert_webhook_url.strip()),
        },
        "digest_preview": {
            "window_days": digest["window_days"],
            "total_events": digest["total_events"],
            "by_type": _serialize_rows(digest["by_type"]),
            "highlights": _serialize_rows(digest["highlights"]),
        },
        "inbound_webhook_url": f"http://localhost:{settings.port}/webhooks/change",
    }


@api_router.post("/alerts")
def create_alert_rule(payload: CreateAlertRuleRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    clean_name, clean_channel, event_types_str = _validate_alert_fields(
        name=payload.name,
        channel=payload.channel,
        event_types=payload.event_types,
    )
    rule_id = f"rule-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)
    db.execute(
        "INSERT INTO alert_rules (id, name, event_types, channel, enabled, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        [rule_id, clean_name, event_types_str, clean_channel, payload.enabled, now],
    )
    row = db.fetch_one("SELECT * FROM alert_rules WHERE id = ?", [rule_id])
    return {"rule": _serialize_rows([row])[0] if row else {"id": rule_id}}


@api_router.patch("/alerts/{rule_id}")
def update_alert_rule(rule_id: str, payload: UpdateAlertRuleRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT * FROM alert_rules WHERE id = ?", [rule_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    clean_name, clean_channel, clean_types = _validate_alert_fields(
        name=payload.name,
        channel=payload.channel,
        event_types=payload.event_types,
    )
    new_name = clean_name if clean_name is not None else existing["name"]
    new_types = clean_types if clean_types is not None else existing["event_types"]
    new_channel = clean_channel if clean_channel is not None else existing["channel"]
    new_enabled = payload.enabled if payload.enabled is not None else existing["enabled"]

    db.execute(
        "UPDATE alert_rules SET name = ?, event_types = ?, channel = ?, enabled = ? WHERE id = ?",
        [new_name, new_types, new_channel, new_enabled, rule_id],
    )
    row = db.fetch_one("SELECT * FROM alert_rules WHERE id = ?", [rule_id])
    return {"rule": _serialize_rows([row])[0] if row else {"id": rule_id}}


@api_router.delete("/alerts/{rule_id}")
def delete_alert_rule(rule_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT id FROM alert_rules WHERE id = ?", [rule_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    db.execute("DELETE FROM alert_rules WHERE id = ?", [rule_id])
    return {"deleted": True, "id": rule_id}


@api_router.post("/alerts/poll-mailpit")
async def trigger_mailpit_poll(db: Database = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    configured = bool(settings.mailpit_url.strip())
    if not configured:
        return {
            "ingested": 0,
            "configured": False,
            "message": "Mailpit is not configured yet. Add MAILPIT_URL in Settings & Connect to poll competitor newsletters.",
        }
    ingested = await poll_mailpit_inbox(db)
    if ingested:
        run_sql_models(db)
    return {
        "ingested": ingested,
        "configured": True,
        "message": f"Polled Mailpit inbox — ingested {ingested} new newsletter(s).",
    }


# ---------- Settings & Connect ----------


@api_router.get("/settings")
def get_settings_status(db: Database = Depends(get_db)) -> dict[str, Any]:
    env_map = read_env_map()
    settings = get_settings()
    integrations: list[dict[str, Any]] = []

    for spec in INTEGRATION_SPECS:
        keys_out = []
        configured_any = False
        for key_spec in spec["keys"]:
            raw_val = env_map.get(key_spec["env"], "")
            is_set = bool(raw_val.strip())
            if is_set:
                configured_any = True
            keys_out.append(
                {
                    "env": key_spec["env"],
                    "label": key_spec["label"],
                    "secret": key_spec["secret"],
                    "placeholder": key_spec["placeholder"],
                    "is_set": is_set,
                    "masked_value": mask_value(raw_val, key_spec["secret"]),
                }
            )
        integrations.append(
            {
                "id": spec["id"],
                "name": spec["name"],
                "category": spec["category"],
                "description": spec["description"],
                "docs_url": spec["docs_url"],
                "how_to_get": spec["how_to_get"],
                "configured": configured_any,
                "keys": keys_out,
            }
        )

    try:
        cron_hour = int(env_map.get("SCAN_CRON_HOUR") or settings.scan_cron_hour)
    except (TypeError, ValueError):
        cron_hour = settings.scan_cron_hour

    return {
        "mode": "demo" if db.is_demo_mode() else "live",
        "app_mode": env_map.get("APP_MODE", settings.app_mode) or "auto",
        "scan_cron_hour": cron_hour,
        "database_path": settings.database_path,
        "integrations": integrations,
    }


@api_router.post("/settings")
def save_settings(payload: SaveSettingsRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    try:
        updated = write_env_updates(payload.values)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "saved": True,
        "updated_keys": updated,
        "mode": "demo" if db.is_demo_mode() else "live",
    }


@api_router.post("/demo/reset")
def reset_demo(db: Database = Depends(get_db)) -> dict[str, Any]:
    stats = seed_demo_data(db, reset=True)
    return {"reset": True, "stats": stats}


# ---------- Meta Ad Library, Velocity & Swipe Boards ----------


def _format_meta_ad_rows(db: Database, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Serialize Meta ad rows and attach saved swipe board IDs."""
    serialized = _serialize_rows(rows)
    if not serialized:
        return []
    board_links = db.fetch_all("SELECT ad_id, board_id, note FROM swipe_board_ads")
    by_ad: dict[str, list[str]] = {}
    for link in board_links:
        by_ad.setdefault(str(link["ad_id"]), []).append(str(link["board_id"]))

    for row in serialized:
        raw_platforms = row.get("publisher_platforms")
        if isinstance(raw_platforms, str):
            try:
                row["publisher_platforms"] = json.loads(raw_platforms)
            except Exception:
                row["publisher_platforms"] = ["facebook", "instagram"]
        row["board_ids"] = by_ad.get(str(row["id"]), [])
    return serialized


def _query_meta_ads(
    db: Database,
    competitor_id: str = "all",
    tier: str = "all",
    display_format: str = "all",
    status: str = "active",
    search: str = "",
    sort: str = "days_desc",
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if competitor_id and competitor_id != "all":
        clauses.append("a.competitor_id = ?")
        params.append(competitor_id)
    if tier and tier != "all":
        if tier == "winners_plus":
            clauses.append("a.winner_tier IN ('winner', 'gold', 'evergreen')")
        else:
            clauses.append("a.winner_tier = ?")
            params.append(tier)
    if display_format and display_format != "all":
        clauses.append("UPPER(a.display_format) = ?")
        params.append(display_format.upper())
    if status == "active":
        clauses.append("a.is_active = TRUE")
    elif status == "inactive":
        clauses.append("a.is_active = FALSE")
    if search.strip():
        like = f"%{search.strip().lower()}%"
        clauses.append(
            "(LOWER(a.headline) LIKE ? OR LOWER(a.body) LIKE ? OR LOWER(c.name) LIKE ? OR LOWER(a.cta_text) LIKE ?)"
        )
        params.extend([like, like, like, like])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_map = {
        "days_desc": "a.days_running DESC, a.start_date ASC",
        "newest": "a.start_date DESC",
        "oldest": "a.start_date ASC",
    }
    order_sql = order_map.get(sort, "a.days_running DESC, a.start_date ASC")

    rows = db.fetch_all(
        f"""
        SELECT
            a.*,
            c.name AS competitor_name,
            c.domain AS competitor_domain,
            c.category AS competitor_category
        FROM meta_ads a
        JOIN competitors c ON c.id = a.competitor_id
        {where_sql}
        ORDER BY {order_sql}
        LIMIT 300
        """,
        params,
    )
    return _format_meta_ad_rows(db, rows)


@api_router.get("/competitors/{competitor_id}/ads")
def get_competitor_ads(
    competitor_id: str,
    tier: str = Query(default="all"),
    format: str = Query(default="all"),
    status: str = Query(default="all"),
    search: str = Query(default=""),
    sort: str = Query(default="days_desc"),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id, name, meta_page_id, meta_country FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")
    items = _query_meta_ads(
        db,
        competitor_id=competitor_id,
        tier=tier,
        display_format=format,
        status=status,
        search=search,
        sort=sort,
    )
    summary = db.fetch_one(
        """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE is_active) AS active,
            COUNT(*) FILTER (WHERE is_active AND winner_tier IN ('winner', 'gold', 'evergreen')) AS winners,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'gold') AS gold,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'evergreen') AS evergreen
        FROM meta_ads
        WHERE competitor_id = ?
        """,
        [competitor_id],
    ) or {}
    return {
        "items": items,
        "total": len(items),
        "summary": {
            "total": int(summary.get("total") or 0),
            "active": int(summary.get("active") or 0),
            "winners": int(summary.get("winners") or 0),
            "gold": int(summary.get("gold") or 0),
            "evergreen": int(summary.get("evergreen") or 0),
        },
        "meta_page_id": comp.get("meta_page_id") or "",
        "meta_country": comp.get("meta_country") or "US",
    }


@api_router.post("/competitors/{competitor_id}/ads/sync")
async def sync_competitor_ads(competitor_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return await sync_competitor_meta_ads(db, competitor_id)


@api_router.get("/competitors/{competitor_id}/ad-velocity")
def get_competitor_ad_velocity(
    competitor_id: str,
    days: int = Query(default=90, ge=7, le=365),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    comp = db.fetch_one("SELECT id, name FROM competitors WHERE id = ?", [competitor_id])
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")
    rows = db.fetch_all(
        """
        SELECT
            CAST(snapshot_date AS VARCHAR) AS date,
            active_ad_count,
            new_ads_count,
            stopped_ads_count,
            winner_count,
            gold_count,
            evergreen_count
        FROM mart_ad_velocity
        WHERE competitor_id = ?
          AND snapshot_date >= (
              SELECT COALESCE(MAX(snapshot_date), CURRENT_DATE) - CAST(? AS INTEGER)
              FROM mart_ad_velocity
              WHERE competitor_id = ?
          )
        ORDER BY snapshot_date ASC
        """,
        [competitor_id, days, competitor_id],
    )
    return {"items": _serialize_rows(rows), "days": days}


@api_router.get("/ads")
def list_all_ads(
    competitor_id: str = Query(default="all"),
    tier: str = Query(default="all"),
    format: str = Query(default="all"),
    status: str = Query(default="active"),
    search: str = Query(default=""),
    sort: str = Query(default="days_desc"),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    items = _query_meta_ads(
        db,
        competitor_id=competitor_id,
        tier=tier,
        display_format=format,
        status=status,
        search=search,
        sort=sort,
    )
    counts = db.fetch_one(
        """
        SELECT
            COUNT(*) FILTER (WHERE is_active) AS active,
            COUNT(*) FILTER (WHERE is_active AND winner_tier IN ('winner', 'gold', 'evergreen')) AS winners,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'gold') AS gold,
            COUNT(*) FILTER (WHERE is_active AND winner_tier = 'evergreen') AS evergreen
        FROM meta_ads
        """
    ) or {}
    return {
        "items": items,
        "total": len(items),
        "summary": {
            "active": int(counts.get("active") or 0),
            "winners": int(counts.get("winners") or 0),
            "gold": int(counts.get("gold") or 0),
            "evergreen": int(counts.get("evergreen") or 0),
        },
    }


@api_router.get("/ads/export.csv")
def export_ads_csv(
    competitor_id: str = Query(default="all"),
    tier: str = Query(default="all"),
    format: str = Query(default="all"),
    status: str = Query(default="active"),
    search: str = Query(default=""),
    db: Database = Depends(get_db),
) -> StreamingResponse:
    items = _query_meta_ads(
        db,
        competitor_id=competitor_id,
        tier=tier,
        display_format=format,
        status=status,
        search=search,
    )
    cols = [
        "competitor_name",
        "competitor_domain",
        "ad_archive_id",
        "is_active",
        "display_format",
        "winner_tier",
        "days_running",
        "headline",
        "body",
        "cta_text",
        "landing_url",
        "start_date",
    ]
    return _csv_response(items, "open-store-spy-meta-ads.csv", columns=cols)


@api_router.get("/boards")
def list_boards(db: Database = Depends(get_db)) -> dict[str, Any]:
    boards = _serialize_rows(db.fetch_all("SELECT * FROM swipe_boards ORDER BY created_at DESC"))
    links = db.fetch_all(
        """
        SELECT
            sba.board_id,
            sba.note,
            sba.added_at,
            a.*,
            c.name AS competitor_name,
            c.domain AS competitor_domain,
            c.category AS competitor_category
        FROM swipe_board_ads sba
        JOIN meta_ads a ON a.id = sba.ad_id
        JOIN competitors c ON c.id = a.competitor_id
        ORDER BY sba.added_at DESC
        """
    )
    formatted_links = _format_meta_ad_rows(db, links)
    by_board: dict[str, list[dict[str, Any]]] = {}
    for row in formatted_links:
        by_board.setdefault(str(row["board_id"]), []).append(row)

    for b in boards:
        ads_for_board = by_board.get(str(b["id"]), [])
        b["ads"] = ads_for_board
        b["ad_count"] = len(ads_for_board)
        b["ad_ids"] = [a["id"] for a in ads_for_board]
    return {"items": boards, "total": len(boards)}


@api_router.post("/boards")
def create_board(payload: CreateBoardRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    board_id = f"board-{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc)
    db.execute(
        "INSERT INTO swipe_boards (id, name, description, created_at) VALUES (?, ?, ?, ?)",
        [board_id, payload.name.strip(), payload.description.strip(), now],
    )
    row = db.fetch_one("SELECT * FROM swipe_boards WHERE id = ?", [board_id])
    item = _serialize_rows([row])[0] if row else {"id": board_id}
    item["ads"] = []
    item["ad_count"] = 0
    item["ad_ids"] = []
    return {"item": item}


@api_router.patch("/boards/{board_id}")
def update_board(board_id: str, payload: UpdateBoardRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT * FROM swipe_boards WHERE id = ?", [board_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Swipe board not found")
    new_name = payload.name.strip() if payload.name is not None and payload.name.strip() else existing["name"]
    new_desc = payload.description.strip() if payload.description is not None else existing["description"]
    db.execute("UPDATE swipe_boards SET name = ?, description = ? WHERE id = ?", [new_name, new_desc, board_id])
    row = db.fetch_one("SELECT * FROM swipe_boards WHERE id = ?", [board_id])
    return {"item": _serialize_rows([row])[0] if row else {"id": board_id}}


@api_router.delete("/boards/{board_id}")
def delete_board(board_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    existing = db.fetch_one("SELECT id FROM swipe_boards WHERE id = ?", [board_id])
    if not existing:
        raise HTTPException(status_code=404, detail="Swipe board not found")
    db.execute("DELETE FROM swipe_board_ads WHERE board_id = ?", [board_id])
    db.execute("DELETE FROM swipe_boards WHERE id = ?", [board_id])
    return {"deleted": True, "id": board_id}


@api_router.post("/boards/{board_id}/ads")
def save_ad_to_board(board_id: str, payload: SaveBoardAdRequest, db: Database = Depends(get_db)) -> dict[str, Any]:
    board = db.fetch_one("SELECT id FROM swipe_boards WHERE id = ?", [board_id])
    if not board:
        raise HTTPException(status_code=404, detail="Swipe board not found")
    ad = db.fetch_one("SELECT id FROM meta_ads WHERE id = ?", [payload.ad_id])
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    now = datetime.now(timezone.utc)
    existing = db.fetch_one(
        "SELECT 1 FROM swipe_board_ads WHERE board_id = ? AND ad_id = ?",
        [board_id, payload.ad_id],
    )
    if existing:
        db.execute(
            "UPDATE swipe_board_ads SET note = ?, added_at = ? WHERE board_id = ? AND ad_id = ?",
            [payload.note.strip(), now, board_id, payload.ad_id],
        )
        return {"saved": True, "action": "updated", "board_id": board_id, "ad_id": payload.ad_id}
    db.execute(
        "INSERT INTO swipe_board_ads (board_id, ad_id, note, added_at) VALUES (?, ?, ?, ?)",
        [board_id, payload.ad_id, payload.note.strip(), now],
    )
    return {"saved": True, "action": "added", "board_id": board_id, "ad_id": payload.ad_id}


@api_router.delete("/boards/{board_id}/ads/{ad_id}")
def remove_ad_from_board(board_id: str, ad_id: str, db: Database = Depends(get_db)) -> dict[str, Any]:
    db.execute("DELETE FROM swipe_board_ads WHERE board_id = ? AND ad_id = ?", [board_id, ad_id])
    return {"removed": True, "board_id": board_id, "ad_id": ad_id}


# ---------- Inbound Webhook (changedetection.io) ----------


@webhook_router.post("/webhooks/change")
async def receive_change_webhook(
    payload: ChangeWebhookPayload,
    x_webhook_secret: str = Header(default=""),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Receive page change notifications from external changedetection.io watches."""
    settings = get_settings()
    if settings.webhook_secret.strip() and x_webhook_secret.strip() != settings.webhook_secret.strip():
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    watch_url = (payload.watch_url or payload.url or "").strip()
    domain = payload.domain.strip().lower()
    if domain.startswith("www."):
        domain = domain[4:]
    if not domain and watch_url:
        try:
            parsed = urlparse(watch_url if watch_url.startswith(("http://", "https://")) else f"https://{watch_url}")
            hostname = (parsed.hostname or "").lower().strip()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid watch_url: {watch_url}") from exc
        domain = hostname[4:] if hostname.startswith("www.") else hostname

    if not domain:
        raise HTTPException(status_code=400, detail="Either 'domain' or 'watch_url' is required")

    comp = db.fetch_one("SELECT * FROM competitors WHERE domain = ?", [domain])
    if not comp:
        raise HTTPException(status_code=404, detail=f"No watched competitor matches domain '{domain}'")

    now = datetime.now(timezone.utc)
    clean_text = (payload.current_snapshot or payload.diff or "Page updated via webhook").strip()
    c_hash = compute_content_hash(clean_text)

    prev_page = db.fetch_one(
        "SELECT * FROM page_snapshots WHERE competitor_id = ? ORDER BY scanned_at DESC LIMIT 1",
        [comp["id"]],
    )
    snap_dict = {
        "id": str(uuid.uuid4()),
        "competitor_id": comp["id"],
        "page_type": "offer",
        "url": watch_url or comp["store_url"],
        "scanned_at": now,
        "content_hash": c_hash,
        "title": payload.watch_title or comp["name"],
        "hero_text": clean_text.splitlines()[0][:180] if clean_text else "",
        "promo_banner": clean_text.splitlines()[0][:180] if clean_text else "",
        "clean_text": clean_text,
    }
    db.execute(
        """
        INSERT INTO page_snapshots
            (id, competitor_id, page_type, url, scanned_at, content_hash, title, hero_text, promo_banner, clean_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            snap_dict["id"],
            comp["id"],
            snap_dict["page_type"],
            snap_dict["url"],
            now,
            c_hash,
            snap_dict["title"],
            snap_dict["hero_text"],
            snap_dict["promo_banner"],
            clean_text,
        ],
    )

    events = diff_page_snapshots(comp["id"], prev_page, snap_dict, now)
    if not events:
        events = [
            {
                "id": str(uuid.uuid4()),
                "competitor_id": comp["id"],
                "event_type": "page_changed",
                "severity": "high",
                "title": f"Webhook change detected on {payload.watch_title or comp['domain']}",
                "summary": (payload.diff or clean_text)[:180],
                "entity_id": snap_dict["url"],
                "old_value": "",
                "new_value": snap_dict["hero_text"],
                "diff_text": payload.diff or "",
                "metadata_json": json.dumps({"source": "changedetection.io"}),
                "occurred_at": now,
            }
        ]

    for ev in events:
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

    await dispatch_change_alerts(db, events, comp["name"])
    return {"received": True, "competitor_id": comp["id"], "events_created": len(events)}
