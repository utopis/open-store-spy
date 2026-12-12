"""Shopify public catalog scraper (/products.json & /collections.json) with dlt resource support.

Inspired by ndgigliotti/shopify-spy (MIT). Never runs during tests or build; only invoked
when a user explicitly clicks 'Scan' on a store or via APScheduler in live mode.
"""

from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from statistics import median
from typing import Any, Iterator

import dlt
import httpx

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; OpenTrendtrackBot/1.0; +https://github.com/utopis/open-trendtrack)",
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
}


@dataclass
class ScrapedProduct:
    external_id: str
    handle: str
    title: str
    product_type: str
    vendor: str
    price: float
    compare_at_price: float | None
    available: bool
    variants_count: int
    images_count: int
    tags: list[str]
    created_at: str | None = None
    bestseller_rank: int | None = None
    review_count: int = 0
    product_url: str = ""
    image_url: str = ""


@dataclass
class CatalogScrapeResult:
    domain: str
    store_url: str
    scanned_at: datetime
    products: list[ScrapedProduct] = field(default_factory=list)
    collections_count: int = 0
    source: str = "products_json"
    raw_hash: str = ""
    error: str | None = None

    @property
    def summary_metrics(self) -> dict[str, Any]:
        prices = [p.price for p in self.products if p.price > 0]
        on_sale = [
            p
            for p in self.products
            if p.compare_at_price is not None and p.compare_at_price > p.price and p.compare_at_price > 0
        ]
        discounts = [
            ((p.compare_at_price - p.price) / p.compare_at_price) * 100.0
            for p in on_sale
            if p.compare_at_price
        ]
        return {
            "product_count": len(self.products),
            "avg_price": round(sum(prices) / len(prices), 2) if prices else 0.0,
            "median_price": round(float(median(prices)), 2) if prices else 0.0,
            "min_price": round(min(prices), 2) if prices else 0.0,
            "max_price": round(max(prices), 2) if prices else 0.0,
            "on_sale_count": len(on_sale),
            "avg_discount_pct": round(sum(discounts) / len(discounts), 1) if discounts else 0.0,
            "collections_count": self.collections_count,
        }


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        num = float(val)
        return num if num >= 0 else None
    except (TypeError, ValueError):
        return None


def parse_shopify_product(raw: dict[str, Any], base_url: str, rank_map: dict[str, int]) -> ScrapedProduct:
    """Normalize a single Shopify /products.json object."""
    variants = raw.get("variants") or []
    prices = [p for v in variants if (p := _safe_float(v.get("price"))) is not None]
    compare_prices = [
        cp
        for v in variants
        if (cp := _safe_float(v.get("compare_at_price"))) is not None and cp > 0
    ]
    available = any(bool(v.get("available", True)) for v in variants) if variants else True

    price = min(prices) if prices else 0.0
    compare_at = max(compare_prices) if compare_prices else None
    if compare_at is not None and compare_at <= price:
        compare_at = None

    handle = str(raw.get("handle") or "").strip()
    images = raw.get("images") or []
    first_img = ""
    if images and isinstance(images[0], dict):
        first_img = str(images[0].get("src") or "")

    raw_tags = raw.get("tags") or []
    if isinstance(raw_tags, str):
        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    elif isinstance(raw_tags, list):
        tags = [str(t).strip() for t in raw_tags if str(t).strip()]
    else:
        tags = []

    return ScrapedProduct(
        external_id=str(raw.get("id") or handle),
        handle=handle,
        title=str(raw.get("title") or handle),
        product_type=str(raw.get("product_type") or ""),
        vendor=str(raw.get("vendor") or ""),
        price=round(price, 2),
        compare_at_price=round(compare_at, 2) if compare_at is not None else None,
        available=available,
        variants_count=max(len(variants), 1),
        images_count=len(images),
        tags=tags,
        created_at=str(raw.get("created_at") or "") or None,
        bestseller_rank=rank_map.get(handle),
        review_count=0,
        product_url=f"{base_url.rstrip('/')}/products/{handle}" if handle else base_url,
        image_url=first_img,
    )


async def fetch_shopify_catalog(
    store_url: str,
    domain: str,
    max_pages: int = 8,
    proxy_url: str | None = None,
    timeout: float = 15.0,
) -> CatalogScrapeResult:
    """Fetch paginated /products.json, /collections.json, and best-selling ranks.

    Falls back to /sitemap_products_1.xml if /products.json is restricted.
    """
    base_url = store_url.rstrip("/")
    scanned_at = datetime.now(timezone.utc)
    client_kwargs: dict[str, Any] = {
        "headers": DEFAULT_HEADERS,
        "timeout": timeout,
        "follow_redirects": True,
    }
    if proxy_url:
        client_kwargs["proxy"] = proxy_url

    raw_products: list[dict[str, Any]] = []
    rank_map: dict[str, int] = {}
    collections_count = 0

    async with httpx.AsyncClient(**client_kwargs) as client:
        # 1. Best-selling sort rank signal (top 50)
        try:
            bs_resp = await client.get(
                f"{base_url}/collections/all/products.json",
                params={"sort_by": "best-selling", "limit": 50},
            )
            if bs_resp.status_code == 200:
                bs_data = bs_resp.json().get("products") or []
                for idx, prod in enumerate(bs_data, start=1):
                    h = str(prod.get("handle") or "")
                    if h:
                        rank_map[h] = idx
        except Exception:
            pass

        # 2. Paginated /products.json
        products_blocked = False
        for page in range(1, max_pages + 1):
            try:
                resp = await client.get(
                    f"{base_url}/products.json",
                    params={"limit": 250, "page": page},
                )
            except Exception as exc:
                return CatalogScrapeResult(
                    domain=domain,
                    store_url=base_url,
                    scanned_at=scanned_at,
                    error=f"HTTP error fetching /products.json: {exc}",
                )

            if resp.status_code in (401, 403, 404):
                if page == 1:
                    products_blocked = True
                break
            if resp.status_code != 200:
                break

            try:
                payload = resp.json()
            except Exception:
                products_blocked = page == 1
                break

            batch = payload.get("products") or []
            if not batch:
                break
            raw_products.extend(batch)
            if len(batch) < 250:
                break

        # 3. Collections count
        try:
            col_resp = await client.get(f"{base_url}/collections.json", params={"limit": 250})
            if col_resp.status_code == 200:
                collections_count = len(col_resp.json().get("collections") or [])
        except Exception:
            pass

        # 4. Sitemap fallback when /products.json is disabled
        if products_blocked and not raw_products:
            fallback_products = await _fetch_sitemap_fallback(client, base_url)
            raw_hash = hashlib.sha256(
                json.dumps([p.handle for p in fallback_products]).encode("utf-8")
            ).hexdigest()[:16]
            return CatalogScrapeResult(
                domain=domain,
                store_url=base_url,
                scanned_at=scanned_at,
                products=fallback_products,
                collections_count=collections_count,
                source="sitemap_fallback",
                raw_hash=raw_hash,
                error=None if fallback_products else "/products.json blocked and sitemap empty",
            )

    parsed = [parse_shopify_product(p, base_url, rank_map) for p in raw_products]
    digest_payload = [
        {"id": p.external_id, "price": p.price, "cmp": p.compare_at_price, "avail": p.available}
        for p in sorted(parsed, key=lambda item: item.external_id)
    ]
    raw_hash = hashlib.sha256(json.dumps(digest_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    return CatalogScrapeResult(
        domain=domain,
        store_url=base_url,
        scanned_at=scanned_at,
        products=parsed,
        collections_count=collections_count,
        source="products_json",
        raw_hash=raw_hash,
    )


async def _fetch_sitemap_fallback(client: httpx.AsyncClient, base_url: str) -> list[ScrapedProduct]:
    """Minimal fallback parsing /sitemap_products_1.xml when /products.json is restricted."""
    try:
        resp = await client.get(f"{base_url}/sitemap_products_1.xml")
        if resp.status_code != 200:
            return []
        root = ET.fromstring(resp.text)
    except Exception:
        return []

    products: list[ScrapedProduct] = []
    for elem in root.iter():
        if elem.tag.endswith("loc") and elem.text and "/products/" in elem.text:
            url = elem.text.strip()
            handle = url.split("/products/", 1)[1].split("?")[0].strip("/")
            if not handle:
                continue
            title = handle.replace("-", " ").title()
            products.append(
                ScrapedProduct(
                    external_id=handle,
                    handle=handle,
                    title=title,
                    product_type="Unknown (Sitemap)",
                    vendor="",
                    price=0.0,
                    compare_at_price=None,
                    available=True,
                    variants_count=1,
                    images_count=0,
                    tags=["sitemap-fallback"],
                    product_url=url,
                )
            )
            if len(products) >= 250:
                break
    return products


@dlt.resource(name="shopify_products", write_disposition="merge", primary_key="external_id")
def shopify_products_resource(products: list[ScrapedProduct], competitor_id: str) -> Iterator[dict[str, Any]]:
    """dlt-compatible resource yielding normalized product dicts for pipeline ingestion."""
    for p in products:
        yield {
            "competitor_id": competitor_id,
            "external_id": p.external_id,
            "handle": p.handle,
            "title": p.title,
            "product_type": p.product_type,
            "vendor": p.vendor,
            "price": p.price,
            "compare_at_price": p.compare_at_price,
            "available": p.available,
            "variants_count": p.variants_count,
            "images_count": p.images_count,
            "tags": ",".join(p.tags),
            "bestseller_rank": p.bestseller_rank,
            "product_url": p.product_url,
            "image_url": p.image_url,
        }
