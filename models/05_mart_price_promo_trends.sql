-- Mart model: Daily Price & Promo Tracker trends per store and date.
CREATE OR REPLACE VIEW mart_price_promo_trends AS
SELECT
    CAST(cs.scanned_at AS DATE) AS snapshot_date,
    cs.competitor_id,
    c.name AS competitor_name,
    c.domain AS competitor_domain,
    ROUND(AVG(cs.avg_price), 2) AS avg_price,
    ROUND(AVG(cs.median_price), 2) AS median_price,
    CAST(ROUND(AVG(cs.product_count), 0) AS INTEGER) AS product_count,
    CAST(ROUND(AVG(cs.on_sale_count), 0) AS INTEGER) AS on_sale_count,
    ROUND(
        CASE
            WHEN AVG(cs.product_count) > 0
            THEN (AVG(cs.on_sale_count) / AVG(cs.product_count)) * 100.0
            ELSE 0.0
        END,
        1
    ) AS pct_on_sale,
    ROUND(AVG(cs.avg_discount_pct), 1) AS avg_discount_pct
FROM catalog_snapshots cs
JOIN competitors c ON cs.competitor_id = c.id
GROUP BY CAST(cs.scanned_at AS DATE), cs.competitor_id, c.name, c.domain
ORDER BY snapshot_date ASC, c.name ASC;
