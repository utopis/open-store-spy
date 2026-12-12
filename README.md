# Open Trendtrack — Free Self-Hosted Trendtrack Alternative

Stop paying **$100+/mo** for Trendtrack, Koala Inspector, PPSPY, or Visualping just to track competitor Shopify stores, price drops, tech stack changes, and offer page updates.

**Open Trendtrack** is a free, open-source, obsidian dark-mode store spy and change watcher built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**. Run it locally on your own Mac, Linux, or Docker host for **$0/mo** — no trial, no credit card, and instant 90-day demo data out of the box.

---

## What It Does

- **Competitor Watchlist & Store Spy:** Track unlimited competitor Shopify stores with SKU counts, average catalog price, active sale counts, tech stack chips, and latest change velocity.
- **Automated Catalog & Price Tracking:** Scrapes public `/products.json` and `/collections.json` (with sitemap fallback) to log every SKU, variant, price, compare-at discount, stock change, and 90-day price sparkline.
- **Estimated Best-Sellers Heuristic:** Ranks competitor hero products using best-selling collection position, visible review counts, variant restock velocity, and availability.
- **Tech Stack Fingerprinting & Leaderboard:** Detects 35+ DTC apps and ad pixels (`app/data/tech_fingerprints.json`) including Klaviyo, Attentive, Postscript, Okendo, Yotpo, Judge.me, Recharge, Skio, Gorgias, Triple Whale, Northbeam, Elevar, Rebuy, Intelligems, Replo, and Meta/TikTok/GA4 pixels — and alerts on installs or removals.
- **Page & Offer Change Watcher (Side-by-Side Diffs):** Snapshots homepage hero copy and promo banners with SHA-256 hashing and `difflib` side-by-side diffs, plus native `changedetection.io` webhook support (`POST /webhooks/change`).
- **Newsletter & Promo Email Spy:** Optional Mailpit catch-all inbox poller captures competitor newsletters, extracts `% off` offers and coupon codes, and visualizes send frequency on an Email Calendar heatmap.
- **Unified Change Feed, Alerts & CSV Exports:** Filterable timeline across launches, sales, price moves, app swaps, page diffs, and emails — with filtered CSV export on every table and optional Slack / Resend email alerts.
- **Instant Demo Mode:** Boots immediately with clearly labeled 90-day seeded demo data across 6 fictional `.example` DTC brands so you can explore every view before connecting live stores or API keys.

---

## Option 1 · 1-Prompt Setup (Claude Code / Antigravity / Cursor) — Fastest

Paste this single sentence into Claude Code, Antigravity, or Cursor:

> *"Clone `https://github.com/utopis/open-trendtrack`, run `./start.sh`, verify `http://localhost:8103/api/health` returns `status: ok`, and give me the local URL so I can explore the demo data and add my first competitor stores."*

---

## Option 2 · 1-Command Terminal Setup (Mac / Linux)

Requires Python 3.13 (`uv`) and Node.js 20+:

```bash
git clone https://github.com/utopis/open-trendtrack.git
cd open-trendtrack
chmod +x start.sh && ./start.sh
```

Then open **`http://localhost:8103`** in your browser.

`./start.sh` automatically copies `.env.example` to `.env` if missing, creates `.venv` via `uv`, builds the React frontend (`web/dist`), and starts FastAPI on port `8103` (override anytime with `PORT=8104 ./start.sh`).

To reset the demo dataset at any time:

```bash
uv run python -m app.seed --reset
```

---

## Option 3 · Docker

```bash
git clone https://github.com/utopis/open-trendtrack.git
cd open-trendtrack
docker compose up -d
```

Then open **`http://localhost:8103`**. Persistent DuckDB data is stored in `./data`.

---

## Connecting Live Data

Open Trendtrack boots in **Demo Mode** when no external keys or live stores are configured. You can add real competitor Shopify stores directly in **Watchlist → + Add Competitor** and click **Scan Now**, or configure optional integrations inside **Settings & Connect** (values are saved to your local `.env` and secrets are masked on read):

| Environment Variable | Required? | Purpose | How to Get It |
| --- | --- | --- | --- |
| `PORT` | No (default `8103`) | Local HTTP server port | Any free local port |
| `APP_MODE` | No (default `auto`) | `auto`, `demo`, or `live` | Set `live` to enable APScheduler daily scans |
| `DATABASE_PATH` | No (default `./data/app.duckdb`) | Embedded DuckDB analytical database | Created automatically on first boot |
| `DATABASE_URL` | No | Optional PostgreSQL connection string for scaling | Provision Postgres and paste URI |
| `SCAN_CRON_HOUR` | No (default `3`) | UTC hour (`0`–`23`) for daily live scans | Pick preferred UTC hour |
| `CHANGEDETECTION_URL` & `CHANGEDETECTION_API_KEY` | No | Auto-register offer/page watches in `changedetection.io` | Run `dgtlmoon/changedetection.io` → Settings → API |
| `WEBHOOK_SECRET` | No | Shared secret header (`X-Webhook-Secret`) for `POST /webhooks/change` | Generate any random secret string |
| `MAILPIT_URL` & `MAILPIT_API_TOKEN` | No | Poll catch-all SMTP inbox for competitor newsletters & codes | Self-host `axllent/mailpit` behind auth + MX record |
| `WEBCHECK_URL` | No | Deep DNS/SSL/redirect enrichment for brand profiles | Self-host `lissy93/web-check` |
| `CRAWLEE_PROXY_URL` | No | HTTP/SOCKS proxy fallback when storefronts rate-limit direct fetches | Any residential proxy URL |
| `SLACK_WEBHOOK_URL` | No | Real-time Slack notifications on competitor changes | Slack Apps → Incoming Webhooks |
| `ALERT_WEBHOOK_URL` | No | Generic JSON alert webhook (Zapier / Make / n8n) | Copy webhook trigger URL from automation tool |
| `RESEND_API_KEY`, `ALERT_EMAIL_TO`, `ALERT_EMAIL_FROM` | No | Email alerts & weekly digest | Create an API key at [resend.com](https://resend.com) |

### Honest Limits
- **Restricted `/products.json`:** Some Shopify Plus stores restrict `/products.json`; Open Trendtrack falls back to `/sitemap_products_1.xml` or lets you route through `CRAWLEE_PROXY_URL`.
- **Client-side tech detection:** Tech fingerprinting detects apps, scripts, headers, and pixels visible in storefront HTML/HTTP responses; purely server-side tools are not visible.
- **Self-tracked watchlist only:** Commercial Trendtrack maintains a pre-crawled global revenue database; Open Trendtrack tracks the competitors you add and estimates best-sellers from public catalog, rank, and restock signals.

---

## Want to Turn Competitor Insights Into Winning AI Ads at Scale?

Tracking competitor launches, price tests, and offer swaps should be free. Turning those winning angles into high-converting AI ads and landing pages is what we build inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**:

- **Agentic ad & creative workflows** built for Claude, Antigravity, and Cursor
- **AI B-roll, hook iteration, and offer testing playbooks** for e-commerce operators
- **Open-source e-commerce intelligence tools** you can self-host for $0/mo

👉 **[Check out the AI Commerce Community →](https://ai-commerce-community.up.railway.app)**

---

## License & Attribution

MIT License — see [LICENSE](LICENSE).

Built on top of / inspired by these open-source projects:
- [`dgtlmoon/changedetection.io`](https://github.com/dgtlmoon/changedetection.io) (`Apache-2.0`) — page change monitoring & webhook pattern
- [`projectdiscovery/wappalyzergo`](https://github.com/projectdiscovery/wappalyzergo) (`MIT`) — HTML/script/header tech stack fingerprinting
- [`ndgigliotti/shopify-spy`](https://github.com/ndgigliotti/shopify-spy) (`MIT`) — Shopify public catalog inspection & diffing workflow
- [`apify/crawlee`](https://github.com/apify/crawlee) (`Apache-2.0`) — resilient crawling & proxy fallback pattern
- [`lissy93/web-check`](https://github.com/lissy93/web-check) (`MIT`) — domain, DNS, SSL, and hosting intelligence profile design
- [`axllent/mailpit`](https://github.com/axllent/mailpit) (`MIT`) — catch-all SMTP inbox + REST API architecture
