-- Staging model: Competitor watchlist enriched with latest catalog metrics, tech stack count, and last change.
CREATE OR REPLACE VIEW stg_competitors AS
WITH latest_catalog AS (
    SELECT
        competitor_id,
        product_count,
        avg_price,
        median_price,
        min_price,
        max_price,
        on_sale_count,
        avg_discount_pct,
        collections_count,
        scanned_at AS catalog_scanned_at,
        ROW_NUMBER() OVER (PARTITION BY competitor_id ORDER BY scanned_at DESC) AS rn
    FROM catalog_snapshots
),
tech_counts AS (
    SELECT
        competitor_id,
        COUNT(*) AS tech_count
    FROM competitor_tech_current
    GROUP BY competitor_id
),
latest_event AS (
    SELECT
        competitor_id,
        event_type AS last_event_type,
        title AS last_event_title,
        occurred_at AS last_change_at,
        ROW_NUMBER() OVER (PARTITION BY competitor_id ORDER BY occurred_at DESC) AS rn
    FROM change_events
),
recent_events AS (
    SELECT
        competitor_id,
        COUNT(*) AS events_30d
    FROM change_events
    WHERE occurred_at >= (SELECT COALESCE(MAX(occurred_at), CURRENT_TIMESTAMP) - INTERVAL '30 days' FROM change_events)
    GROUP BY competitor_id
)
SELECT
    c.id,
    c.domain,
    c.name,
    c.category,
    c.store_url,
    c.status,
    c.is_demo,
    c.created_at,
    c.last_scanned_at,
    c.dns_provider,
    c.ssl_issuer,
    c.hosting,
    c.theme_name,
    COALESCE(lc.product_count, 0) AS product_count,
    ROUND(COALESCE(lc.avg_price, 0), 2) AS avg_price,
    ROUND(COALESCE(lc.median_price, 0), 2) AS median_price,
    COALESCE(lc.on_sale_count, 0) AS on_sale_count,
    ROUND(COALESCE(lc.avg_discount_pct, 0), 1) AS avg_discount_pct,
    COALESCE(lc.collections_count, 0) AS collections_count,
    COALESCE(tc.tech_count, 0) AS tech_count,
    le.last_event_type,
    le.last_event_title,
    le.last_change_at,
    COALESCE(re.events_30d, 0) AS events_30d
FROM competitors c
LEFT JOIN latest_catalog lc ON c.id = lc.competitor_id AND lc.rn = 1
LEFT JOIN tech_counts tc ON c.id = tc.competitor_id
LEFT JOIN latest_event le ON c.id = le.competitor_id AND le.rn = 1
LEFT JOIN recent_events re ON c.id = re.competitor_id;
