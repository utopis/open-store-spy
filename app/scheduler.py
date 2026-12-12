"""APScheduler background daily scan runner (active in live mode only, disabled in demo mode)."""

from __future__ import annotations

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.collectors.dlt_pipeline import scan_competitor_live
from app.collectors.mailpit_poller import poll_mailpit_inbox
from app.config import get_settings
from app.db import Database

logger = logging.getLogger(__name__)


class ScanScheduler:
    """Manages daily automated scans for live competitors."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self._scheduler: AsyncIOScheduler | None = None
        self.active = False

    def start_if_live(self) -> bool:
        """Start daily cron job only when app is running in live mode."""
        if self.db.is_demo_mode():
            self.active = False
            return False

        settings = get_settings()
        hour = max(0, min(23, int(settings.scan_cron_hour)))

        if self._scheduler is None:
            self._scheduler = AsyncIOScheduler(timezone="UTC")
            self._scheduler.add_job(
                self.run_daily_jobs,
                CronTrigger(hour=hour, minute=0),
                id="daily_competitor_scan",
                replace_existing=True,
            )
            self._scheduler.start()
        self.active = True
        return True

    async def run_daily_jobs(self) -> None:
        """Scan all non-demo competitors and poll Mailpit if configured."""
        if self.db.is_demo_mode():
            return
        competitors = self.db.fetch_all(
            "SELECT id, domain FROM competitors WHERE status = 'active' AND is_demo = FALSE"
        )
        for comp in competitors:
            if str(comp["domain"]).endswith(".example"):
                continue
            try:
                await scan_competitor_live(self.db, comp["id"])
            except Exception as exc:
                logger.warning("Scheduled scan failed for %s: %s", comp["domain"], exc)

        try:
            await poll_mailpit_inbox(self.db)
        except Exception as exc:
            logger.warning("Mailpit poll failed: %s", exc)

    def stop(self) -> None:
        if self._scheduler is not None:
            try:
                self._scheduler.shutdown(wait=False)
            except Exception:
                pass
            self._scheduler = None
        self.active = False
