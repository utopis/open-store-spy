"""Loads the shared demo pack (fictional DTC brands + real ad creatives) for the seeder.

The pack lives in app/data/demo_pack/{brands,creatives}.json and the creative thumbnails in
web/public/creatives/*.webp. All brand names are fictional; domains use the reserved .example TLD.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

PACK_DIR = Path(__file__).resolve().parent / "data" / "demo_pack"

_DNS = ["Cloudflare", "Cloudflare", "Route 53", "Google Cloud DNS"]
_SSL = ["Google Trust Services", "Let's Encrypt", "Cloudflare Inc ECC CA-3"]
_THEMES = ["Prestige 9.2 (Custom)", "Dawn 15 (Custom)", "Impulse 7.4", "Symmetry 6.1 (Custom)", "Ride 5.3", "Broadcast 8.0"]

_HERO = {
    "apparel": ("Free shipping over $75 · 30-day wear test", "Built to move. Made to last.", "Shop Best Sellers\nStretch, breathable, sweat-wicking fabrics\nOver 38,000 five-star reviews\nFree returns & exchanges"),
    "skincare": ("Free gift with every routine · Dermatologist tested", "Clinical skincare that fits your life", "Take the 60-second skin quiz\nVisible results in 14 days or your money back\nSafe for sensitive skin"),
    "beauty": ("New drop: the viral collection is back in stock", "Everyday makeup that does the work for you", "Shop the Complete Kit & save 20%\nCruelty-free, vegan, shade-inclusive\nFree shipping over $50"),
    "wellness": ("Subscribe & save 25% on your first box", "Daily rituals that actually work", "Third-party tested, clean ingredients\nCancel or pause anytime\nOver 61,000 five-star reviews"),
    "jewelry": ("Buy 2, get the 3rd free · Waterproof & tarnish-free", "Everyday pieces you never take off", "18k gold PVD over surgical steel\nHypoallergenic & shower-safe\nLifetime warranty"),
    "home": ("Free shipping + 100-night trial", "Make your home feel like a retreat", "Hotel-quality bedding & decor\nEasy returns, no questions asked\nOver 24,000 five-star reviews"),
    "accessories": ("Free shipping on orders $50+", "Small details, big statement", "New arrivals every week\nGift-ready packaging\nHassle-free 30-day returns"),
}
_PROMO = {
    "apparel": ["SPRING SALE: 25% OFF SITEWIDE", "BUY 2 SAVE 20% ON ESSENTIALS", "VIP EARLY ACCESS: 30% OFF"],
    "skincare": ["GLOW EVENT: 20% OFF BUNDLES", "FREE FULL-SIZE WITH ROUTINES", "SUBSCRIBE & SAVE 25%"],
    "beauty": ["BOGO LIPS + FREE SHIPPING", "THE COMPLETE KIT: SAVE 20%", "VIP DROP: 25% OFF TONIGHT"],
    "wellness": ["SUBSCRIBE & SAVE 25%", "STARTER STACK: 30% OFF", "FREE SHAKER WITH FIRST ORDER"],
    "jewelry": ["BUY 2 GET 3RD FREE", "STACK & SAVE 20%", "GIFT BOX BUNDLE: 25% OFF"],
    "home": ["SEASON EVENT: UP TO 35% OFF", "FREE PILLOWS WITH SHEET SETS", "100-NIGHT TRIAL · FREE SHIPPING"],
    "accessories": ["FREE SHIPPING OVER $50", "BUY 3 SAVE 25%", "NEW DROP: 15% OFF"],
}


def load_pack_brands() -> list[dict[str, Any]]:
    brands = json.loads((PACK_DIR / "brands.json").read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for i, b in enumerate(brands):
        rng = random.Random(7000 + i)
        vertical = b["vertical"]
        prices = [p["price"] for p in b["products"]]
        scale = max(0.7, min(1.5, b["aov"] / (sum(prices) / len(prices))))
        products = [
            (p["title"], p["category"], float(round(p["price"] * scale)), int(p["units"] * rng.uniform(0.9, 1.15)), r + 1)
            for r, p in enumerate(b["products"])
        ]
        tech = [(t["name"], t["category"], t["evidence"]) for t in b["tech"]]
        extra = [t for t in tech if t[0] not in ("Shopify",)]
        tech_events = [
            (rng.randint(14, 30), "app_installed", extra[0][0], extra[0][1], f"Installed {extra[0][0]} across the storefront."),
            (rng.randint(40, 60), "app_installed", extra[-1][0], extra[-1][1], f"Rolled out {extra[-1][0]} on key templates."),
        ]
        promo_banner, hero, body = _HERO[vertical]
        promos = _PROMO[vertical]
        hero_versions = [
            (85, promo_banner, f"{b['name']}: {hero}", body),
            (42, promos[0], f"{hero} — {b['name']} Spring Edit", body + "\nNew arrivals just landed"),
            (9, promos[1] + f" · CODE: {b['slug'].split('-')[0].upper()}20", f"The {b['name']} Biggest Event of the Year", body + "\nLimited inventory · Ends Sunday"),
        ]
        out.append(
            {
                "id": b["id"],
                "domain": b["domain"],
                "name": b["name"],
                "category": b["category"],
                "dns_provider": rng.choice(_DNS),
                "ssl_issuer": rng.choice(_SSL),
                "hosting": "Shopify Edge CDN",
                "theme_name": rng.choice(_THEMES),
                "tech": tech,
                "tech_events": tech_events,
                "products": products,
                "promo_windows": [(rng.randint(55, 70), rng.randint(40, 54), rng.choice([15, 20, 25])), (rng.randint(12, 20), rng.randint(5, 11), rng.choice([20, 25, 30]))],
                "hero_versions": hero_versions,
            }
        )
    return out


def load_pack_creatives() -> dict[str, list[dict[str, Any]]]:
    creatives = json.loads((PACK_DIR / "creatives.json").read_text(encoding="utf-8"))
    by_brand: dict[str, list[dict[str, Any]]] = {}
    for c in creatives:
        by_brand.setdefault(c["brand_id"], []).append(c)
    return by_brand
