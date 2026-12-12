"""Alert dispatchers (Slack, Generic Webhook, Resend Email) and weekly digest builder."""

from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings
from app.db import Database


async def dispatch_change_alerts(db: Database, events: list[dict[str, Any]], competitor_name: str) -> dict[str, Any]:
    """Send notifications for matching enabled alert rules when credentials exist."""
    if not events:
        return {"sent": 0, "channels": []}

    settings = get_settings()
    rules = db.fetch_all("SELECT * FROM alert_rules WHERE enabled = TRUE")
    if not rules:
        return {"sent": 0, "channels": []}

    channels_notified: list[str] = []
    sent_count = 0

    for rule in rules:
        allowed_types = {t.strip() for t in str(rule["event_types"]).split(",") if t.strip()}
        matched = [e for e in events if "all" in allowed_types or e.get("event_type") in allowed_types]
        if not matched:
            continue

        channel = str(rule["channel"]).lower()
        lines = [f"• [{e['event_type']}] {e['title']} — {e['summary']}" for e in matched[:8]]
        text = f"*Open Trendtrack Alert — {competitor_name}*\n" + "\n".join(lines)

        if channel == "slack" and settings.slack_webhook_url.strip():
            ok = await _post_json(settings.slack_webhook_url.strip(), {"text": text})
            if ok:
                sent_count += 1
                channels_notified.append("slack")
        elif channel == "webhook" and settings.alert_webhook_url.strip():
            ok = await _post_json(
                settings.alert_webhook_url.strip(),
                {"competitor": competitor_name, "events": matched[:10]},
            )
            if ok:
                sent_count += 1
                channels_notified.append("webhook")
        elif channel == "email" and settings.resend_api_key.strip() and settings.alert_email_to.strip():
            ok = await _send_resend_email(
                api_key=settings.resend_api_key.strip(),
                from_addr=settings.alert_email_from.strip() or "alerts@example.com",
                to_addr=settings.alert_email_to.strip(),
                subject=f"[Open Trendtrack] {len(matched)} changes detected on {competitor_name}",
                text_body=text,
            )
            if ok:
                sent_count += 1
                channels_notified.append("email")

    return {"sent": sent_count, "channels": channels_notified}


def build_weekly_digest(db: Database) -> dict[str, Any]:
    """Build a structured 7-day competitor digest summary."""
    summary_rows = db.fetch_all(
        """
        SELECT
            event_type,
            COUNT(*) AS cnt
        FROM stg_events
        WHERE occurred_at >= (SELECT COALESCE(MAX(occurred_at), CURRENT_TIMESTAMP) - INTERVAL '7 days' FROM stg_events)
        GROUP BY event_type
        ORDER BY cnt DESC
        """
    )
    highlights = db.fetch_all(
        """
        SELECT
            competitor_name,
            competitor_domain,
            event_type,
            severity,
            title,
            summary,
            occurred_at
        FROM stg_events
        WHERE occurred_at >= (SELECT COALESCE(MAX(occurred_at), CURRENT_TIMESTAMP) - INTERVAL '7 days' FROM stg_events)
        ORDER BY CASE severity WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, occurred_at DESC
        LIMIT 12
        """
    )
    total = sum(int(r["cnt"]) for r in summary_rows)
    return {
        "window_days": 7,
        "total_events": total,
        "by_type": summary_rows,
        "highlights": highlights,
    }


async def _post_json(url: str, payload: dict[str, Any]) -> bool:
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(url, json=payload)
            return 200 <= resp.status_code < 300
    except Exception:
        return False


async def _send_resend_email(
    api_key: str,
    from_addr: str,
    to_addr: str,
    subject: str,
    text_body: str,
) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"from": from_addr, "to": [to_addr], "subject": subject, "text": text_body},
            )
            return 200 <= resp.status_code < 300
    except Exception:
        return False
