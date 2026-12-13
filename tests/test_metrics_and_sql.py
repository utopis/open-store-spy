"""Unit tests for metric calculations, change diff engine, tech detector, and SQL models."""

from __future__ import annotations

from datetime import datetime, timezone

from app.collectors.change_engine import (
    compute_bestseller_score,
    diff_catalog_snapshots,
    diff_page_snapshots,
    diff_tech_snapshots,
)
from app.collectors.mailpit_poller import parse_email_offer
from app.collectors.page_watcher import build_side_by_side_diff, compute_content_hash, extract_page_copy
from app.collectors.shopify_catalog import parse_shopify_product
from app.collectors.tech_detector import detect_tech_from_response
from app.sql_runner import run_sql_models


def test_bestseller_heuristic_monotonicity():
    top_sku = compute_bestseller_score(bestseller_rank=1, review_count=400, restock_count=5, available=True)
    mid_sku = compute_bestseller_score(bestseller_rank=12, review_count=45, restock_count=1, available=True)
    low_sku = compute_bestseller_score(bestseller_rank=None, review_count=0, restock_count=0, available=False)

    assert 80.0 <= top_sku <= 100.0
    assert top_sku > mid_sku > low_sku
    assert low_sku >= 0.0


def test_catalog_diff_detects_launch_remove_price_and_sales():
    now = datetime.now(timezone.utc)
    prev = [
        {"external_id": "1", "handle": "chain", "title": "Gold Chain", "price": 100.0, "compare_at_price": None},
        {"external_id": "2", "handle": "ring", "title": "Signet Ring", "price": 80.0, "compare_at_price": 100.0},
        {"external_id": "3", "handle": "cuff", "title": "Old Cuff", "price": 60.0, "compare_at_price": None},
        {"external_id": "4", "handle": "studs", "title": "Pearl Studs", "price": 50.0, "compare_at_price": None},
    ]
    curr = [
        {"external_id": "1", "handle": "chain", "title": "Gold Chain", "price": 80.0, "compare_at_price": 100.0},
        {"external_id": "2", "handle": "ring", "title": "Signet Ring", "price": 100.0, "compare_at_price": None},
        {"external_id": "4", "handle": "studs", "title": "Pearl Studs", "price": 62.0, "compare_at_price": None},
        {"external_id": "5", "handle": "locket", "title": "New Locket", "price": 120.0, "compare_at_price": None},
    ]

    events = diff_catalog_snapshots("comp-test", prev, curr, now)
    types = {e["event_type"] for e in events}
    assert types == {"sale_started", "sale_ended", "price_change", "product_launched", "product_removed"}


def test_tech_fingerprinter_and_tech_diff():
    sample_html = """
    <html>
      <head>
        <script src="https://static.klaviyo.com/onsite/js/klaviyo.js"></script>
        <script src="https://cdn-static.okendo.io/reviews-widget-plus/js/okendo-reviews.js"></script>
        <script src="https://cdn.intelligems.io/abc.js"></script>
        <script src="https://connect.facebook.net/en_US/fbevents.js"></script>
      </head>
      <body><div class="rebuy-widget" data-rebuy-id="123"></div><script>TriplePixel('init')</script></body>
    </html>
    """
    detected = detect_tech_from_response(sample_html, headers={"x-shopid": "99999"})
    names = {t.name for t in detected}
    assert {"Klaviyo", "Okendo", "Intelligems", "Meta Pixel", "Rebuy", "Triple Whale", "Shopify"}.issubset(names)

    now = datetime.now(timezone.utc)
    tech_events = diff_tech_snapshots(
        "comp-test",
        previous_apps=[{"name": "Klaviyo", "category": "Email & SMS"}, {"name": "Loox", "category": "Reviews & UGC"}],
        current_apps=[{"name": "Klaviyo", "category": "Email & SMS"}, {"name": "Okendo", "category": "Reviews & UGC"}],
        occurred_at=now,
    )
    ev_types = {(e["event_type"], e["entity_id"]) for e in tech_events}
    assert ("app_installed", "Okendo") in ev_types
    assert ("app_removed", "Loox") in ev_types


def test_page_snapshot_extractor_and_diff():
    html_v1 = """
    <html><head><title>Northline</title></head><body>
      <div class="announcement-bar">FREE SHIPPING OVER $100</div>
      <h1>Everyday Gold Jewelry</h1>
      <p>Waterproof 18k vermeil staples.</p>
    </body></html>
    """
    html_v2 = """
    <html><head><title>Northline</title></head><body>
      <div class="announcement-bar">FLASH SALE: 25% OFF SITEWIDE</div>
      <h1>Archive Sale Starts Now</h1>
      <p>Waterproof 18k vermeil staples.</p>
    </body></html>
    """
    _, hero1, banner1, text1 = extract_page_copy(html_v1)
    _, hero2, banner2, text2 = extract_page_copy(html_v2)

    assert "FREE SHIPPING" in banner1
    assert "25% OFF" in banner2
    assert hero1 != hero2

    rows = build_side_by_side_diff(text1, text2)
    assert any(r["type"] in ("changed", "added", "removed") for r in rows)

    events = diff_page_snapshots(
        "comp-test",
        {"content_hash": compute_content_hash(text1), "clean_text": text1, "promo_banner": banner1, "hero_text": hero1},
        {
            "page_type": "homepage",
            "url": "https://aurelia.example/",
            "content_hash": compute_content_hash(text2),
            "clean_text": text2,
            "promo_banner": banner2,
            "hero_text": hero2,
        },
        datetime.now(timezone.utc),
    )
    assert len(events) == 1
    assert events[0]["event_type"] == "page_changed"
    assert "FLASH SALE" in events[0]["diff_text"]


def test_email_parser_and_shopify_product_parser():
    pct, code, links = parse_email_offer(
        "VIP Flash Sale: 25% off everything!",
        "Use CODE: GLOW25 before midnight at https://velour-botanicals.example/collections/all",
    )
    assert pct == 25.0
    assert code == "GLOW25"
    assert links == ["https://velour-botanicals.example/collections/all"]

    parsed = parse_shopify_product(
        {
            "id": 12345,
            "handle": "ceramide-cream",
            "title": "Ceramide Cream",
            "product_type": "Moisturizers",
            "vendor": "Velour",
            "tags": ["bestseller", "barrier"],
            "variants": [
                {"price": "44.00", "compare_at_price": "55.00", "available": True},
                {"price": "48.00", "compare_at_price": "60.00", "available": False},
            ],
            "images": [{"src": "https://cdn.example/img1.jpg"}],
        },
        base_url="https://velour.example",
        rank_map={"ceramide-cream": 2},
    )
    assert parsed.price == 44.0
    assert parsed.compare_at_price == 60.0
    assert parsed.bestseller_rank == 2
    assert parsed.available is True


def test_sql_models_execute_and_produce_valid_marts(seeded_db):
    executed = run_sql_models(seeded_db)
    assert len(executed) == 7
    assert executed[0].startswith("01_")
    assert executed[-1].startswith("07_")

    comp_rows = seeded_db.fetch_all("SELECT * FROM stg_competitors")
    assert len(comp_rows) == 15
    assert all(r["product_count"] > 0 and r["avg_price"] > 0 for r in comp_rows)

    bs_rows = seeded_db.fetch_all("SELECT * FROM mart_bestsellers ORDER BY bestseller_score DESC LIMIT 5")
    assert len(bs_rows) == 5
    assert bs_rows[0]["bestseller_score"] > 50

    tech_rows = seeded_db.fetch_all("SELECT * FROM mart_tech_leaderboard")
    assert len(tech_rows) >= 15
    assert tech_rows[0]["adoption_pct"] == 100.0

    promo_rows = seeded_db.fetch_all("SELECT * FROM mart_price_promo_trends")
    assert len(promo_rows) >= 500
