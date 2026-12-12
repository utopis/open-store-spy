"""Thin DuckDB data access layer designed for easy Postgres swap via DATABASE_URL."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Sequence

import duckdb

from app.config import PROJECT_ROOT, get_settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS competitors (
    id VARCHAR PRIMARY KEY,
    domain VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    category VARCHAR NOT NULL DEFAULT 'DTC Brand',
    store_url VARCHAR NOT NULL,
    status VARCHAR NOT NULL DEFAULT 'active',
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL,
    last_scanned_at TIMESTAMP,
    dns_provider VARCHAR DEFAULT '',
    ssl_issuer VARCHAR DEFAULT '',
    hosting VARCHAR DEFAULT '',
    theme_name VARCHAR DEFAULT '',
    changedetection_watch_ids VARCHAR DEFAULT '[]',
    meta_page_id VARCHAR DEFAULT '',
    meta_country VARCHAR DEFAULT 'US'
);

CREATE TABLE IF NOT EXISTS catalog_snapshots (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    scanned_at TIMESTAMP NOT NULL,
    product_count INTEGER NOT NULL DEFAULT 0,
    avg_price DOUBLE NOT NULL DEFAULT 0,
    median_price DOUBLE NOT NULL DEFAULT 0,
    min_price DOUBLE NOT NULL DEFAULT 0,
    max_price DOUBLE NOT NULL DEFAULT 0,
    on_sale_count INTEGER NOT NULL DEFAULT 0,
    avg_discount_pct DOUBLE NOT NULL DEFAULT 0,
    collections_count INTEGER NOT NULL DEFAULT 0,
    raw_hash VARCHAR DEFAULT ''
);

CREATE TABLE IF NOT EXISTS products (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    external_id VARCHAR NOT NULL,
    handle VARCHAR NOT NULL,
    title VARCHAR NOT NULL,
    product_type VARCHAR DEFAULT '',
    vendor VARCHAR DEFAULT '',
    price DOUBLE NOT NULL DEFAULT 0,
    compare_at_price DOUBLE,
    currency VARCHAR DEFAULT 'USD',
    available BOOLEAN NOT NULL DEFAULT TRUE,
    variants_count INTEGER NOT NULL DEFAULT 1,
    images_count INTEGER NOT NULL DEFAULT 1,
    tags VARCHAR DEFAULT '',
    bestseller_rank INTEGER,
    review_count INTEGER NOT NULL DEFAULT 0,
    restock_count INTEGER NOT NULL DEFAULT 0,
    first_seen_at TIMESTAMP NOT NULL,
    last_seen_at TIMESTAMP NOT NULL,
    removed_at TIMESTAMP,
    product_url VARCHAR DEFAULT '',
    image_url VARCHAR DEFAULT ''
);

CREATE TABLE IF NOT EXISTS product_price_history (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    product_id VARCHAR NOT NULL,
    recorded_at TIMESTAMP NOT NULL,
    price DOUBLE NOT NULL,
    compare_at_price DOUBLE,
    available BOOLEAN NOT NULL DEFAULT TRUE,
    bestseller_rank INTEGER
);

CREATE TABLE IF NOT EXISTS tech_snapshots (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    scanned_at TIMESTAMP NOT NULL,
    detected_apps_json VARCHAR NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS competitor_tech_current (
    competitor_id VARCHAR NOT NULL,
    app_name VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    confidence DOUBLE NOT NULL DEFAULT 1.0,
    evidence VARCHAR DEFAULT '',
    first_seen_at TIMESTAMP NOT NULL,
    last_seen_at TIMESTAMP NOT NULL,
    PRIMARY KEY (competitor_id, app_name)
);

CREATE TABLE IF NOT EXISTS page_snapshots (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    page_type VARCHAR NOT NULL DEFAULT 'homepage',
    url VARCHAR NOT NULL,
    scanned_at TIMESTAMP NOT NULL,
    content_hash VARCHAR NOT NULL,
    title VARCHAR DEFAULT '',
    hero_text VARCHAR DEFAULT '',
    promo_banner VARCHAR DEFAULT '',
    clean_text VARCHAR DEFAULT ''
);

CREATE TABLE IF NOT EXISTS change_events (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    event_type VARCHAR NOT NULL,
    severity VARCHAR NOT NULL DEFAULT 'medium',
    title VARCHAR NOT NULL,
    summary VARCHAR NOT NULL,
    entity_id VARCHAR DEFAULT '',
    old_value VARCHAR DEFAULT '',
    new_value VARCHAR DEFAULT '',
    diff_text VARCHAR DEFAULT '',
    metadata_json VARCHAR DEFAULT '{}',
    occurred_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS email_events (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    message_id VARCHAR NOT NULL,
    sender VARCHAR NOT NULL,
    subject VARCHAR NOT NULL,
    offer_percent DOUBLE,
    discount_code VARCHAR DEFAULT '',
    preview_text VARCHAR DEFAULT '',
    links_json VARCHAR DEFAULT '[]',
    received_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS alert_rules (
    id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    event_types VARCHAR NOT NULL,
    channel VARCHAR NOT NULL DEFAULT 'slack',
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS meta_ads (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    ad_archive_id VARCHAR NOT NULL,
    page_id VARCHAR DEFAULT '',
    page_name VARCHAR DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    display_format VARCHAR DEFAULT 'IMAGE',
    body VARCHAR DEFAULT '',
    headline VARCHAR DEFAULT '',
    cta_text VARCHAR DEFAULT '',
    landing_url VARCHAR DEFAULT '',
    media_type VARCHAR DEFAULT 'image',
    media_url VARCHAR DEFAULT '',
    thumb_url VARCHAR DEFAULT '',
    publisher_platforms VARCHAR DEFAULT '["facebook","instagram"]',
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    days_running INTEGER NOT NULL DEFAULT 0,
    winner_tier VARCHAR NOT NULL DEFAULT 'new',
    first_seen_at TIMESTAMP NOT NULL,
    last_seen_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS ad_velocity_snapshots (
    id VARCHAR PRIMARY KEY,
    competitor_id VARCHAR NOT NULL,
    scanned_at TIMESTAMP NOT NULL,
    active_ad_count INTEGER NOT NULL DEFAULT 0,
    new_ads_count INTEGER NOT NULL DEFAULT 0,
    stopped_ads_count INTEGER NOT NULL DEFAULT 0,
    winner_count INTEGER NOT NULL DEFAULT 0,
    gold_count INTEGER NOT NULL DEFAULT 0,
    evergreen_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS swipe_boards (
    id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    description VARCHAR DEFAULT '',
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS swipe_board_ads (
    board_id VARCHAR NOT NULL,
    ad_id VARCHAR NOT NULL,
    note VARCHAR DEFAULT '',
    added_at TIMESTAMP NOT NULL,
    PRIMARY KEY (board_id, ad_id)
);
"""


class Database:
    """Thread-safe thin DuckDB wrapper with a clean query interface.

    To swap to PostgreSQL in production (using DATABASE_URL in .env),
    replace this class's connection driver with psycopg / asyncpg while
    keeping the exact `execute`, `fetch_all`, and `fetch_one` signatures.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        settings = get_settings()
        if db_path is None:
            resolved = settings.resolved_db_path
        elif str(db_path) == ":memory:":
            resolved = Path(":memory:")
        else:
            resolved = Path(db_path)

        self.db_path = resolved
        if str(resolved) != ":memory:":
            resolved.parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._conn = duckdb.connect(str(resolved))
        self.init_schema()

    def init_schema(self) -> None:
        """Create base tables if missing and apply lightweight column upgrades."""
        with self._lock:
            self._conn.execute(SCHEMA_SQL)
            # Idempotent upgrades for existing DuckDB databases
            self._conn.execute("ALTER TABLE competitors ADD COLUMN IF NOT EXISTS meta_page_id VARCHAR DEFAULT ''")
            self._conn.execute("ALTER TABLE competitors ADD COLUMN IF NOT EXISTS meta_country VARCHAR DEFAULT 'US'")

    def execute(self, sql: str, params: Sequence[Any] | None = None) -> None:
        """Execute a mutating SQL statement."""
        with self._lock:
            if params:
                self._conn.execute(sql, list(params))
            else:
                self._conn.execute(sql)

    def executemany(self, sql: str, rows: Sequence[Sequence[Any]]) -> None:
        """Execute a parameterized batch insert/update inside a transaction."""
        if not rows:
            return
        with self._lock:
            self._conn.execute("BEGIN TRANSACTION")
            try:
                self._conn.executemany(sql, [list(r) for r in rows])
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def fetch_all(self, sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
        """Run a SELECT query and return rows as dictionaries."""
        with self._lock:
            cursor = self._conn.execute(sql, list(params)) if params else self._conn.execute(sql)
            if cursor.description is None:
                return []
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]

    def fetch_one(self, sql: str, params: Sequence[Any] | None = None) -> dict[str, Any] | None:
        """Run a SELECT query and return the first row as a dictionary."""
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def clear_all_data(self) -> None:
        """Delete all rows from operational tables (used for demo reset)."""
        tables = [
            "swipe_board_ads",
            "swipe_boards",
            "ad_velocity_snapshots",
            "meta_ads",
            "alert_rules",
            "email_events",
            "change_events",
            "page_snapshots",
            "competitor_tech_current",
            "tech_snapshots",
            "product_price_history",
            "products",
            "catalog_snapshots",
            "competitors",
        ]
        with self._lock:
            for table in tables:
                self._conn.execute(f"DELETE FROM {table}")

    def is_demo_mode(self) -> bool:
        """Determine whether the app is currently operating on seeded demo data."""
        settings = get_settings()
        if settings.app_mode.lower() == "demo":
            return True
        if settings.app_mode.lower() == "live":
            return False

        row = self.fetch_one(
            "SELECT COUNT(*) AS total, SUM(CASE WHEN is_demo THEN 1 ELSE 0 END) AS demo_cnt FROM competitors"
        )
        total = int((row or {}).get("total") or 0)
        demo_cnt = int((row or {}).get("demo_cnt") or 0)
        if total == 0:
            return not settings.has_live_integrations()
        return demo_cnt > 0 and demo_cnt == total

    def close(self) -> None:
        with self._lock:
            self._conn.close()


_db_instance: Database | None = None
_db_lock = threading.Lock()


def get_db() -> Database:
    """Return the singleton Database instance."""
    global _db_instance
    with _db_lock:
        if _db_instance is None:
            _db_instance = Database()
        return _db_instance


def set_db(db: Database | None) -> None:
    """Override the singleton Database instance (primarily for testing)."""
    global _db_instance
    with _db_lock:
        _db_instance = db


def get_models_dir() -> Path:
    return PROJECT_ROOT / "models"
