-- Staging model: Normalized global change event stream with competitor details and date buckets.
CREATE OR REPLACE VIEW stg_events AS
SELECT
    e.id,
    e.competitor_id,
    c.name AS competitor_name,
    c.domain AS competitor_domain,
    c.category AS competitor_category,
    e.event_type,
    e.severity,
    e.title,
    e.summary,
    e.entity_id,
    e.old_value,
    e.new_value,
    e.diff_text,
    e.metadata_json,
    e.occurred_at,
    CAST(e.occurred_at AS DATE) AS event_date
FROM change_events e
JOIN competitors c ON e.competitor_id = c.id;
