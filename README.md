# Open Store Spy — Free Self-Hosted Trendtrack Alternative

Stop paying **$100+/mo** for Trendtrack, Koala Inspector, PPSPY, or Foreplay just to track competitor Shopify stores, price drops, tech stack changes, offer page updates, and live Meta ads.

**Open Store Spy** is a free, open-source, obsidian dark-mode store spy, change watcher, and live Meta Ad Library tracker built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**. Run it locally on your own Mac, Linux, or Docker host for **$0/mo** — no trial, no credit card, and instant 90-day demo data out of the box.

---

## What It Does

- **Competitor Watchlist & Store Spy:** Track unlimited competitor Shopify stores with SKU counts, average catalog price, active sale counts, tech stack chips, active Meta ad count, 7-day ad velocity, and latest change feed.
- **Live Meta Ad Library Collector & Ad Velocity Tracking:** Attach any competitor's Meta Page ID to pull active Meta ads, track active ad count & 7-day/30-day velocity trends, and automatically classify winning creatives by days running (**New <8d**, **Testing 8–29d**, **Winner 30–59d**, **Gold 60–89d**, **Evergreen 90+d**).
- **Unified Creative Gallery & Swipe Boards:** Browse every competitor's live Meta ads inside their Store Detail view or across all watched stores in the global **Ad Gallery**, filter by winner tier / format / brand, export to CSV, and save winning creatives with notes to custom **Swipe Boards**.
- **Automated Catalog & Price Tracking:** Scrapes public `/products.json` and `/collections.json` (with sitemap fallback) to log every SKU, variant, price, compare-at discount, stock change, and 90-day price sparkline.
- **Estimated Best-Sellers Heuristic:** Ranks competitor hero products using best-selling collection position, visible review counts, variant restock velocity, and availability.
- **Tech Stack Fingerprinting & Leaderboard:** Detects 35+ DTC apps and ad pixels (`app/data/tech_fingerprints.json`) including Klaviyo, Attentive, Postscript, Okendo, Yotpo, Judge.me, Recharge, Skio, Gorgias, Triple Whale, Northbeam, Elevar, Rebuy, Intelligems, Replo, and Meta/TikTok/GA4 pixels — and alerts on installs or removals.
- **Page & Offer Change Watcher (Side-by-Side Diffs):** Snapshots homepage hero copy and promo banners with SHA-256 hashing and `difflib` side-by-side diffs, plus native `changedetection.io` webhook support (`POST /webhooks/change`).
- **Newsletter & Promo Email Spy:** Optional Mailpit catch-all inbox poller captures competitor newsletters, extracts `% off` offers and coupon codes, and visualizes send frequency on an Email Calendar heatmap.
- **Unified Change Feed, Alerts & CSV Exports:** Filterable timeline across launches, sales, price moves, app swaps, page diffs, ad surges, and emails — with filtered CSV export on every table and optional Slack / Resend email alerts.
- **Instant Demo Mode:** Boots immediately with clearly labeled 90-day seeded demo data across 6 fictional `.example` DTC brands (including realistic Meta ads, 90-day ad velocity curves, and curated swipe boards) so you can explore every view before connecting live stores or API keys.

---

## Option 1 · 1-Prompt Setup (Claude Code / Antigravity / Cursor) — Fastest

Paste this single sentence into Claude Code, Antigravity, or Cursor:

> *"Clone `https://github.com/utopis/open-store-spy`, run `./start.sh`, verify `http://localhost:8103/api/health` returns `status: ok`, and give me the local URL so I can explore the demo data and add my first competitor stores."*

> **Built-in AI Agent Support:** This repo includes [`SKILL.md`](SKILL.md) and [`CLAUDE.md`](CLAUDE.md) at the root so Claude Code, Antigravity, and Cursor can automatically boot the app, add & scan competitor Shopify stores, sync Meta Ad Library creatives, inspect tech stacks & price drops, manage swipe boards, and export CSVs via the local API.

---

## Option 2 · 1-Command Terminal Setup (Mac / Linux)

Requires Python 3.13 (`uv`) and Node.js 20+:

```bash
git clone https://github.com/utopis/open-store-spy.git
cd open-store-spy
chmod +x start.sh && ./start.sh
```

Then open **`http://localhost:8103`** in your browser.

`./start.sh` automatically copies `.env.example` to `.env` if missing, creates `.venv` via `uv`, builds the React frontend (`web/dist`), and starts FastAPI on port `8103` (override anytime with `PORT=8104 ./start.sh`).

To enable live self-hosted Meta Ad Library collection (optional):

```bash
uv pip install -e ".[meta]"
```

To reset the demo dataset at any time:

```bash
uv run python -m app.seed --reset
```

---

## Option 3 · Docker

```bash
git clone https://github.com/utopis/open-store-spy.git
cd open-store-spy
docker compose up -d
```

Then open **`http://localhost:8103`**. Persistent DuckDB data is stored in `./data`.

---

## Connecting Live Data

Open Store Spy boots in **Demo Mode** when no external keys or live stores are configured. You can add real competitor Shopify stores (with an optional Meta Page ID) directly in **Watchlist → + Add Competitor** and click **Scan Now**, or configure optional integrations inside **Settings & Connect** (values are saved to your local `.env` and secrets are masked on read):

| Environment Variable | Required? | Purpose | How to Get It |
| --- | --- | --- | --- |
| `PORT` | No (default `8103`) | Local HTTP server port | Any free local port |
| `APP_MODE` | No (default `auto`) | `auto`, `demo`, or `live` | Set `live` to enable APScheduler daily scans |
| `DATABASE_PATH` | No (default `./data/app.duckdb`) | Embedded DuckDB analytical database | Created automatically on first boot |
| `DATABASE_URL` | No | Optional PostgreSQL connection string for scaling | Provision Postgres and paste URI |
| `SCAN_CRON_HOUR` | No (default `3`) | UTC hour (`0`–`23`) for daily live scans | Pick preferred UTC hour |
| `APIFY_API_TOKEN` | No | Optional Apify fallback for Meta Ad Library pulls | Create token at [console.apify.com](https://console.apify.com) |
| `CHANGEDETECTION_URL` & `CHANGEDETECTION_API_KEY` | No | Auto-register offer/page watches in `changedetection.io` | Run `dgtlmoon/changedetection.io` → Settings → API |
| `WEBHOOK_SECRET` | No | Shared secret header (`X-Webhook-Secret`) for `POST /webhooks/change` | Generate any random secret string |
| `MAILPIT_URL` & `MAILPIT_API_TOKEN` | No | Poll catch-all SMTP inbox for competitor newsletters & codes | Self-host `axllent/mailpit` behind auth + MX record |
| `WEBCHECK_URL` | No | Deep DNS/SSL/redirect enrichment for brand profiles | Self-host `lissy93/web-check` |
| `CRAWLEE_PROXY_URL` | No | HTTP/SOCKS proxy fallback when storefronts rate-limit direct fetches | Any residential proxy URL |
| `SLACK_WEBHOOK_URL` | No | Real-time Slack notifications on competitor changes | Slack Apps → Incoming Webhooks |
| `ALERT_WEBHOOK_URL` | No | Generic JSON alert webhook (Zapier / Make / n8n) | Copy webhook trigger URL from automation tool |
| `RESEND_API_KEY`, `ALERT_EMAIL_TO`, `ALERT_EMAIL_FROM` | No | Email alerts & weekly digest | Create an API key at [resend.com](https://resend.com) |

### Honest Limits
- **Restricted `/products.json`:** Some Shopify Plus stores restrict `/products.json`; Open Store Spy falls back to `/sitemap_products_1.xml` or lets you route through `CRAWLEE_PROXY_URL`.
- **Meta Ad Library live collection:** Requires installing the optional `meta-ads-collector` extra (`uv pip install -e ".[meta]"`) or setting `APIFY_API_TOKEN`, plus adding the brand's numeric Meta Page ID on the competitor card.
- **Client-side tech detection:** Tech fingerprinting detects apps, scripts, headers, and pixels visible in storefront HTML/HTTP responses; purely server-side tools are not visible.
- **Self-tracked watchlist only:** Commercial Trendtrack maintains a pre-crawled global revenue database; Open Store Spy tracks the competitors you add and estimates best-sellers from public catalog, rank, and restock signals.

---

## Want to Turn Competitor Insights Into Winning AI Ads at Scale?

Tracking competitor launches, price tests, offer swaps, and Meta ads should be free. Turning those winning angles into high-converting AI ads and landing pages is what we build inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**:

- **Agentic ad & creative workflows** built for Claude, Antigravity, and Cursor
- **AI B-roll, hook iteration, and offer testing playbooks** for e-commerce operators
- **Open-source e-commerce intelligence tools** you can self-host for $0/mo

👉 **[Check out the AI Commerce Community →](https://ai-commerce-community.up.railway.app)**

---

---

## Unlock All 13+ Free E-Commerce Repos & Private AI Agent Skills

This tool is just **1 of 13+ open-source e-commerce SaaS replacements** built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** — covering Creative Analytics, 1st-Party Attribution, Store & Meta Ad Spy, GEO/SEO AI Search, AI Ad Ripper, Creator CRM, Landing Page Builder, MMM Budget Planner, Server-Side Tracking, AI Helpdesk, LTV Cohorts, AI Shopping Agent, and SMS Commerce.

Inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** you get:
- **Every free & member-only e-commerce repo** in one place (with `SKILL.md` agent setups for Claude Code, Antigravity & Cursor)
- **Private agentic ad-creation, AI B-roll, and one-shot creative workflows**
- **50%+ off frontier AI models** and 40+ 8- and 9-figure operators sharing what is working right now

👉 **[Join the AI Commerce Community for all our other repos →](https://ai-commerce-community.up.railway.app)**


## License & Attribution

MIT License — see [LICENSE](LICENSE).

Built on top of / inspired by these open-source projects:
- [`utopis/open-ad-spy`](https://github.com/utopis/open-ad-spy) (`MIT`) — Meta Ad Library collection, days-running winner tiers, and swipe board architecture
- [`dgtlmoon/changedetection.io`](https://github.com/dgtlmoon/changedetection.io) (`Apache-2.0`) — page change monitoring & webhook pattern
- [`projectdiscovery/wappalyzergo`](https://github.com/projectdiscovery/wappalyzergo) (`MIT`) — HTML/script/header tech stack fingerprinting
- [`ndgigliotti/shopify-spy`](https://github.com/ndgigliotti/shopify-spy) (`MIT`) — Shopify public catalog inspection & diffing workflow
- [`apify/crawlee`](https://github.com/apify/crawlee) (`Apache-2.0`) — resilient crawling & proxy fallback pattern
- [`lissy93/web-check`](https://github.com/lissy93/web-check) (`MIT`) — domain, DNS, SSL, and hosting intelligence profile design
- [`axllent/mailpit`](https://github.com/axllent/mailpit) (`MIT`) — catch-all SMTP inbox + REST API architecture
