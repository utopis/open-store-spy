"""Mailpit REST API poller for competitor newsletter intelligence.

Inspired by axllent/mailpit (MIT). Only executes when MAILPIT_URL is configured.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.db import Database

OFFER_PCT_RE = re.compile(r"\b(\d{1,2})\s*%\s*(?:off|discount|savings?)\b", re.IGNORECASE)
CODE_RE = re.compile(
    r"(?i:\b(?:(?:use\s+)?(?:promo\s+)?code|promo)\s*[:#]?\s*|\buse\s+)([A-Z0-9]{4,16})\b"
)
URL_RE = re.compile(r"https?://[^\s\"'<>]+")


def parse_email_offer(subject: str, body_text: str) -> tuple[float | None, str, list[str]]:
    """Extract discount percentage, coupon code, and CTA links from an email."""
    combined = f"{subject}\n{body_text}"
    pct_match = OFFER_PCT_RE.search(combined)
    offer_pct = float(pct_match.group(1)) if pct_match else None

    code_match = CODE_RE.search(combined)
    code = code_match.group(1).upper() if code_match else ""

    links = list(dict.fromkeys(URL_RE.findall(body_text)))[:10]
    return offer_pct, code, links


async def poll_mailpit_inbox(db: Database, delete_after_ingest: bool = False) -> int:
    """Poll configured Mailpit server for new competitor newsletters and ingest them."""
    settings = get_settings()
    if not settings.mailpit_url.strip():
        return 0

    base_url = settings.mailpit_url.rstrip("/")
    headers: dict[str, str] = {}
    if settings.mailpit_api_token.strip():
        headers["Authorization"] = f"Bearer {settings.mailpit_api_token.strip()}"

    competitors = db.fetch_all("SELECT id, domain, name FROM competitors")
    if not competitors:
        return 0

    ingested = 0
    try:
        async with httpx.AsyncClient(headers=headers, timeout=12.0) as client:
            resp = await client.get(f"{base_url}/api/v1/messages", params={"limit": 50})
            if resp.status_code != 200:
                return 0
            messages = resp.json().get("messages") or []

            for msg in messages:
                msg_id = str(msg.get("ID") or "")
                if not msg_id:
                    continue
                existing = db.fetch_one("SELECT id FROM email_events WHERE message_id = ?", [msg_id])
                if existing:
                    continue

                sender_obj = msg.get("From") or {}
                sender = str(sender_obj.get("Address") or "")
                subject = str(msg.get("Subject") or "(No subject)")
                snippet = str(msg.get("Snippet") or "")

                matched_comp = None
                sender_lower = sender.lower()
                for comp in competitors:
                    root_domain = comp["domain"].lower().replace("www.", "")
                    if root_domain in sender_lower:
                        matched_comp = comp
                        break
                if not matched_comp:
                    continue

                # Fetch full message text when available
                body_text = snippet
                try:
                    detail_resp = await client.get(f"{base_url}/api/v1/message/{msg_id}")
                    if detail_resp.status_code == 200:
                        body_text = str(detail_resp.json().get("Text") or snippet)
                except Exception:
                    pass

                offer_pct, code, links = parse_email_offer(subject, body_text)
                received_at = datetime.now(timezone.utc)

                db.execute(
                    """
                    INSERT INTO email_events
                        (id, competitor_id, message_id, sender, subject, offer_percent, discount_code, preview_text, links_json, received_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        str(uuid.uuid4()),
                        matched_comp["id"],
                        msg_id,
                        sender,
                        subject,
                        offer_pct,
                        code,
                        body_text[:280],
                        json.dumps(links),
                        received_at,
                    ],
                )
                db.execute(
                    """
                    INSERT INTO change_events
                        (id, competitor_id, event_type, severity, title, summary, entity_id, old_value, new_value, diff_text, metadata_json, occurred_at)
                    VALUES (?, ?, 'email_received', ?, ?, ?, ?, '', ?, '', ?, ?)
                    """,
                    [
                        str(uuid.uuid4()),
                        matched_comp["id"],
                        "high" if offer_pct and offer_pct >= 20 else "low",
                        f"Newsletter: {subject[:90]}",
                        f"From {sender}" + (f" · {offer_pct:.0f}% off" if offer_pct else "") + (f" · Code {code}" if code else ""),
                        msg_id,
                        code or (f"{offer_pct:.0f}% off" if offer_pct else "Campaign"),
                        json.dumps({"offer_percent": offer_pct, "discount_code": code}),
                        received_at,
                    ],
                )
                ingested += 1

                if delete_after_ingest:
                    try:
                        await client.request("DELETE", f"{base_url}/api/v1/messages", json={"IDs": [msg_id]})
                    except Exception:
                        pass
    except Exception:
        return ingested

    return ingested
