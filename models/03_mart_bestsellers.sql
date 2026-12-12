-- Mart model: Estimated Best-Sellers heuristic combining collection best-selling position,
-- review velocity, variant restocks, active availability, and catalog longevity.
CREATE OR REPLACE VIEW mart_bestsellers AS
SELECT
    p.id,
    p.competitor_id,
    c.name AS competitor_name,
    c.domain AS competitor_domain,
    p.handle,
    p.title,
    p.product_type,
    p.price,
    p.compare_at_price,
    CASE
        WHEN p.compare_at_price IS NOT NULL AND p.compare_at_price > p.price AND p.compare_at_price > 0
        THEN ROUND(((p.compare_at_price - p.price) / p.compare_at_price) * 100.0, 1)
        ELSE 0.0
    END AS discount_pct,
    p.available,
    p.variants_count,
    p.images_count,
    p.bestseller_rank,
    p.review_count,
    p.restock_count,
    p.first_seen_at,
    p.last_seen_at,
    p.removed_at,
    p.product_url,
    ROUND(
        LEAST(
            100.0,
            -- Collection best-selling position signal (up to 45 pts)
            CASE
                WHEN p.bestseller_rank IS NOT NULL AND p.bestseller_rank > 0
                THEN GREATEST(5.0, 45.0 - ((p.bestseller_rank - 1) * 2.5))
                ELSE 10.0
            END
            -- Review volume signal (up to 30 pts)
            + LEAST(30.0, LN(GREATEST(p.review_count, 0) + 1) * 5.2)
            -- Variant restock momentum signal (up to 15 pts)
            + LEAST(15.0, p.restock_count * 3.0)
            -- Active availability bonus (10 pts)
            + CASE WHEN p.available AND p.removed_at IS NULL THEN 10.0 ELSE 0.0 END
        ),
        1
    ) AS bestseller_score
FROM products p
JOIN competitors c ON p.competitor_id = c.id;
