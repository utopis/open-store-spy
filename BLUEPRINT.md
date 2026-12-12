# Open Trendtrack — Architecture Blueprint (Store Spy + Offer & Funnel Change Watcher)

**Replaces:** Trendtrack, Koala Inspector, PPSPY, Visualping (paid tiers) · **Savings:** $50–$400/mo · **Difficulty:** 1 Week · **Hosting:** $5–20/mo

### What it replaces & why it's worth building
Brand owners want to know: what apps/pixels a competitor runs, which products they just launched, when prices or offers change, and what their landing pages and emails say. Every piece exists open source; the value is wiring them into one "competitor timeline".

### Verified repos to wire together
| Repo | Stars | Last push | License | Role in this tool |
|---|---|---|---|---|
| [projectdiscovery/wappalyzergo](https://github.com/projectdiscovery/wappalyzergo) | ★1,141 | 2026-12-10 | Free for business (`MIT`) | Detects a site's tech stack (Shopify apps, pixels, review/email/SMS tools) from HTML + headers. |
| [ndgigliotti/shopify-spy](https://github.com/ndgigliotti/shopify-spy) | ★130 | 2026-12-07 | Free for business (`MIT`) | Pulls a Shopify store's public product catalog (products, variants, prices, created dates). |
| [dgtlmoon/changedetection.io](https://github.com/dgtlmoon/changedetection.io) | ★36,350 | 2026-12-11 | Free for business (`Apache-2.0`) | Watches landing pages, offer pages and price elements; fires a webhook when something changes. |
| [apify/crawlee](https://github.com/apify/crawlee) | ★26,745 | 2026-12-12 | Free for business (`Apache-2.0`) | Crawls competitor sites at scale with a real browser when plain HTTP is blocked. |
| [lissy93/web-check](https://github.com/lissy93/web-check) | ★35,785 | 2026-12-02 | Free for business (`MIT`) | Domain intel (DNS, hosting, SSL, redirects) for the brand profile page. |
| [axllent/mailpit](https://github.com/axllent/mailpit) | ★11,176 | 2026-12-11 | Free for business (`MIT`) | SMTP inbox with an API: sign up to competitor newsletters with addresses that land here, then read them via API. |

### Architecture & data flow
1. User adds a competitor domain → `competitors` row.
2. Nightly job: wappalyzergo scan → diff vs last scan → `tech_events` ("added Klaviyo", "removed Loox").
3. Nightly job: shopify-spy catalog pull → diff → `product_events` (new product, price change, compare-at change, sold-out).
4. On add, the app auto-registers key URLs (home, top 5 product pages, any `/pages/` offer page) as watches in changedetection.io via its REST API; changedetection.io posts change notifications to `POST /webhooks/change`.
5. Competitor emails: a catch-all subdomain MX → Mailpit (SMTP). A poller hits Mailpit's API, parses sender, subject, offer % and links → `email_events`.
6. Crawlee handles pages that need JS or are blocked by plain fetch; web-check fills the domain profile.
7. UI: one timeline per competitor merging tech, product, page and email events, plus a weekly digest.

### Glue code the build agent needs to write
- `POST /api/competitors` — normalize domain, create changedetection.io watches through its API.
- `cron/tech-scan`, `cron/catalog-diff` — scan, diff JSON snapshots, write events.
- `POST /webhooks/change` — receive changedetection.io notifications, store before/after text + screenshot link.
- `cron/mailpit-poll` — read new messages from Mailpit API, extract discount codes / % off with regex + LLM, then delete from Mailpit.
- `GET /api/competitors/:id/timeline` and a weekly digest email (Resend or Postal).
- UI components: CompetitorTimeline, TechStackDiff, NewProductsGrid, EmailCalendar (send frequency heatmap).

### Hosting & ongoing cost
- Railway web + worker + Postgres ≈ $5–15/mo; changedetection.io + Mailpit as two small extra services ≈ $2–5/mo.
- A catch-all email subdomain needs only DNS MX records on a domain you already own.
- Residential proxy only if Crawlee gets blocked (pay per GB).

### Honest gotchas & hard limits
- Many Shopify stores restrict `/products.json`; shopify-spy will miss stores that block it — fall back to sitemap + Crawlee.
- Tech detection only sees what loads in the browser; server-side tools are invisible.
- Mailpit is a developer test inbox, not hardened for the public internet — put it behind auth and only accept mail for your subdomain.
- Trendtrack's real moat is its pre-crawled database of revenue estimates across many stores; this stack only watches the competitors you add.

---

