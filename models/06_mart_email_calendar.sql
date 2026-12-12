-- Mart model: Email Send Cadence & Offer Calendar per competitor and date.
CREATE OR REPLACE VIEW mart_email_calendar AS
SELECT
    CAST(e.received_at AS DATE) AS send_date,
    e.competitor_id,
    c.name AS competitor_name,
    c.domain AS competitor_domain,
    COUNT(*) AS emails_sent,
    MAX(COALESCE(e.offer_percent, 0)) AS max_offer_pct,
    STRING_AGG(e.subject, ' | ' ORDER BY e.received_at) AS subjects,
    STRING_AGG(CASE WHEN e.discount_code <> '' THEN e.discount_code ELSE NULL END, ', ') AS discount_codes
FROM email_events e
JOIN competitors c ON e.competitor_id = c.id
GROUP BY CAST(e.received_at AS DATE), e.competitor_id, c.name, c.domain
ORDER BY send_date DESC, c.name ASC;
