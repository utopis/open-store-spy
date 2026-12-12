# QA Notes — Open Trendtrack

Comprehensive adversarial QA, hole-patching, and UI polish pass for **Open Trendtrack** (`utopis/open-trendtrack`).

---

## 1. Bugs & Holes Found and Fixed

1. **Unvalidated settings writes crashed the entire app with HTTP 500** (`app/config.py`, `app/api/routes.py`)
   - **Found:** Submitting invalid values such as `SCAN_CRON_HOUR="notanint"` or `APP_MODE="bogus"` to `POST /api/settings` wrote them directly into `.env` and `os.environ`, causing Pydantic `Settings()` to fail with 500 across `/api/health`, `/api/dashboard/overview`, `/api/alerts`, `/api/settings`, and `/api/competitors`.
   - **Fix:** Added `validate_env_updates()` in `app/config.py` to validate `APP_MODE` (`auto|demo|live`), `SCAN_CRON_HOUR` (`0–23`), HTTP/proxy/Postgres URL schemes, and email fields before writing. `POST /api/settings` now returns HTTP `400` JSON on invalid values without corrupting `.env` or runtime state.

2. **Malformed URLs caused unhandled 500s and invalid domains (`..com`) were accepted** (`app/api/routes.py`)
   - **Found:** `POST /api/competitors` with `http://[::1` threw an unhandled `ValueError` (HTTP `500`), and `..com` passed the loose regex check and created a competitor with an empty name.
   - **Fix:** Hardened `normalize_store_url()` with `try/except ValueError` around `urlparse`, whitespace rejection, and strict hostname label regex (`DOMAIN_RE`), returning clean HTTP `400` JSON errors.

3. **Inbound webhook (`POST /webhooks/change`) crashed on malformed URLs and returned 404 on empty payloads** (`app/api/routes.py`)
   - **Found:** `watch_url: "http://[::1"` threw HTTP `500`, and an empty `{}` payload queried `domain = ''` and returned `404` instead of `400`.
   - **Fix:** Wrapped URL parsing in `try/except ValueError` and added explicit check returning HTTP `400` when neither `domain` nor `watch_url` is provided.

4. **Live scan of unreachable stores crashed with HTTP 500** (`app/collectors/dlt_pipeline.py`, `app/collectors/mailpit_poller.py`)
   - **Found:** `POST /api/competitors/{id}/scan` (and `POST /api/competitors` with `scan_now=true`) did not catch `httpx` DNS/connection/timeout errors in `snapshot_page()`, resulting in HTTP `500`. `poll_mailpit_inbox()` had the same unhandled network error risk.
   - **Fix:** Caught network errors cleanly in `scan_competitor_live()` (returning structured `status: "error"` with a clear user-facing message) and wrapped `poll_mailpit_inbox()` HTTP calls in `try/except`.

5. **Alert rule endpoints accepted blank names, unknown channels, and blank event types; `DELETE` ignored missing IDs** (`app/api/routes.py`)
   - **Found:** `POST /api/alerts` accepted `name: "   "`, `channel: "pigeon"`, and `event_types: ["   "]` with HTTP `200`; `DELETE /api/alerts/nonexistent` returned HTTP `200`.
   - **Fix:** Added `_validate_alert_fields()` for both `POST /api/alerts` and `PATCH /api/alerts/{id}` (HTTP `400` on invalid values) and added a `404` existence check to `DELETE /api/alerts/{id}`.

6. **Products CSV export returned HTTP 200 empty CSV for nonexistent competitors** (`app/api/routes.py`)
   - **Found:** `GET /api/competitors/nonexistent/products/export.csv` returned HTTP `200` with only a header row.
   - **Fix:** Added competitor existence check returning HTTP `404` JSON when not found.

7. **Price & Promo analytics and CSV exports ignored active UI filters** (`app/api/routes.py`, `web/src/pages/PricePromoPage.tsx`, `web/src/pages/ChangeFeedPage.tsx`, `web/src/pages/WatchlistPage.tsx`, `web/src/pages/StoreDetailPage.tsx`, `web/src/pages/TechLeaderboardPage.tsx`)
   - **Found:** `GET /api/analytics/price-promo` ignored `competitor_id` on `promo_events`; `GET /api/analytics/price-promo/export.csv` ignored the `days` parameter completely; `GET /api/events/export.csv` did not filter by `severity` or `search`; and CSV filenames used the old `free-trendtrack-*.csv` naming.
   - **Fix:** Applied `competitor_id` to `promo_events`, applied `days` + `competitor_id` to price-promo CSV export, added `severity`/`search`/`category`/`on_sale_only` filter parity to all CSV exports, wired frontend export links to pass active filters, and renamed downloads to `open-trendtrack-*.csv`.

8. **Unhandled frontend Promise rejections and missing loading/error/empty states** (`web/src/api.ts`, `web/src/pages/WatchlistPage.tsx`, `web/src/pages/StoreDetailPage.tsx`, `web/src/pages/ChangeFeedPage.tsx`, `web/src/pages/PricePromoPage.tsx`, `web/src/pages/TechLeaderboardPage.tsx`, `web/src/pages/AlertsPage.tsx`, `web/src/pages/SettingsPage.tsx`)
   - **Found:** Multiple `useEffect` data loads lacked `.catch()` handlers (producing unhandled page errors when API requests failed), FastAPI array `detail` errors rendered as `[object Object]`, Settings error notices rendered in green, store deletion triggered immediately on a single click without confirmation, and several tables/cards lacked empty states.
   - **Fix:** Fixed FastAPI validation error parsing in `web/src/api.ts`, added `.catch()` + error banners + loading indicators + empty states across all 7 pages, added safe two-click confirmation for store deletion, wired the "Poll Mailpit Inbox" button on `AlertsPage.tsx` with clipboard fallback, and styled error vs. success notices distinctly.

9. **Mobile navigation & tabs UX polish** (`web/src/App.tsx`, `web/src/pages/StoreDetailPage.tsx`)
   - **Found:** Mobile sidebar drawer lacked a click-outside backdrop overlay, and Store Detail tabs wrapped onto multiple lines on 390px viewports.
   - **Fix:** Added a mobile backdrop overlay with ARIA labels in `App.tsx`, and made Store Detail tabs horizontally scrollable (`flex-nowrap overflow-x-auto`) with zero horizontal page overflow.

10. **`./start.sh` `PORT` override bug & missing busy-port check** (`start.sh`)
    - **Found:** `source .env` overwrote an explicitly passed `PORT=...` environment variable, and starting on an already-bound port failed without a clear message.
    - **Fix:** Preserved `ENV_PORT` before sourcing `.env`, validated numeric port range, added a fast Python socket bind check printing a clear actionable error when the port is busy, and verified both busy-port rejection (`PORT=8103`) and override (`PORT=8199`).

11. **Branding, Community CTA, Docker, and Documentation updates** (`web/src/App.tsx`, `web/index.html`, `web/package.json`, `web/package-lock.json`, `app/main.py`, `app/__init__.py`, `app/seed.py`, `app/collectors/alerts.py`, `app/collectors/page_watcher.py`, `app/collectors/shopify_catalog.py`, `pyproject.toml`, `Dockerfile`, `docker-compose.yml`, `.env.example`, `.gitignore`, `README.md`, `BLUEPRINT.md`)
    - Replaced all "Free Trendtrack" / `free-trendtrack` references with **Open Trendtrack** / `open-trendtrack`.
    - Added an obsidian-styled **AI Commerce Community** CTA card in the sidebar footer linking to `https://ai-commerce-community.up.railway.app` and an inline SVG favicon to eliminate `/favicon.ico` 404s.
    - Updated `docker-compose.yml` (`env_file` marked `required: false`, port `8103`), `Dockerfile` (`exec uvicorn` on `${PORT:-8103}`), `.gitignore` (`data/*.duckdb*`, `logs/`, `node_modules/`), `README.md` (matching the `open-ad-spy` structure with `utopis/open-trendtrack`), and `BLUEPRINT.md`.

---

## 2. Test, Build & Typecheck Results

- **Backend pytest (`uv run pytest -q`):** `23 passed, 1 warning in 44.35s` (14 original tests + 9 new regression tests in `tests/test_api.py`).
- **Frontend typecheck & build (`cd web && npm run build && npx tsc --noEmit`):** Passed with exit code `0` (`dist/index.html 1.25 kB`, `dist/assets/index-CxviUMbc.css 29.95 kB`, `dist/assets/index-D-LOtkq7.js 674.11 kB`).
- **`./start.sh` checks:**
  - Default boot on port `8103`: started cleanly and served `GET /api/health` (`200`).
  - Busy port check (`PORT=8103 ./start.sh` while running): exited non-zero with `Error: Port 8103 is already in use.`
  - `PORT` env override (`PORT=8199 ./start.sh` with `.env` containing `PORT=8103`): bound to `8199` and returned `200` from `http://127.0.0.1:8199/api/health`.

---

## 3. API Routes Exercised (Live Server on Port 8103)

| Method | Route | Scenario | Status |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Valid health check | `200` |
| `GET` | `/api/dashboard/overview?days=30` | Valid 30d overview | `200` |
| `GET` | `/api/dashboard/overview?days=0` | Invalid `days=0` | `422` |
| `GET` | `/api/dashboard/overview?days=999` | Invalid `days=999` | `422` |
| `GET` | `/api/competitors` | List all competitors | `200` |
| `GET` | `/api/competitors?search=aurelia&category=Demi-Fine+Jewelry` | Filtered watchlist | `200` |
| `GET` | `/api/competitors/export.csv` | Watchlist CSV export | `200` |
| `GET` | `/api/competitors/comp-aurelia` | Store detail | `200` |
| `GET` | `/api/competitors/nonexistent` | Missing store | `404` |
| `GET` | `/api/competitors/comp-aurelia/products?sort_by=price&sort_dir=asc` | Store products sorted | `200` |
| `GET` | `/api/competitors/nonexistent/products` | Missing store products | `404` |
| `GET` | `/api/competitors/comp-aurelia/products/export.csv` | Store products CSV | `200` |
| `GET` | `/api/competitors/nonexistent/products/export.csv` | Missing store products CSV | `404` |
| `GET` | `/api/competitors/comp-aurelia/timeline?days=90` | Store timeline | `200` |
| `GET` | `/api/competitors/nonexistent/timeline` | Missing store timeline | `404` |
| `GET` | `/api/competitors/comp-aurelia/pages` | Store page diffs | `200` |
| `GET` | `/api/competitors/nonexistent/pages` | Missing store pages | `404` |
| `GET` | `/api/competitors/comp-aurelia/emails` | Store email log & calendar | `200` |
| `GET` | `/api/competitors/nonexistent/emails` | Missing store emails | `404` |
| `GET` | `/api/events?days=90` | Global change feed | `200` |
| `GET` | `/api/events?days=0` | Invalid `days=0` | `422` |
| `GET` | `/api/events/export.csv?days=90&severity=high` | Filtered events CSV | `200` |
| `GET` | `/api/analytics/price-promo?days=90` | Price & promo trends | `200` |
| `GET` | `/api/analytics/price-promo?days=14&competitor_id=comp-aurelia` | Filtered price & promo | `200` |
| `GET` | `/api/analytics/price-promo/export.csv?days=14&competitor_id=comp-aurelia` | Filtered price & promo CSV | `200` |
| `GET` | `/api/analytics/tech-leaderboard` | Tech stack leaderboard | `200` |
| `GET` | `/api/analytics/tech-leaderboard/export.csv` | Tech leaderboard CSV | `200` |
| `GET` | `/api/analytics/email-calendar` | Email calendar | `200` |
| `GET` | `/api/analytics/email-calendar/export.csv` | Email calendar CSV | `200` |
| `GET` | `/api/alerts` | List alert rules & digest | `200` |
| `GET` | `/api/settings` | Read masked settings | `200` |
| `GET` | `/api/unknown-route` | Unknown API path | `404` |
| `POST` | `/api/competitors` | Valid `.example` add / blank / invalid domain / `http://[::1` / `..com` / duplicate | `200` / `400` / `400` / `400` / `400` / `409` |
| `POST` | `/api/competitors/{id}/scan` | Demo domain skip / unreachable real domain / missing ID | `200` / `200` (`status: error`) / `404` |
| `DELETE` | `/api/competitors/{id}` | Existing store / missing ID | `200` / `404` |
| `POST` | `/api/alerts` | Valid rule / blank name / bad channel / blank event types | `200` / `400` / `400` / `400` |
| `PATCH` | `/api/alerts/{id}` | Toggle enabled / missing ID | `200` / `404` |
| `DELETE` | `/api/alerts/{id}` | Existing rule / missing ID | `200` / `404` |
| `POST` | `/api/alerts/poll-mailpit` | Poll when unconfigured | `200` |
| `POST` | `/webhooks/change` | Valid change / empty body / malformed URL / unknown domain | `200` / `400` / `400` / `404` |
| `POST` | `/api/settings` | Invalid `SCAN_CRON_HOUR` / `APP_MODE` / URL scheme | `400` / `400` / `400` |
| `POST` | `/api/demo/reset` | Reset deterministic 90-day demo dataset | `200` |

**HTTP 500s observed after fixes:** `0`.

---

## 4. Playwright Headless Chromium Verification

Tested via Python Playwright with `/usr/bin/google-chrome` at **Desktop (`1440×900`)** and **Mobile (`390×844`)** widths, exercising navigation, filters, search, empty states, modal submission, store scanning, two-step store deletion, table sorting, diff expansion, alert CRUD, Mailpit poll, setup guide toggle, and dark/light theme persistence across reload:

| Page / View | Desktop (1440px) Console Errors | Desktop Overflow | Mobile (390px) Console Errors | Mobile Overflow |
| --- | --- | --- | --- | --- |
| Watchlist | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Store Detail — Products | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Store Detail — Timeline | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Store Detail — Page Diffs | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Store Detail — Tech Stack | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Store Detail — Email Calendar | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Change Feed | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Price & Promo | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Tech Leaderboard | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Alerts & Digest | `0` | No (`1440/1440`) | `0` | No (`390/390`) |
| Settings & Connect | `0` | No (`1440/1440`) | `0` | No (`390/390`) |

- **Page errors (`pageerror`):** `0` across all pages & viewports.
- **Failed network requests (`>= 400`):** `0` across all pages & viewports.
- **Theme toggle persistence:** Verified obsidian dark → light → full reload persisted light → restored obsidian dark on both desktop and mobile.
- **Port cleanup:** Verified server stopped and port `8103` is free via `ss -ltn | grep 8103`.
