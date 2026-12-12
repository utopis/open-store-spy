-- Mart model: Daily Meta Ad Library active ad count & velocity per competitor.
CREATE OR REPLACE VIEW mart_ad_velocity AS
SELECT
    v.competitor_id,
    c.name AS competitor_name,
    c.domain AS competitor_domain,
    CAST(v.scanned_at AS DATE) AS snapshot_date,
    MAX(v.active_ad_count) AS active_ad_count,
    SUM(v.new_ads_count) AS new_ads_count,
    SUM(v.stopped_ads_count) AS stopped_ads_count,
    MAX(v.winner_count) AS winner_count,
    MAX(v.gold_count) AS gold_count,
    MAX(v.evergreen_count) AS evergreen_count
FROM ad_velocity_snapshots v
JOIN competitors c ON c.id = v.competitor_id
GROUP BY 1, 2, 3, 4
ORDER BY snapshot_date ASC;
