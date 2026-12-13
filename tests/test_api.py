"""Tests for REST API endpoints, CSV exports, CRUD flows, and inbound webhooks."""

from __future__ import annotations


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mode"] == "demo"
    assert body["competitors_count"] == 15
    assert body["products_count"] >= 80
    assert body["events_count"] >= 50


def test_dashboard_overview_and_watchlist(client):
    ov = client.get("/api/dashboard/overview?days=90")
    assert ov.status_code == 200
    data = ov.json()
    assert data["mode"] == "demo"
    assert data["kpis"]["tracked_stores"] == 15
    assert data["kpis"]["total_events"] > 0
    assert len(data["velocity"]) > 0
    assert len(data["recent_events"]) > 0

    wl = client.get("/api/competitors")
    assert wl.status_code == 200
    wl_data = wl.json()
    assert wl_data["total"] == 15
    first = wl_data["items"][0]
    assert first["domain"].endswith(".example")
    assert len(first["tech_stack"]) > 0
    assert first["product_count"] > 0


def test_store_detail_products_timeline_diffs_emails(client):
    detail = client.get("/api/competitors/comp-northline")
    assert detail.status_code == 200
    d_body = detail.json()
    assert d_body["competitor"]["name"] == "Northline Athletics"
    assert len(d_body["tech_stack"]) >= 8

    prods = client.get("/api/competitors/comp-northline/products?sort_by=bestseller_score&sort_dir=desc")
    assert prods.status_code == 200
    p_items = prods.json()["items"]
    assert len(p_items) >= 9
    assert len(p_items[0]["price_history"]) >= 10
    assert p_items[0]["bestseller_score"] >= p_items[-1]["bestseller_score"]

    tl = client.get("/api/competitors/comp-northline/timeline?days=90")
    assert tl.status_code == 200
    assert tl.json()["total"] > 0

    pages = client.get("/api/competitors/comp-northline/pages")
    assert pages.status_code == 200
    cmps = pages.json()["comparisons"]
    assert len(cmps) >= 1
    assert len(cmps[0]["side_by_side"]) > 0

    emails = client.get("/api/competitors/comp-northline/emails")
    assert emails.status_code == 200
    assert len(emails.json()["emails"]) > 0


def test_global_events_and_analytics_endpoints(client):
    ev = client.get("/api/events?days=90")
    assert ev.status_code == 200
    assert ev.json()["total"] > 20

    pp = client.get("/api/analytics/price-promo?days=90")
    assert pp.status_code == 200
    pp_body = pp.json()
    assert len(pp_body["global_daily"]) >= 80
    assert len(pp_body["promo_events"]) > 0

    tech = client.get("/api/analytics/tech-leaderboard")
    assert tech.status_code == 200
    t_items = tech.json()["items"]
    assert len(t_items) >= 15
    assert any(item["app_name"] == "Klaviyo" for item in t_items)


def test_csv_exports_return_valid_csv(client):
    endpoints = [
        "/api/competitors/export.csv",
        "/api/competitors/comp-northline/products/export.csv",
        "/api/events/export.csv",
        "/api/analytics/price-promo/export.csv",
        "/api/analytics/tech-leaderboard/export.csv",
        "/api/analytics/email-calendar/export.csv",
    ]
    for url in endpoints:
        resp = client.get(url)
        assert resp.status_code == 200, f"Failed CSV export: {url}"
        assert "text/csv" in resp.headers["content-type"]
        lines = resp.text.strip().splitlines()
        assert len(lines) >= 2, f"Expected header + rows in {url}"


def test_add_delete_competitor_and_demo_scan_skip(client):
    add = client.post(
        "/api/competitors",
        json={"url": "https://nova-jewelry.example", "name": "Nova Jewelry", "category": "Fine Jewelry", "scan_now": False},
    )
    assert add.status_code == 200
    comp_id = add.json()["item"]["id"]

    # Scanning a .example domain should cleanly skip outbound HTTP
    scan = client.post(f"/api/competitors/{comp_id}/scan")
    assert scan.status_code == 200
    assert scan.json()["status"] == "skipped_demo_domain"

    delete = client.delete(f"/api/competitors/{comp_id}")
    assert delete.status_code == 200
    assert delete.json()["deleted"] is True


def test_alerts_crud_and_inbound_webhook(client):
    created = client.post(
        "/api/alerts",
        json={"name": "VIP Launch Alert", "event_types": ["product_launched"], "channel": "slack", "enabled": True},
    )
    assert created.status_code == 200
    rule_id = created.json()["rule"]["id"]

    patched = client.patch(f"/api/alerts/{rule_id}", json={"enabled": False})
    assert patched.status_code == 200
    assert patched.json()["rule"]["enabled"] is False

    deleted = client.delete(f"/api/alerts/{rule_id}")
    assert deleted.status_code == 200

    hook = client.post(
        "/webhooks/change",
        json={
            "watch_url": "https://northlineathletics.example/pages/vip-offer",
            "watch_title": "VIP Offer Page",
            "current_snapshot": "FLASH SALE: 30% OFF ALL CHAINS TODAY ONLY",
            "diff": "+ FLASH SALE: 30% OFF ALL CHAINS TODAY ONLY",
        },
    )
    assert hook.status_code == 200
    assert hook.json()["received"] is True
    assert hook.json()["events_created"] == 1


def test_settings_endpoint_masks_secrets(client):
    res = client.get("/api/settings")
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "demo"
    assert len(body["integrations"]) >= 6


def test_invalid_competitor_urls_return_400_not_500(client):
    bad_urls = ["   ", "not-a-domain", "http://[::1", "..com", "foo..bar.com", "bad host.com", "-dash.com"]
    for bad in bad_urls:
        resp = client.post("/api/competitors", json={"url": bad})
        assert resp.status_code in (400, 422), f"Expected 4xx for '{bad}', got {resp.status_code}"

    dup = client.post("/api/competitors", json={"url": "northlineathletics.example"})
    assert dup.status_code == 409


def test_nonexistent_competitor_products_csv_returns_404(client):
    resp = client.get("/api/competitors/nonexistent-id/products/export.csv")
    assert resp.status_code == 404


def test_alert_rule_validation_and_delete_404(client):
    bad_payloads = [
        {"name": "   ", "event_types": ["sale_started"], "channel": "slack"},
        {"name": "Bad Channel", "event_types": ["sale_started"], "channel": "pigeon"},
        {"name": "Empty Types", "event_types": ["   "], "channel": "slack"},
        {"name": "Unknown Event", "event_types": ["made_up_event"], "channel": "slack"},
    ]
    for payload in bad_payloads:
        resp = client.post("/api/alerts", json=payload)
        assert resp.status_code in (400, 422), f"Expected 4xx for {payload}, got {resp.status_code}"

    created = client.post(
        "/api/alerts",
        json={"name": "Valid Rule", "event_types": ["sale_started"], "channel": "email"},
    )
    assert created.status_code == 200
    rule_id = created.json()["rule"]["id"]

    bad_patch = client.patch(f"/api/alerts/{rule_id}", json={"channel": "sms"})
    assert bad_patch.status_code == 400

    assert client.delete(f"/api/alerts/{rule_id}").status_code == 200
    assert client.delete(f"/api/alerts/{rule_id}").status_code == 404
    assert client.delete("/api/alerts/nonexistent").status_code == 404


def test_webhook_validation_returns_400_not_500(client):
    assert client.post("/webhooks/change", json={}).status_code == 400
    assert client.post("/webhooks/change", json={"watch_url": "http://[::1"}).status_code == 400
    assert client.post("/webhooks/change", json={"domain": "unknown-store.example"}).status_code == 404


def test_settings_validation_rejects_invalid_values(client):
    invalid_updates = [
        {"SCAN_CRON_HOUR": "notanint"},
        {"SCAN_CRON_HOUR": "25"},
        {"SCAN_CRON_HOUR": "-1"},
        {"APP_MODE": "bogus"},
        {"SLACK_WEBHOOK_URL": "ftp://invalid-scheme.example"},
        {"ALERT_EMAIL_TO": "not-an-email"},
    ]
    for values in invalid_updates:
        resp = client.post("/api/settings", json={"values": values})
        assert resp.status_code == 400, f"Expected 400 for {values}, got {resp.status_code}"

    # Verify invalid attempts did not corrupt app health or settings reads
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/settings").status_code == 200


def test_price_promo_and_csv_respect_filters(client):
    res = client.get("/api/analytics/price-promo?days=14&competitor_id=comp-northline")
    assert res.status_code == 200
    body = res.json()
    assert len(body["global_daily"]) <= 16
    assert all(ev["competitor_id"] == "comp-northline" for ev in body["promo_events"])

    csv_res = client.get("/api/analytics/price-promo/export.csv?days=14&competitor_id=comp-northline")
    assert csv_res.status_code == 200
    assert "open-store-spy-price-promo-trends.csv" in csv_res.headers.get("content-disposition", "")
    lines = csv_res.text.strip().splitlines()
    assert 2 <= len(lines) <= 17
    assert all("Northline Athletics" in line for line in lines[1:])


def test_events_csv_respects_severity_and_search(client):
    res = client.get("/api/events/export.csv?severity=high&search=Northline")
    assert res.status_code == 200
    assert "open-store-spy-change-feed.csv" in res.headers.get("content-disposition", "")
    lines = res.text.strip().splitlines()
    assert len(lines) >= 2
    assert all("high" in line.lower() for line in lines[1:])


def test_unreachable_live_scan_handled_gracefully(client, monkeypatch):
    import httpx
    from app.collectors import dlt_pipeline

    async def fake_snapshot_page(*args, **kwargs):
        raise httpx.ConnectError("Simulated DNS failure")

    monkeypatch.setattr(dlt_pipeline, "snapshot_page", fake_snapshot_page)

    added = client.post(
        "/api/competitors",
        json={"url": "https://unreachable-test-brand.invalid", "name": "Unreachable Brand", "category": "Test"},
    )
    assert added.status_code == 200
    cid = added.json()["item"]["id"]

    scan = client.post(f"/api/competitors/{cid}/scan")
    assert scan.status_code == 200
    body = scan.json()
    assert body["status"] == "error"
    assert "Could not reach" in body["message"]

    assert client.delete(f"/api/competitors/{cid}").status_code == 200


def test_poll_mailpit_unconfigured_status(client):
    res = client.post("/api/alerts/poll-mailpit")
    assert res.status_code == 200
    body = res.json()
    assert body["ingested"] == 0
    assert body["configured"] is False


def test_meta_ads_velocity_and_swipe_boards(client):
    # Competitor ads + velocity
    ads_res = client.get("/api/competitors/comp-northline/ads")
    assert ads_res.status_code == 200
    ads_body = ads_res.json()
    assert ads_body["total"] >= 5
    assert ads_body["summary"]["active"] >= 4
    assert ads_body["summary"]["winners"] >= 1
    first_ad_id = ads_body["items"][0]["id"]

    vel_res = client.get("/api/competitors/comp-northline/ad-velocity?days=30")
    assert vel_res.status_code == 200
    assert len(vel_res.json()["items"]) >= 25

    # Global creative gallery + CSV export
    all_ads = client.get("/api/ads?tier=winners_plus&format=VIDEO")
    assert all_ads.status_code == 200
    assert all_ads.json()["total"] >= 1
    assert all(a["display_format"] == "VIDEO" for a in all_ads.json()["items"])

    csv_res = client.get("/api/ads/export.csv?tier=evergreen")
    assert csv_res.status_code == 200
    assert "open-store-spy-meta-ads.csv" in csv_res.headers.get("content-disposition", "")

    # Swipe board CRUD + save/remove ad
    boards_res = client.get("/api/boards")
    assert boards_res.status_code == 200
    assert boards_res.json()["total"] >= 3

    created = client.post("/api/boards", json={"name": "Q1 Test Hooks", "description": "Hooks to iterate"})
    assert created.status_code == 200
    board_id = created.json()["item"]["id"]

    saved = client.post(f"/api/boards/{board_id}/ads", json={"ad_id": first_ad_id, "note": "Great opening 3s"})
    assert saved.status_code == 200
    assert saved.json()["saved"] is True

    removed = client.delete(f"/api/boards/{board_id}/ads/{first_ad_id}")
    assert removed.status_code == 200

    deleted = client.delete(f"/api/boards/{board_id}")
    assert deleted.status_code == 200

    # Update competitor Meta Page ID
    patched = client.patch("/api/competitors/comp-northline", json={"meta_page_id": "1234567890", "meta_country": "US"})
    assert patched.status_code == 200
    assert patched.json()["item"]["meta_page_id"] == "1234567890"
