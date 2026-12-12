"""Application configuration and .env management."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, set_key
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
ENV_EXAMPLE_FILE = PROJECT_ROOT / ".env.example"


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    port: int = Field(default=8103, alias="PORT")
    app_mode: str = Field(default="auto", alias="APP_MODE")

    database_path: str = Field(default="./data/app.duckdb", alias="DATABASE_PATH")
    database_url: str = Field(default="", alias="DATABASE_URL")

    scan_cron_hour: int = Field(default=3, alias="SCAN_CRON_HOUR")

    changedetection_url: str = Field(default="", alias="CHANGEDETECTION_URL")
    changedetection_api_key: str = Field(default="", alias="CHANGEDETECTION_API_KEY")
    webhook_secret: str = Field(default="", alias="WEBHOOK_SECRET")

    mailpit_url: str = Field(default="", alias="MAILPIT_URL")
    mailpit_api_token: str = Field(default="", alias="MAILPIT_API_TOKEN")

    webcheck_url: str = Field(default="", alias="WEBCHECK_URL")
    crawlee_proxy_url: str = Field(default="", alias="CRAWLEE_PROXY_URL")
    apify_api_token: str = Field(default="", alias="APIFY_API_TOKEN")
    meta_ad_country: str = Field(default="US", alias="META_AD_COUNTRY")

    slack_webhook_url: str = Field(default="", alias="SLACK_WEBHOOK_URL")
    alert_webhook_url: str = Field(default="", alias="ALERT_WEBHOOK_URL")
    resend_api_key: str = Field(default="", alias="RESEND_API_KEY")
    alert_email_to: str = Field(default="", alias="ALERT_EMAIL_TO")
    alert_email_from: str = Field(default="alerts@example.com", alias="ALERT_EMAIL_FROM")

    @property
    def resolved_db_path(self) -> Path:
        path = Path(self.database_path)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        return path

    def has_live_integrations(self) -> bool:
        """Return True if at least one external live integration key is configured."""
        return any(
            bool(val.strip())
            for val in (
                self.changedetection_url,
                self.mailpit_url,
                self.webcheck_url,
                self.apify_api_token,
                self.slack_webhook_url,
                self.alert_webhook_url,
                self.resend_api_key,
                self.database_url,
            )
        )


def get_settings() -> Settings:
    """Load fresh settings reflecting current environment and .env file."""
    return Settings()


# Metadata for the Settings/Connect UI (never exposes raw secret values)
INTEGRATION_SPECS: list[dict[str, Any]] = [
    {
        "id": "meta_ads",
        "name": "Meta Ad Library Collector",
        "category": "Ad Spy",
        "description": "Pulls live Meta ads, tracks active ad velocity, and classifies 30d/60d/90d+ winners. Works self-hosted via meta-ads-collector or optional Apify fallback.",
        "docs_url": "https://github.com/utopis/open-ad-spy",
        "how_to_get": "Install optional self-hosted collector (`uv pip install -e '.[meta]'`) or paste an Apify API token for managed Meta Ad Library pulls.",
        "keys": [
            {"env": "META_AD_COUNTRY", "label": "Default Ad Country (ISO-2)", "secret": False, "placeholder": "US"},
            {"env": "APIFY_API_TOKEN", "label": "Apify API Token (Optional Fallback)", "secret": True, "placeholder": "apify_api_..."},
        ],
    },
    {
        "id": "changedetection",
        "name": "changedetection.io",
        "category": "Page Watcher",
        "description": "Self-hosted visual & DOM change monitor with webhook notifications for landing pages and offers.",
        "docs_url": "https://github.com/dgtlmoon/changedetection.io",
        "how_to_get": "Deploy dgtlmoon/changedetection.io via Docker, open Settings -> API, copy your API URL and x-api-key. Point its webhook to http://localhost:8103/webhooks/change.",
        "keys": [
            {"env": "CHANGEDETECTION_URL", "label": "Instance URL", "secret": False, "placeholder": "http://localhost:5000"},
            {"env": "CHANGEDETECTION_API_KEY", "label": "API Key", "secret": True, "placeholder": "cd_api_..."},
            {"env": "WEBHOOK_SECRET", "label": "Webhook Secret (Optional)", "secret": True, "placeholder": "shared-secret-token"},
        ],
    },
    {
        "id": "mailpit",
        "name": "Mailpit Newsletter Catch-All",
        "category": "Email Spy",
        "description": "Catch-all SMTP inbox with REST API to capture competitor newsletters, discount codes, and send frequency.",
        "docs_url": "https://github.com/axllent/mailpit",
        "how_to_get": "Run axllent/mailpit behind auth, point a catch-all subdomain MX record to it, subscribe to competitor lists, and enter its API base URL.",
        "keys": [
            {"env": "MAILPIT_URL", "label": "Mailpit Base URL", "secret": False, "placeholder": "http://localhost:8025"},
            {"env": "MAILPIT_API_TOKEN", "label": "Auth Token / Basic Auth (Optional)", "secret": True, "placeholder": "user:password or bearer"},
        ],
    },
    {
        "id": "webcheck",
        "name": "web-check Domain Intel",
        "category": "Domain Profile",
        "description": "Enriches brand profiles with DNS, SSL certificates, hosting providers, and redirect chains.",
        "docs_url": "https://github.com/lissy93/web-check",
        "how_to_get": "Self-host lissy93/web-check or point to your instance URL. Built-in lightweight DNS/header inspection runs automatically when blank.",
        "keys": [
            {"env": "WEBCHECK_URL", "label": "web-check API URL", "secret": False, "placeholder": "http://localhost:3000"},
        ],
    },
    {
        "id": "crawlee",
        "name": "Crawlee / Residential Proxy",
        "category": "Scraping Fallback",
        "description": "Optional proxy route when competitor storefronts rate-limit or block plain HTTP catalog fetches.",
        "docs_url": "https://github.com/apify/crawlee",
        "how_to_get": "Provide an HTTP/SOCKS5 proxy URL (pay-per-GB residential proxy) or self-hosted Crawlee worker endpoint.",
        "keys": [
            {"env": "CRAWLEE_PROXY_URL", "label": "Proxy URL", "secret": True, "placeholder": "http://user:pass@proxy-host:8000"},
        ],
    },
    {
        "id": "slack",
        "name": "Slack Alerts",
        "category": "Notifications",
        "description": "Instant Slack alerts when competitors launch products, slash prices, swap apps, or update hero offers.",
        "docs_url": "https://api.slack.com/messaging/webhooks",
        "how_to_get": "In Slack -> Apps -> Incoming Webhooks -> Add New Webhook to Workspace -> choose a channel like #competitor-intel and copy the URL.",
        "keys": [
            {"env": "SLACK_WEBHOOK_URL", "label": "Incoming Webhook URL", "secret": True, "placeholder": "https://hooks.slack.com/services/..."},
            {"env": "ALERT_WEBHOOK_URL", "label": "Generic Webhook URL (Optional)", "secret": True, "placeholder": "https://hooks.zapier.com/..."},
        ],
    },
    {
        "id": "resend",
        "name": "Resend Email & Weekly Digest",
        "category": "Notifications",
        "description": "Deliver real-time alerts and a Monday morning executive digest of all competitor changes.",
        "docs_url": "https://resend.com/api-keys",
        "how_to_get": "Create a free Resend account, verify a sending domain (or use onboarding@resend.dev for testing), and generate an API key.",
        "keys": [
            {"env": "RESEND_API_KEY", "label": "Resend API Key", "secret": True, "placeholder": "re_..."},
            {"env": "ALERT_EMAIL_TO", "label": "Recipient Email", "secret": False, "placeholder": "founder@yourbrand.com"},
            {"env": "ALERT_EMAIL_FROM", "label": "Sender Email", "secret": False, "placeholder": "intel@yourbrand.com"},
        ],
    },
    {
        "id": "database",
        "name": "Postgres Swap-In (Optional)",
        "category": "Storage",
        "description": "Defaults to embedded DuckDB at ./data/app.duckdb. Configure DATABASE_URL when scaling to Railway/Postgres.",
        "docs_url": "https://www.postgresql.org/docs/",
        "how_to_get": "Provision a Postgres instance (e.g. Railway Postgres) and paste the connection string. DuckDB remains active for local analytics.",
        "keys": [
            {"env": "DATABASE_URL", "label": "Postgres DATABASE_URL", "secret": True, "placeholder": "postgresql://user:pass@host:5432/db"},
        ],
    },
]

ALLOWED_ENV_KEYS: set[str] = {
    k["env"] for spec in INTEGRATION_SPECS for k in spec["keys"]
} | {"APP_MODE", "SCAN_CRON_HOUR"}


def mask_value(value: str, is_secret: bool) -> str:
    """Mask secret values for safe API reads."""
    if not value:
        return ""
    if not is_secret:
        return value
    if len(value) <= 6:
        return "*" * len(value)
    return f"{value[:3]}{'*' * min(10, len(value) - 5)}{value[-2:]}"


def read_env_map() -> dict[str, str]:
    """Read merged env values from .env file and process environment."""
    file_vals = dotenv_values(ENV_FILE) if ENV_FILE.exists() else {}
    merged: dict[str, str] = {}
    for key in ALLOWED_ENV_KEYS:
        val = file_vals.get(key)
        if val is None:
            val = os.environ.get(key, "")
        merged[key] = str(val or "")
    return merged


def validate_env_updates(updates: dict[str, str]) -> dict[str, str]:
    """Validate incoming settings updates before persisting to .env or process env."""
    http_url_keys = {
        "CHANGEDETECTION_URL",
        "MAILPIT_URL",
        "WEBCHECK_URL",
        "SLACK_WEBHOOK_URL",
        "ALERT_WEBHOOK_URL",
    }
    validated: dict[str, str] = {}

    for key, raw_value in updates.items():
        if key not in ALLOWED_ENV_KEYS:
            continue
        clean_val = str(raw_value).strip()
        # Ignore masked placeholder echoes so users don't overwrite real secrets with ***
        if clean_val and "*" * 4 in clean_val:
            continue

        if key == "APP_MODE":
            mode_val = clean_val.lower() or "auto"
            if mode_val not in {"auto", "demo", "live"}:
                raise ValueError("APP_MODE must be one of: auto, demo, live")
            validated[key] = mode_val
            continue

        if key == "SCAN_CRON_HOUR":
            if clean_val == "":
                validated[key] = "3"
                continue
            try:
                hour = int(clean_val)
            except ValueError as exc:
                raise ValueError("SCAN_CRON_HOUR must be an integer between 0 and 23") from exc
            if hour < 0 or hour > 23:
                raise ValueError("SCAN_CRON_HOUR must be between 0 and 23")
            validated[key] = str(hour)
            continue

        if clean_val:
            if key in http_url_keys and not clean_val.startswith(("http://", "https://")):
                raise ValueError(f"{key} must start with http:// or https://")
            if key == "CRAWLEE_PROXY_URL" and not clean_val.startswith(
                ("http://", "https://", "socks5://", "socks5h://")
            ):
                raise ValueError("CRAWLEE_PROXY_URL must start with http://, https://, or socks5://")
            if key == "DATABASE_URL" and not clean_val.startswith(
                ("postgresql://", "postgres://", "postgresql+")
            ):
                raise ValueError("DATABASE_URL must be a valid PostgreSQL connection string")
            if key in {"ALERT_EMAIL_TO", "ALERT_EMAIL_FROM"} and (
                "@" not in clean_val or "." not in clean_val.split("@", 1)[-1]
            ):
                raise ValueError(f"{key} must be a valid email address")

        validated[key] = clean_val

    return validated


def write_env_updates(updates: dict[str, str]) -> list[str]:
    """Persist validated settings updates into the local .env file and process env."""
    validated = validate_env_updates(updates)
    if not validated:
        return []

    if not ENV_FILE.exists():
        if ENV_EXAMPLE_FILE.exists():
            ENV_FILE.write_text(ENV_EXAMPLE_FILE.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            ENV_FILE.write_text("", encoding="utf-8")

    updated_keys: list[str] = []
    for key, clean_val in validated.items():
        set_key(str(ENV_FILE), key, clean_val)
        os.environ[key] = clean_val
        updated_keys.append(key)
    return updated_keys
