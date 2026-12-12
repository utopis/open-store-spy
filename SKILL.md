---
name: open-store-spy
description: Operate Open Store Spy (free self-hosted Trendtrack alternative) — boot the local dashboard, add and scan competitor Shopify stores, track price drops, tech stacks, page diffs, newsletters, and live Meta Ad Library creatives, curate swipe boards, export CSVs, and configure alerts via the local REST API.
---

# Open Store Spy — Operator Skill

Use this skill whenever the user wants to launch, configure, query, export from, or troubleshoot **Open Store Spy** (`http://localhost:8103`).

## 1. Boot & Health Check

Start the server (auto-creates `.env` from `.env.example`, creates `.venv` via `uv`, builds `./web/dist`, seeds 90-day demo data on first boot):

```bash
chmod +x start.sh && ./start.sh
```

Override the port if `8103` is occupied:

```bash
PORT=8113 ./start.sh
```

Verify the server is healthy:

```bash
curl -s http://localhost:8103/api/health
```

Expected response includes `"status": "ok"`, `"mode": "demo" | "live"`, and store/event counts.

---

## 2. Live REST API Reference

Base URL: `http://localhost:8103` (replace port if `PORT` was overridden).

### Health & Dashboard Overview
- `GET /api/health` — Server status, active mode (`demo`/`live`), counts.
- `GET /api/dashboard/overview?days=30` — KPI summary, recent events, top movers, and ad velocity overview.

### Competitor Watchlist, Catalog, Timeline, Pages & Emails
- `GET /api/competitors?search=&category=all` — List watched competitor stores with SKU counts, avg price, active sales, tech count, and active Meta ads.
- `GET /api/competitors/export.csv` — CSV export of watched competitors.
- `POST /api/competitors` — Add a competitor Shopify store and optionally scan immediately.
  - JSON body: `{"url": "https://brand.com", "name": "Brand", "category": "Skincare", "meta_page_id": "123456789", "meta_country": "US", "scan_now": true}`.
- `PATCH /api/competitors/{competitor_id}` — Update `name`, `category`, `meta_page_id`, or `meta_country`.
- `DELETE /api/competitors/{competitor_id}` — Remove a competitor.
- `POST /api/competitors/{competitor_id}/scan` — Run a live catalog, price, tech stack, and page change scan now.
- `GET /api/competitors/{competitor_id}` — Full store profile (`competitor`, `tech_stack`, `tech_history`, `price_trend`).
- `GET /api/competitors/{competitor_id}/products?search=&on_sale_only=false&sort_by=&sort_dir=` — Store catalog with estimated best-seller rank, variants, prices, and discounts.
- `GET /api/competitors/{competitor_id}/products/export.csv` — CSV export of store catalog.
- `GET /api/competitors/{competitor_id}/timeline?event_type=all&days=90` — Store-specific change timeline.
- `GET /api/competitors/{competitor_id}/pages` — Homepage/offer snapshots and side-by-side diffs.
- `GET /api/competitors/{competitor_id}/emails` — Captured newsletters and email send calendar.

### Live Meta Ad Library, Ad Velocity & Swipe Boards
- `GET /api/competitors/{competitor_id}/ads?tier=all&format=all&status=all&search=&sort=` — Store Meta ads with winner tiers (`new`, `testing`, `winner`, `gold`, `evergreen`).
- `POST /api/competitors/{competitor_id}/ads/sync` — Pull latest Meta Ad Library creatives for this competitor's `meta_page_id`.
- `GET /api/competitors/{competitor_id}/ad-velocity?days=90` — Daily active ad count & velocity curve.
- `GET /api/ads?competitor_id=all&tier=all&format=all&status=&search=&sort=` — Global Ad Gallery across all watched competitors.
- `GET /api/ads/export.csv` — CSV export of filtered ads.
- `GET /api/boards` — List all Swipe Boards.
- `POST /api/boards` — Create a Swipe Board (`{"name": "Q4 Hooks", "description": "..."}`).
- `PATCH /api/boards/{board_id}` — Rename/update a board.
- `DELETE /api/boards/{board_id}` — Delete a board.
- `POST /api/boards/{board_id}/ads` — Save an ad to a board (`{"ad_id": "...", "note": "Strong hook"}`).
- `DELETE /api/boards/{board_id}/ads/{ad_id}` — Remove an ad from a board.

### Change Feed, Price/Promo, Tech Leaderboard & Email Calendar
- `GET /api/events?event_type=&competitor_id=&severity=&days=30&search=` — Unified change feed across all competitors.
- `GET /api/events/export.csv` — CSV export of filtered change events.
- `GET /api/analytics/price-promo?days=90&competitor_id=all` — Daily average price & discount depth trends.
- `GET /api/analytics/price-promo/export.csv` — CSV export of price/promo trends.
- `GET /api/analytics/tech-leaderboard?category=all&search=` — Most-adopted DTC apps & recent app swaps.
- `GET /api/analytics/tech-leaderboard/export.csv` — CSV export of tech leaderboard.
- `GET /api/analytics/email-calendar` — Cross-competitor promo email frequency calendar.
- `GET /api/analytics/email-calendar/export.csv` — CSV export of email calendar.

### Alerts, Webhooks, Settings & Demo Reset
- `GET /api/alerts` — Alert rules, configured channels (`slack`/`email`/`webhook`), digest preview, and inbound webhook URL.
- `POST /api/alerts` — Create alert rule (`{"name": "Price Drops", "event_types": ["price_drop", "sale_started"], "channel": "slack", "enabled": true}`).
- `PATCH /api/alerts/{rule_id}` — Toggle/update an alert rule.
- `DELETE /api/alerts/{rule_id}` — Delete an alert rule.
- `POST /api/alerts/poll-mailpit` — Poll configured Mailpit catch-all inbox for new competitor newsletters.
- `POST /webhooks/change` — Inbound `changedetection.io` webhook (verified with `X-Webhook-Secret` if `WEBHOOK_SECRET` is set).
- `GET /api/settings` — Integration statuses and masked `.env` values.
- `POST /api/settings` — Save `.env` updates: `{"values": {"APP_MODE": "live", ...}}`.
- `POST /api/demo/reset` — Wipe and re-seed the 90-day 6-brand demo dataset.

---

## 3. Environment Variables & Connecting Live Integrations

All settings live in `.env` (or update via `POST /api/settings`):

| Key | Default | What It Unlocks & How to Obtain |
|---|---|---|
| `PORT` | `8103` | Local HTTP port |
| `APP_MODE` | `auto` | `auto`, `demo`, or `live` (set `live` to enable APScheduler daily scans) |
| `DATABASE_PATH` | `./data/app.duckdb` | Embedded DuckDB file path |
| `DATABASE_URL` | _(empty)_ | Optional PostgreSQL URI for multi-user scaling |
| `SCAN_CRON_HOUR` | `3` | UTC hour (`0`–`23`) for daily live scans |
| `META_AD_COUNTRY` | `US` | Default ISO-2 country code for Meta Ad Library pulls |
| `APIFY_API_TOKEN` | _(empty)_ | Optional Apify fallback for Meta Ad Library pulls (alternative to `uv pip install -e '.[meta]'`) |
| `CHANGEDETECTION_URL` / `CHANGEDETECTION_API_KEY` | _(empty)_ | Auto-register landing page watches in self-hosted `changedetection.io` |
| `WEBHOOK_SECRET` | _(empty)_ | Shared secret checked on `X-Webhook-Secret` for `POST /webhooks/change` |
| `MAILPIT_URL` / `MAILPIT_API_TOKEN` | _(empty)_ | Poll self-hosted Mailpit catch-all inbox for competitor newsletters & coupon codes |
| `WEBCHECK_URL` | _(empty)_ | Optional self-hosted `web-check` instance for deep DNS/SSL/redirect enrichment |
| `CRAWLEE_PROXY_URL` | _(empty)_ | Optional HTTP/SOCKS5 proxy fallback when storefronts rate-limit direct catalog fetches |
| `SLACK_WEBHOOK_URL` | _(empty)_ | Real-time Slack notifications via Incoming Webhooks |
| `ALERT_WEBHOOK_URL` | _(empty)_ | Generic JSON alert webhook (Zapier / Make / n8n) |
| `RESEND_API_KEY` / `ALERT_EMAIL_TO` / `ALERT_EMAIL_FROM` | _(empty)_ | Email alerts & weekly digest via Resend |

---

## 4. Operator Workflows (Ready-to-Run Examples)

### Workflow A — Add & Immediately Scan a Live Competitor Shopify Store
```bash
curl -s -X POST http://localhost:8103/api/competitors \
  -H "Content-Type: application/json" \
  -d '{"url":"https://gymshark.com","name":"Gymshark","category":"Apparel","meta_country":"US","scan_now":true}' | jq '.item'
```

### Workflow B — Pull Winning Meta Ads (30d+ / Gold / Evergreen) & Export CSV
```bash
curl -s "http://localhost:8103/api/ads?tier=evergreen" | jq '.items[:10] | map({id, competitor_name, days_running, tier, format, headline})'
curl -s "http://localhost:8103/api/ads/export.csv?tier=winner" -o winning-ads.csv
```

### Workflow C — Audit Recent Competitor Price Drops, Launches & App Swaps
```bash
curl -s "http://localhost:8103/api/events?days=14" | jq '.items[:15] | map({created_at, competitor_name, event_type, severity, title})'
curl -s "http://localhost:8103/api/analytics/tech-leaderboard" | jq '.items[:10]'
```

### Workflow D — Create a Swipe Board & Save Top Creatives
```bash
BOARD_ID=$(curl -s -X POST http://localhost:8103/api/boards \
  -H "Content-Type: application/json" \
  -d '{"name":"Evergreen Hooks","description":"90d+ active competitor winners"}' | jq -r '.item.id')

curl -s -X POST "http://localhost:8103/api/boards/${BOARD_ID}/ads" \
  -H "Content-Type: application/json" \
  -d '{"ad_id":"<AD_ID>","note":"Strong problem/solution hook"}'
```

### Workflow E — Enable Live Mode & Configure Slack Alerts
```bash
curl -s -X POST http://localhost:8103/api/settings \
  -H "Content-Type: application/json" \
  -d '{"values":{"APP_MODE":"live","SLACK_WEBHOOK_URL":"https://hooks.slack.com/services/..."}}'
```

### Workflow F — Reset Back to Clean 90-Day Demo Data
```bash
curl -s -X POST http://localhost:8103/api/demo/reset
```

---

## 5. Troubleshooting

- **Port 8103 already in use:** Run `lsof -i :8103` to find/stop the process, or boot on another port with `PORT=8113 ./start.sh`.
- **Missing `uv`:** Install with `curl -LsSf https://astral.sh/uv/install.sh | sh`.
- **Missing Node.js / frontend build:** Install Node 20+ and run `cd web && npm install && npm run build`.
- **Meta Ad Library live sync unavailable:** Install the optional collector (`uv pip install -e ".[meta]"`) or save `APIFY_API_TOKEN` via `POST /api/settings`, and ensure the competitor has a numeric `meta_page_id`.
- **Resetting DuckDB:** Stop the server, delete `data/app.duckdb*`, and re-run `./start.sh` (or call `POST /api/demo/reset` while running).
