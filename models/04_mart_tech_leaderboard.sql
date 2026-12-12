-- Mart model: Tech Stack Leaderboard aggregating app adoption across tracked competitors.
CREATE OR REPLACE VIEW mart_tech_leaderboard AS
WITH total_stores AS (
    SELECT GREATEST(COUNT(*), 1) AS cnt FROM competitors
)
SELECT
    t.app_name,
    t.category,
    COUNT(DISTINCT t.competitor_id) AS store_count,
    ROUND((COUNT(DISTINCT t.competitor_id) * 100.0) / ts.cnt, 1) AS adoption_pct,
    STRING_AGG(DISTINCT c.name, ', ' ORDER BY c.name) AS store_names,
    ROUND(AVG(t.confidence), 2) AS avg_confidence,
    MIN(t.first_seen_at) AS earliest_seen_at,
    MAX(t.last_seen_at) AS latest_seen_at
FROM competitor_tech_current t
JOIN competitors c ON t.competitor_id = c.id
CROSS JOIN total_stores ts
GROUP BY t.app_name, t.category, ts.cnt
ORDER BY store_count DESC, t.app_name ASC;
