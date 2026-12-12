"""Deterministic 90-day DTC jewelry & beauty demo dataset generator.

Run directly via: `python -m app.seed` (or `--reset` to wipe and regenerate).
Uses fictional `.example` domains and never makes any outbound network requests.
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from statistics import median
from typing import Any

from app.collectors.page_watcher import build_unified_diff, compute_content_hash
from app.db import Database, get_db
from app.sql_runner import run_sql_models

DEMO_BRANDS: list[dict[str, Any]] = [
    {
        "id": "comp-aurelia",
        "domain": "aurelia-atelier.example",
        "name": "Aurelia Atelier",
        "category": "Demi-Fine Jewelry",
        "dns_provider": "Cloudflare",
        "ssl_issuer": "Google Trust Services",
        "hosting": "Shopify Edge CDN",
        "theme_name": "Prestige 9.2 (Custom)",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Attentive", "Email & SMS", "script:cdn.attn.tv"),
            ("Okendo", "Reviews & UGC", "script:cdn-static.okendo.io"),
            ("Gorgias", "Support & CX", "script:config.gorgias.chat"),
            ("Triple Whale", "Attribution & Analytics", "html:TriplePixel"),
            ("Elevar", "Attribution & Analytics", "script:getelevar.com"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("TikTok Pixel", "Ad Pixels", "script:analytics.tiktok.com"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Rebuy", "CRO & Upsell", "script:cdn.rebuyengine.com"),
            ("Replo", "Page Builders", "html:replocdn.com"),
            ("Shop Pay", "Payments & Loyalty", "html:shop-pay-installments"),
        ],
        "tech_events": [
            (18, "app_installed", "Okendo", "Reviews & UGC", "Migrated reviews from Loox to Okendo for UGC attribute filtering."),
            (18, "app_removed", "Loox", "Reviews & UGC", "Removed legacy Loox widget after Okendo cutover."),
            (46, "app_installed", "Replo", "Page Builders", "Launched dedicated advertorial landing pages on Replo."),
        ],
        "products": [
            ("18k Vermeil Herringbone Chain", "Necklaces", 128.0, 214, 1),
            ("Solitaire Pavé Huggie Hoops", "Earrings", 88.0, 189, 2),
            ("Sculpted Dome Signet Ring", "Rings", 96.0, 146, 3),
            ("Freshwater Pearl Drop Studs", "Earrings", 78.0, 132, 4),
            ("Tennis Bracelet — Lab Diamond", "Bracelets", 245.0, 118, 5),
            ("Layered Paperclip Necklace Set", "Bundles", 198.0, 94, 6),
            ("Croissant Twist Band", "Rings", 74.0, 88, 7),
            ("Emerald Cut Pendant Necklace", "Necklaces", 142.0, 76, 8),
            ("Cuff Stack Trio (Gold)", "Bracelets", 164.0, 69, 9),
            ("Waterproof Figaro Anklet", "Anklets", 62.0, 54, 10),
            ("Micro Pavé Ear Cuff", "Earrings", 58.0, 49, 11),
            ("Engravable Medallion Charm", "Charms", 112.0, 41, 12),
            ("Satin Velvet Travel Case", "Accessories", 48.0, 37, 13),
            ("Minimalist Snake Chain", "Necklaces", 104.0, 33, 14),
            ("Chunky Molten Hoops", "Earrings", 92.0, 28, 15),
            ("Dainty Birthstone Stacking Ring", "Rings", 68.0, 22, 16),
            ("Heirloom Locket Necklace", "Necklaces", 158.0, 19, 17),
            ("Baguette Eternity Band", "Rings", 136.0, 15, 18),
        ],
        "promo_windows": [(58, 63, 20), (14, 19, 25)],
        "hero_versions": [
            (
                85,
                "FREE EXPRESS SHIPPING OVER $125 · LIFETIME TARNISH WARRANTY",
                "Everyday 18k Gold Vermeil Built to Live In",
                "Shop Bestsellers\nWaterproof, Sweatproof & Hypoallergenic\nOver 42,000 Five-Star Reviews\n30-Day Hassle-Free Exchanges",
            ),
            (
                42,
                "SPRING VAULT: BUY 2 PIECES, GET 20% OFF YOUR STACK",
                "The Golden Hour Stack Collection Is Here",
                "Build Your Custom 3-Piece Stack & Save 20%\nHand-Finished 18k Gold Vermeil over Recycled Sterling Silver\nComplimentary Velvet Travel Case on Orders $175+",
            ),
            (
                9,
                "VIP EARLY ACCESS: 25% OFF SITEWIDE · CODE: AURELIA25",
                "Our Biggest Archive Event of the Year",
                "25% Off Every Chain, Ring & Hoop — Limited Inventory\nFree Express 2-Day Shipping Over $100\nNew Launch: Sculpted Heirloom Capsules Now Live",
            ),
        ],
    },
    {
        "id": "comp-velour",
        "domain": "velour-botanicals.example",
        "name": "Velour Botanicals",
        "category": "Clean Skincare",
        "dns_provider": "Cloudflare",
        "ssl_issuer": "Let's Encrypt",
        "hosting": "Shopify Edge CDN",
        "theme_name": "Dawn 15 (Headless Sections)",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Postscript", "Email & SMS", "script:sdk.postscript.io"),
            ("Yotpo", "Reviews & UGC", "script:staticw2.yotpo.com"),
            ("Recharge", "Subscriptions", "script:static.rechargecdn.com"),
            ("Gorgias", "Support & CX", "script:config.gorgias.chat"),
            ("Northbeam", "Attribution & Analytics", "script:j.northbeam.io"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("TikTok Pixel", "Ad Pixels", "script:analytics.tiktok.com"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Intelligems", "CRO & Upsell", "script:cdn.intelligems.io"),
            ("Rebuy", "CRO & Upsell", "script:cdn.rebuyengine.com"),
            ("Shop Pay", "Payments & Loyalty", "html:shop-pay-installments"),
        ],
        "tech_events": [
            (29, "app_installed", "Intelligems", "CRO & Upsell", "Added Intelligems price and shipping threshold split-testing."),
            (61, "app_installed", "Northbeam", "Attribution & Analytics", "Installed Northbeam multi-touch attribution pixel."),
        ],
        "products": [
            ("Barrier Cloud Ceramide Cream", "Moisturizers", 54.0, 412, 1),
            ("Dew Drop Peptide Essence", "Serums", 62.0, 356, 2),
            ("Rosehip Squalane Cleansing Balm", "Cleansers", 38.0, 284, 3),
            ("Complete Glass Skin 3-Step Kit", "Bundles", 124.0, 241, 4),
            ("Bakuchiol Night Renewal Oil", "Oils", 68.0, 198, 5),
            ("Niacinamide 10% Pore Refining Drops", "Serums", 46.0, 174, 6),
            ("Mineral Silk SPF 40 Fluid", "Sun Care", 42.0, 165, 7),
            ("Plumping Lip Peptide Treatment", "Lip Care", 26.0, 152, 8),
            ("Matcha Enzyme Polish Mask", "Masks", 48.0, 119, 9),
            ("Soothing Oat Mist Toner", "Toners", 34.0, 96, 10),
            ("Caffeine Depuff Eye Gel", "Eye Care", 44.0, 88, 11),
            ("Hydra-Sleep Overnight Mask", "Masks", 56.0, 74, 12),
            ("Refill Pod — Barrier Cloud Cream", "Refills", 44.0, 62, 13),
            ("Sculpting Rose Quartz Gua Sha", "Tools", 32.0, 51, 14),
            ("Travel Discovery Minis Set", "Bundles", 49.0, 45, 15),
            ("Calm Barrier Body Serum", "Body", 52.0, 31, 16),
        ],
        "promo_windows": [(71, 75, 15), (21, 25, 20), (3, 7, 20)],
        "hero_versions": [
            (
                84,
                "SUBSCRIBE & SAVE 15% + FREE MINI CLEANSER ON ORDERS $65+",
                "Clinically Proven Barrier Repair Without the Irritation",
                "Dermatologist-Tested Botanical Formulas\n94% Saw Visibly Calmer Skin in 14 Days\n60-Day Empty Bottle Guarantee",
            ),
            (
                24,
                "GLOW EVENT: 20% OFF BUNDLES + FREE SHIPPING $50+ · CODE: VELOUR20",
                "Your 3-Step Glass Skin Routine, Simplified",
                "Save 20% on the Complete Glass Skin Kit\nNew: Refillable Barrier Cloud Pods Now 18% Less Plastic\nSubscribe & Unlock Free Gifts Every 3rd Box",
            ),
        ],
    },
    {
        "id": "comp-solstice",
        "domain": "solstice-gems.example",
        "name": "Solstice Gems",
        "category": "Waterproof Gold Jewelry",
        "dns_provider": "Cloudflare",
        "ssl_issuer": "Google Trust Services",
        "hosting": "Shopify Edge CDN",
        "theme_name": "Impulse 7.5",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Postscript", "Email & SMS", "script:sdk.postscript.io"),
            ("Judge.me", "Reviews & UGC", "script:cdn.judge.me"),
            ("Gorgias", "Support & CX", "script:config.gorgias.chat"),
            ("Triple Whale", "Attribution & Analytics", "html:TriplePixel"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("TikTok Pixel", "Ad Pixels", "script:analytics.tiktok.com"),
            ("Pinterest Tag", "Ad Pixels", "script:s.pinimg.com"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Rebuy", "CRO & Upsell", "script:cdn.rebuyengine.com"),
            ("Afterpay", "Payments & Loyalty", "script:static.afterpay.com"),
            ("Smile.io", "Payments & Loyalty", "script:js.smile.io"),
        ],
        "tech_events": [
            (11, "app_installed", "Rebuy", "CRO & Upsell", "Added Rebuy Smart Cart with tiered free gift progress bar."),
            (52, "app_installed", "Pinterest Tag", "Ad Pixels", "Expanded paid acquisition to Pinterest Shopping ads."),
        ],
        "products": [
            ("Ocean-Proof Rope Chain", "Necklaces", 68.0, 318, 1),
            ("Tarnish-Free Chunky Hoops", "Earrings", 52.0, 276, 2),
            ("Sunburst Coin Pendant", "Necklaces", 74.0, 204, 3),
            ("Everyday Stackable Band Set (3)", "Rings", 84.0, 178, 4),
            ("Liquid Gold Snake Bracelet", "Bracelets", 58.0, 142, 5),
            ("Poolside Pearl Anklet", "Anklets", 48.0, 115, 6),
            ("Minimalist Box Chain", "Necklaces", 64.0, 102, 7),
            ("Braided Dome Ring", "Rings", 54.0, 89, 8),
            ("Celestial Star Stud Trio", "Earrings", 46.0, 77, 9),
            ("Build-Your-Own 4-Piece Bundle", "Bundles", 185.0, 68, 10),
            ("Wave Cuff Bracelet", "Bracelets", 62.0, 56, 11),
            ("Double Hoop Ear Crawler", "Earrings", 49.0, 44, 12),
            ("Zodiac Waterproof Medallion", "Necklaces", 72.0, 39, 13),
            ("Gemstone Bezel Ring", "Rings", 66.0, 31, 14),
            ("Magnetic Clasp Extender", "Accessories", 22.0, 27, 15),
            ("Holiday Sparkle Tennis Choker", "Necklaces", 118.0, 21, 16),
        ],
        "promo_windows": [(45, 50, 25), (6, 11, 30)],
        "hero_versions": [
            (
                80,
                "BUY 2 GET 1 FREE ON ALL WATERPROOF GOLD · NO CODE NEEDED",
                "Shower, Swim & Sweat in 18k PVD Gold",
                "Zero Green Skin. Guaranteed For Life.\nFree Shipping Over $75\n100,000+ Happy Customers",
            ),
            (
                10,
                "FLASH SALE: 30% OFF BUNDLES + FREE PEARL ANKLET AT $120",
                "The Waterproof Gold Edit — Built For Every Day",
                "Limited-Time 30% Off Curated Bundles\nLifetime Color Warranty Included\nFast 2-Day US Dispatch",
            ),
        ],
    },
    {
        "id": "comp-lumina",
        "domain": "lumina-derma.example",
        "name": "Lumina Derma",
        "category": "Clinical Beauty",
        "dns_provider": "Route53",
        "ssl_issuer": "Amazon Trust Services",
        "hosting": "Shopify Plus Edge",
        "theme_name": "Lumina Custom OS 2.0",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Attentive", "Email & SMS", "script:cdn.attn.tv"),
            ("Okendo", "Reviews & UGC", "script:cdn-static.okendo.io"),
            ("Skio", "Subscriptions", "script:cdn.skio.com"),
            ("Gorgias", "Support & CX", "script:config.gorgias.chat"),
            ("Triple Whale", "Attribution & Analytics", "html:TriplePixel"),
            ("Elevar", "Attribution & Analytics", "script:getelevar.com"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("TikTok Pixel", "Ad Pixels", "script:analytics.tiktok.com"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Microsoft Clarity", "CRO & Heatmaps", "script:clarity.ms/tag"),
            ("Intelligems", "CRO & Upsell", "script:cdn.intelligems.io"),
            ("Replo", "Page Builders", "html:replocdn.com"),
            ("Klarna", "Payments & Loyalty", "script:x.klarnacdn.net"),
        ],
        "tech_events": [
            (22, "app_installed", "Skio", "Subscriptions", "Migrated subscription portal to Skio passwordless login."),
            (22, "app_removed", "Recharge", "Subscriptions", "Retired Recharge checkout widget."),
            (37, "app_installed", "Microsoft Clarity", "CRO & Heatmaps", "Added Clarity session replay for PDP conversion audits."),
        ],
        "products": [
            ("Retinaldehyde 0.1% Clinical Serum", "Treatments", 86.0, 510, 1),
            ("Triple Lipid Peptide Cream", "Moisturizers", 78.0, 428, 2),
            ("20% Vitamin C + Ferulic Brightener", "Serums", 74.0, 389, 3),
            ("Complete AM/PM Clinical Regimen", "Bundles", 210.0, 312, 4),
            ("Azelaic Acid 12% Redness Emulsion", "Treatments", 58.0, 265, 5),
            ("Exosome Firming Eye Concentrate", "Eye Care", 82.0, 204, 6),
            ("BHA + PHA Resurfacing Peel Pads", "Exfoliants", 52.0, 182, 7),
            ("Invisible Peptide SPF 50 Serum", "Sun Care", 48.0, 169, 8),
            ("Microneedle Dark Spot Patches", "Treatments", 38.0, 144, 9),
            ("pH-Balanced Amino Gel Cleanser", "Cleansers", 36.0, 128, 10),
            ("LED Red Light Therapy Wand", "Devices", 195.0, 114, 11),
            ("Neck & Décolleté Firming Complex", "Treatments", 88.0, 92, 12),
            ("Post-Procedure Recovery Balm", "Moisturizers", 64.0, 77, 13),
            ("Clinical Starter Discovery Kit", "Bundles", 68.0, 64, 14),
            ("Hyaluronic Multi-Weight Booster", "Serums", 62.0, 53, 15),
            ("Silk Pillowcase (22 Momme)", "Accessories", 75.0, 41, 16),
        ],
        "promo_windows": [(52, 56, 15), (17, 21, 20)],
        "hero_versions": [
            (
                82,
                "DERMATOLOGIST-FORMULATED · FREE CLINICAL CONSULT WITH EVERY REGIMEN",
                "Prescription-Grade Results. Zero Prescription Hassle.",
                "Clinical Trial Proven in 28 Days\nSave 20% With Skio Auto-Replenish\nFSA / HSA Eligible on Select Kits",
            ),
            (
                18,
                "FRIENDS & FAMILY: 20% OFF + FREE MINI EYE CONCENTRATE ($38 VALUE)",
                "Clinical Actives Engineered For Sensitive Skin",
                "Use Code LUMINA20 at Checkout — Ends Sunday\nNew: Exosome Firming Eye Concentrate Back In Stock\nFree 2-Day Shipping on Orders $100+",
            ),
        ],
    },
    {
        "id": "comp-maris",
        "domain": "maris-pearl.example",
        "name": "Maris & Pearl",
        "category": "Coastal Fine Jewelry",
        "dns_provider": "Cloudflare",
        "ssl_issuer": "Google Trust Services",
        "hosting": "Shopify Edge CDN",
        "theme_name": "Symmetry 7.1",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Loox", "Reviews & UGC", "script:loox.io/widget"),
            ("Zendesk", "Support & CX", "script:static.zdassets.com"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("Pinterest Tag", "Ad Pixels", "script:s.pinimg.com"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Shogun", "Page Builders", "script:lib.getshogun.com"),
            ("Shop Pay", "Payments & Loyalty", "html:shop-pay-installments"),
            ("LoyaltyLion", "Payments & Loyalty", "script:sdk.loyaltylion.net"),
        ],
        "tech_events": [
            (33, "app_installed", "LoyaltyLion", "Payments & Loyalty", "Launched Pearl Club VIP tier & points redemption."),
        ],
        "products": [
            ("Baroque Pearl Collar Necklace", "Necklaces", 188.0, 164, 1),
            ("14k Solid Gold Mini Pearl Studs", "Earrings", 165.0, 148, 2),
            ("Keshi Pearl Drop Huggies", "Earrings", 118.0, 129, 3),
            ("Bridal Pearl Hair Pin Trio", "Hair", 82.0, 96, 4),
            ("Coastal Shell Charm Bracelet", "Bracelets", 94.0, 84, 5),
            ("Tahitian Pearl Solitaire Ring", "Rings", 220.0, 72, 6),
            ("Silk Cord Floating Pearl Choker", "Necklaces", 98.0, 68, 7),
            ("Mother of Pearl Signet Ring", "Rings", 132.0, 57, 8),
            ("Pearl & Diamond Station Bracelet", "Bracelets", 265.0, 49, 9),
            ("Fine Cable Chain Anklet", "Anklets", 78.0, 41, 10),
            ("Bridal Suite 3-Piece Gift Set", "Bundles", 295.0, 36, 11),
            ("Linen Jewelry Roll", "Accessories", 54.0, 29, 12),
            ("Interchangeable Pearl Drops", "Charms", 64.0, 24, 13),
            ("Sculpted Wave Ear Cuff", "Earrings", 72.0, 18, 14),
        ],
        "promo_windows": [(39, 43, 15)],
        "hero_versions": [
            (
                78,
                "COMPLIMENTARY GIFT WRAPPING & HANDWRITTEN NOTE ON EVERY ORDER",
                "Ethically Sourced Freshwater Pearls, Crafted For Modern Heirlooms",
                "Small-Batch Artisanal Jewelry\nFree Insured Shipping Over $150\n1-Year Craftsmanship Guarantee",
            ),
            (
                35,
                "NEW: JOIN PEARL CLUB & EARN $20 TOWARD YOUR NEXT ORDER",
                "The Coastal Heirloom Collection — Back In Stock",
                "Hand-Matched Baroque & Keshi Pearls\nComplimentary Luxury Gift Box Included\nShop Bridal & Everyday Signatures",
            ),
        ],
    },
    {
        "id": "comp-kora",
        "domain": "kora-glow.example",
        "name": "Kora Glow",
        "category": "Barrier Repair Skincare",
        "dns_provider": "Cloudflare",
        "ssl_issuer": "Let's Encrypt",
        "hosting": "Shopify Edge CDN",
        "theme_name": "Horizon Custom",
        "tech": [
            ("Shopify", "Ecommerce Platform", "header:x-shopid"),
            ("Klaviyo", "Email & SMS", "script:static.klaviyo.com"),
            ("Attentive", "Email & SMS", "script:cdn.attn.tv"),
            ("Judge.me", "Reviews & UGC", "script:cdn.judge.me"),
            ("Recharge", "Subscriptions", "script:static.rechargecdn.com"),
            ("Gorgias", "Support & CX", "script:config.gorgias.chat"),
            ("Triple Whale", "Attribution & Analytics", "html:TriplePixel"),
            ("Meta Pixel", "Ad Pixels", "script:fbevents.js"),
            ("TikTok Pixel", "Ad Pixels", "script:analytics.tiktok.com"),
            ("Snap Pixel", "Ad Pixels", "script:sc-static.net"),
            ("GA4", "Attribution & Analytics", "script:gtag/js?id=G-"),
            ("Aftersell", "CRO & Upsell", "script:aftersell.app"),
            ("GemPages", "Page Builders", "script:gempages.net"),
            ("Shop Pay", "Payments & Loyalty", "html:shop-pay-installments"),
        ],
        "tech_events": [
            (15, "app_installed", "Aftersell", "CRO & Upsell", "Added post-purchase one-click upsell funnels on Thank You page."),
            (41, "app_installed", "Snap Pixel", "Ad Pixels", "Launched Snapchat conversion tracking for Gen-Z SKU drops."),
        ],
        "products": [
            ("Milky Ceramide Glaze Toner", "Toners", 36.0, 392, 1),
            ("Snail + Peptide Plump Serum", "Serums", 44.0, 338, 2),
            ("Cloud Whip Barrier Moisturizer", "Moisturizers", 42.0, 294, 3),
            ("Glazed Donut Trio Bundle", "Bundles", 98.0, 261, 4),
            ("SPF 45 Dewy Priming Drops", "Sun Care", 38.0, 215, 5),
            ("Berry Peptide Overnight Lip Mask", "Lip Care", 24.0, 198, 6),
            ("Centella Calming Sheet Mask (5-Pack)", "Masks", 28.0, 164, 7),
            ("Gentle Oat Milk Jelly Cleanser", "Cleansers", 30.0, 148, 8),
            ("Pimple Hydrocolloid Stars (36ct)", "Treatments", 18.0, 134, 9),
            ("Squalane Glow Body Oil", "Body", 46.0, 102, 10),
            ("Cooling Cryo Facial Globes", "Tools", 34.0, 78, 11),
            ("Mini Glaze Starter Pouch", "Bundles", 45.0, 66, 12),
            ("Hydrating Setting Mist", "Toners", 29.0, 54, 13),
            ("Niacinamide Glow Drops", "Serums", 40.0, 48, 14),
            ("Barrier Repair Hand Balm", "Body", 22.0, 35, 15),
        ],
        "promo_windows": [(65, 69, 20), (26, 30, 15), (4, 8, 25)],
        "hero_versions": [
            (
                86,
                "FREE MINI LIP MASK ON ORDERS $55+ · TIKTOK VIRAL GLAZE TONER IN STOCK",
                "Dewy, Resilient Skin in 3 Effortless Steps",
                "Barrier-First Formulas for Reactive Skin\n4.9 Stars Across 18,000+ Verified Reviews\nSubscribe & Save 15% Always",
            ),
            (
                7,
                "GLOW DROP: 25% OFF SITEWIDE + FREE POUCH AT $75 · CODE: GLOW25",
                "Get the Glazed Barrier Routine — 25% Off This Week",
                "Our #1 Milky Ceramide Toner Is Back After 3 Sellouts\nBundle & Save Up to 35% During Glow Drop\nFree Shipping Over $45",
            ),
        ],
    },
]

EMAIL_TEMPLATES = [
    ("VIP Early Access: {pct}% off starts tonight", "VIP{pct}"),
    ("Back in stock: Our #1 bestseller won't last", ""),
    ("48 Hours Only — Take {pct}% off your routine", "FLASH{pct}"),
    ("Just Dropped: Meet our newest limited capsule", ""),
    ("Last call for {pct}% off + free express shipping", "SAVE{pct}"),
    ("Why 10,000+ customers switched this month", ""),
    ("Friends & Family: {pct}% off sitewide", "FF{pct}"),
    ("Your weekend treat: Free gift on orders $100+", ""),
]


def _slugify(text: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")


def seed_demo_data(db: Database, reset: bool = False) -> dict[str, int]:
    """Populate the database with a deterministic 90-day DTC demo dataset."""
    if reset:
        db.clear_all_data()
    else:
        existing = db.fetch_one("SELECT COUNT(*) AS cnt FROM competitors")
        if existing and int(existing["cnt"]) > 0:
            run_sql_models(db)
            return {"competitors": int(existing["cnt"]), "seeded": 0}

    rng = random.Random(20260401)
    now = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    days_total = 90

    total_products = 0
    total_events = 0
    total_emails = 0

    catalog_snap_rows: list[tuple[Any, ...]] = []
    price_hist_rows: list[tuple[Any, ...]] = []
    event_rows: list[tuple[Any, ...]] = []
    email_rows: list[tuple[Any, ...]] = []

    for brand in DEMO_BRANDS:
        cid = brand["id"]
        created_at = now - timedelta(days=days_total)
        db.execute(
            """
            INSERT INTO competitors
                (id, domain, name, category, store_url, status, is_demo, created_at, last_scanned_at,
                 dns_provider, ssl_issuer, hosting, theme_name, changedetection_watch_ids)
            VALUES (?, ?, ?, ?, ?, 'active', TRUE, ?, ?, ?, ?, ?, ?, '[]')
            """,
            [
                cid,
                brand["domain"],
                brand["name"],
                brand["category"],
                f"https://{brand['domain']}",
                created_at,
                now - timedelta(hours=rng.randint(1, 6)),
                brand["dns_provider"],
                brand["ssl_issuer"],
                brand["hosting"],
                brand["theme_name"],
            ],
        )

        # Current tech stack + snapshot
        tech_dicts = []
        for app_name, cat, evidence in brand["tech"]:
            first_seen = now - timedelta(days=rng.randint(40, 88))
            tech_dicts.append({"name": app_name, "category": cat, "confidence": 0.96, "evidence": evidence})
            db.execute(
                """
                INSERT INTO competitor_tech_current
                    (competitor_id, app_name, category, confidence, evidence, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, 0.96, ?, ?, ?)
                """,
                [cid, app_name, cat, evidence, first_seen, now],
            )
        db.execute(
            "INSERT INTO tech_snapshots (id, competitor_id, scanned_at, detected_apps_json) VALUES (?, ?, ?, ?)",
            [f"tech-{cid}-latest", cid, now, json.dumps(tech_dicts)],
        )

        # Tech change events
        for days_ago, ev_type, app_name, cat, summary in brand["tech_events"]:
            occ = now - timedelta(days=days_ago, hours=rng.randint(1, 8))
            event_rows.append(
                (
                    f"ev-tech-{cid}-{days_ago}-{_slugify(app_name)}",
                    cid,
                    ev_type,
                    "high" if ev_type == "app_installed" else "medium",
                    f"{'Installed' if ev_type == 'app_installed' else 'Removed'} {app_name} ({cat})",
                    summary,
                    app_name,
                    "Not installed" if ev_type == "app_installed" else app_name,
                    app_name if ev_type == "app_installed" else "Removed",
                    "",
                    json.dumps({"category": cat}),
                    occ,
                )
            )
            total_events += 1

        # Page snapshots + page_changed diffs
        prev_snap: dict[str, str] | None = None
        for idx, (days_ago, promo_banner, hero_text, body_lines) in enumerate(brand["hero_versions"]):
            snap_ts = now - timedelta(days=days_ago, hours=3)
            clean_text = f"{promo_banner}\n{hero_text}\n{body_lines}"
            c_hash = compute_content_hash(clean_text)
            db.execute(
                """
                INSERT INTO page_snapshots
                    (id, competitor_id, page_type, url, scanned_at, content_hash, title, hero_text, promo_banner, clean_text)
                VALUES (?, ?, 'homepage', ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    f"page-{cid}-{idx}",
                    cid,
                    f"https://{brand['domain']}/",
                    snap_ts,
                    c_hash,
                    f"{brand['name']} — Official Store",
                    hero_text,
                    promo_banner,
                    clean_text,
                ],
            )
            if prev_snap is not None:
                diff_txt = build_unified_diff(prev_snap["clean_text"], clean_text, label="homepage")
                event_rows.append(
                    (
                        f"ev-page-{cid}-{idx}",
                        cid,
                        "page_changed",
                        "high",
                        "Homepage hero & offer banner updated",
                        f"Promo shifted to \"{promo_banner[:110]}\"",
                        f"https://{brand['domain']}/",
                        prev_snap["promo_banner"],
                        promo_banner,
                        diff_txt,
                        json.dumps({"page_type": "homepage"}),
                        snap_ts,
                    )
                )
                total_events += 1
            prev_snap = {"clean_text": clean_text, "promo_banner": promo_banner}

        # Products & 90-day daily price/catalog history
        prod_specs = brand["products"]
        # Pick 2 recent launches, 1 discontinued product, 2 permanent price changes
        launch_indices = {len(prod_specs) - 1, len(prod_specs) - 2}
        removed_index = len(prod_specs) - 3
        price_hike_index = 2
        price_drop_index = 5

        launch_days = {len(prod_specs) - 1: rng.randint(4, 14), len(prod_specs) - 2: rng.randint(18, 34)}
        removed_day = rng.randint(8, 22)
        price_hike_day = rng.randint(25, 45)
        price_drop_day = rng.randint(10, 24)

        product_records: list[dict[str, Any]] = []
        for idx, (title, ptype, base_price, reviews, rank) in enumerate(prod_specs):
            pid = f"prod-{cid}-{idx+1:02d}"
            handle = _slugify(title)
            first_seen_day = launch_days.get(idx, days_total)
            first_seen = now - timedelta(days=first_seen_day)
            removed_at = (now - timedelta(days=removed_day)) if idx == removed_index else None

            # Determine current price & compare_at_price
            curr_price = base_price
            if idx == price_hike_index:
                curr_price = round(base_price + 6.0, 2)
            elif idx == price_drop_index:
                curr_price = round(max(18.0, base_price - 8.0), 2)

            # Check if brand is currently in an active promo window (days_ago == 0 or <= 5)
            active_promo_pct = 0
            for p_start, p_end, pct in brand["promo_windows"]:
                if p_start <= 5 <= p_end or p_start == 0:
                    active_promo_pct = pct
            curr_compare = None
            if active_promo_pct and idx < 8 and removed_at is None:
                curr_compare = curr_price
                curr_price = round(curr_price * (1.0 - active_promo_pct / 100.0), 2)

            restocks = rng.randint(2, 6) if rank <= 5 else rng.randint(0, 3)
            variants_cnt = rng.choice([2, 3, 4, 6])
            images_cnt = rng.randint(4, 9)
            available = removed_at is None and (idx != 9 or rng.random() > 0.3)

            db.execute(
                """
                INSERT INTO products
                    (id, competitor_id, external_id, handle, title, product_type, vendor, price, compare_at_price,
                     currency, available, variants_count, images_count, tags, bestseller_rank, review_count,
                     restock_count, first_seen_at, last_seen_at, removed_at, product_url, image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'USD', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '')
                """,
                [
                    pid,
                    cid,
                    f"ext-{cid}-{idx+100}",
                    handle,
                    title,
                    ptype,
                    brand["name"],
                    curr_price,
                    curr_compare,
                    available,
                    variants_cnt,
                    images_cnt,
                    f"{ptype.lower()},bestseller" if rank <= 6 else ptype.lower(),
                    rank,
                    reviews,
                    restocks,
                    first_seen,
                    removed_at or now,
                    removed_at,
                    f"https://{brand['domain']}/products/{handle}",
                ],
            )
            total_products += 1
            product_records.append(
                {
                    "id": pid,
                    "idx": idx,
                    "title": title,
                    "ptype": ptype,
                    "base_price": base_price,
                    "first_seen_day": first_seen_day,
                    "removed_day": removed_day if idx == removed_index else None,
                    "rank": rank,
                }
            )

            # Emit product launch / removal / price change events
            if idx in launch_indices:
                event_rows.append(
                    (
                        f"ev-launch-{pid}",
                        cid,
                        "product_launched",
                        "high",
                        f"New product launched: {title}",
                        f"Added to {ptype} collection at ${base_price:.2f}.",
                        pid,
                        "",
                        f"${base_price:.2f}",
                        "",
                        json.dumps({"handle": handle, "price": base_price}),
                        first_seen,
                    )
                )
                total_events += 1
            if idx == removed_index and removed_at:
                event_rows.append(
                    (
                        f"ev-rem-{pid}",
                        cid,
                        "product_removed",
                        "low",
                        f"Product removed: {title}",
                        f"Discontinued from public catalog (previously ${base_price:.2f}).",
                        pid,
                        f"${base_price:.2f}",
                        "Removed",
                        "",
                        json.dumps({"handle": handle}),
                        removed_at,
                    )
                )
                total_events += 1
            if idx == price_hike_index:
                occ = now - timedelta(days=price_hike_day)
                new_p = base_price + 6.0
                pct = round((6.0 / base_price) * 100.0, 1)
                event_rows.append(
                    (
                        f"ev-phike-{pid}",
                        cid,
                        "price_change",
                        "medium",
                        f"Price increased on {title} (+{pct:.0f}%)",
                        f"Raised from ${base_price:.2f} to ${new_p:.2f} (margin test).",
                        pid,
                        f"${base_price:.2f}",
                        f"${new_p:.2f}",
                        "",
                        json.dumps({"delta": 6.0, "pct": pct}),
                        occ,
                    )
                )
                total_events += 1
            if idx == price_drop_index:
                occ = now - timedelta(days=price_drop_day)
                new_p = max(18.0, base_price - 8.0)
                pct = round(((base_price - new_p) / base_price) * 100.0, 1)
                event_rows.append(
                    (
                        f"ev-pdrop-{pid}",
                        cid,
                        "price_change",
                        "high",
                        f"Price dropped on {title} (-{pct:.0f}%)",
                        f"Reduced from ${base_price:.2f} to ${new_p:.2f}.",
                        pid,
                        f"${base_price:.2f}",
                        f"${new_p:.2f}",
                        "",
                        json.dumps({"delta": round(new_p - base_price, 2), "pct": pct}),
                        occ,
                    )
                )
                total_events += 1

        # Emit sale_started & sale_ended events for promo windows
        for w_idx, (w_end_ago, w_start_ago, pct) in enumerate(brand["promo_windows"]):
            # Note: promo_windows stored as (recent_end_days_ago, start_days_ago, pct) or (start, end, pct)
            start_ago = max(w_start_ago, w_end_ago)
            end_ago = min(w_start_ago, w_end_ago)
            hero_prod = product_records[0]
            event_rows.append(
                (
                    f"ev-sale-start-{cid}-{w_idx}",
                    cid,
                    "sale_started",
                    "high",
                    f"Sitewide / Hero promo started (-{pct}% off)",
                    f"Compare-at discounts applied across top SKUs including {hero_prod['title']}.",
                    hero_prod["id"],
                    f"${hero_prod['base_price']:.2f}",
                    f"${hero_prod['base_price'] * (1 - pct / 100):.2f} (-{pct}%)",
                    "",
                    json.dumps({"discount_pct": pct}),
                    now - timedelta(days=start_ago),
                )
            )
            total_events += 1
            if end_ago >= 2:
                event_rows.append(
                    (
                        f"ev-sale-end-{cid}-{w_idx}",
                        cid,
                        "sale_ended",
                        "medium",
                        f"Promo ended (-{pct}% compare-at removed)",
                        f"Catalog returned to full MSRP pricing after {start_ago - end_ago}-day promo.",
                        hero_prod["id"],
                        f"-{pct}% promo",
                        "Full MSRP",
                        "",
                        json.dumps({"discount_pct": pct}),
                        now - timedelta(days=end_ago),
                    )
                )
                total_events += 1

        # Generate 90 days of daily catalog snapshots + every-3-days product price history points
        for day_offset in range(days_total, -1, -1):
            snap_dt = now - timedelta(days=day_offset)
            promo_pct = 0
            for a, b, pct in brand["promo_windows"]:
                low_d, high_d = min(a, b), max(a, b)
                if low_d <= day_offset <= high_d:
                    promo_pct = pct
                    break

            active_prices: list[float] = []
            on_sale_cnt = 0
            discounts: list[float] = []

            for pr in product_records:
                if day_offset > pr["first_seen_day"]:
                    continue
                if pr["removed_day"] is not None and day_offset < pr["removed_day"]:
                    continue

                p_val = pr["base_price"]
                if pr["idx"] == price_hike_index and day_offset <= price_hike_day:
                    p_val += 6.0
                if pr["idx"] == price_drop_index and day_offset <= price_drop_day:
                    p_val = max(18.0, p_val - 8.0)

                cmp_val = None
                if promo_pct > 0 and pr["idx"] < 9:
                    cmp_val = round(p_val, 2)
                    p_val = round(p_val * (1.0 - promo_pct / 100.0), 2)
                    on_sale_cnt += 1
                    discounts.append(float(promo_pct))
                elif pr["idx"] in (3, 9) and day_offset % 17 < 4:
                    # Occasional bundle markdown
                    cmp_val = round(p_val, 2)
                    p_val = round(p_val * 0.90, 2)
                    on_sale_cnt += 1
                    discounts.append(10.0)

                active_prices.append(p_val)

                # Store price history every 3 days (31 points over 90 days -> fast & rich sparklines)
                if day_offset % 3 == 0 or day_offset == 0:
                    price_hist_rows.append(
                        (
                            f"ph-{pr['id']}-{day_offset}",
                            cid,
                            pr["id"],
                            snap_dt,
                            round(p_val, 2),
                            cmp_val,
                            True,
                            pr["rank"],
                        )
                    )

            avg_p = round(sum(active_prices) / len(active_prices), 2) if active_prices else 0.0
            med_p = round(float(median(active_prices)), 2) if active_prices else 0.0
            avg_disc = round(sum(discounts) / len(discounts), 1) if discounts else 0.0
            catalog_snap_rows.append(
                (
                    f"cs-{cid}-{day_offset}",
                    cid,
                    snap_dt,
                    len(active_prices),
                    avg_p,
                    med_p,
                    round(min(active_prices), 2) if active_prices else 0.0,
                    round(max(active_prices), 2) if active_prices else 0.0,
                    on_sale_cnt,
                    avg_disc,
                    rng.randint(8, 16),
                    f"hash-{cid}-{day_offset}",
                )
            )

        # Generate 90 days of newsletter emails (2–3 emails/week per brand)
        for day_offset in range(days_total, 0, -1):
            if rng.random() < 0.28:
                tmpl, code_tmpl = rng.choice(EMAIL_TEMPLATES)
                pct = rng.choice([15, 20, 25]) if "{pct}" in tmpl else None
                subject = tmpl.format(pct=pct) if pct else tmpl
                code = code_tmpl.format(pct=pct) if code_tmpl and pct else ""
                recv_dt = now - timedelta(days=day_offset, hours=rng.randint(6, 18))
                eid = f"mail-{cid}-{day_offset}"
                email_rows.append(
                    (
                        eid,
                        cid,
                        f"msg-{eid}",
                        f"hello@{brand['domain']}",
                        subject,
                        float(pct) if pct else None,
                        code,
                        f"{subject} — Shop the latest drop at {brand['name']}.",
                        json.dumps([f"https://{brand['domain']}/collections/best-sellers"]),
                        recv_dt,
                    )
                )
                total_emails += 1
                # Surface high-offer emails into unified timeline
                if pct and pct >= 20 and day_offset <= 35:
                    event_rows.append(
                        (
                            f"ev-email-{eid}",
                            cid,
                            "email_received",
                            "medium",
                            f"Promo email sent: {subject}",
                            f"Offer: {pct}% off" + (f" · Code {code}" if code else ""),
                            eid,
                            "",
                            f"{pct}% off ({code})" if code else f"{pct}% off",
                            "",
                            json.dumps({"offer_percent": pct, "discount_code": code}),
                            recv_dt,
                        )
                    )
                    total_events += 1

    # Batch inserts
    db.executemany(
        """
        INSERT INTO catalog_snapshots
            (id, competitor_id, scanned_at, product_count, avg_price, median_price, min_price, max_price, on_sale_count, avg_discount_pct, collections_count, raw_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        catalog_snap_rows,
    )
    db.executemany(
        """
        INSERT INTO product_price_history
            (id, competitor_id, product_id, recorded_at, price, compare_at_price, available, bestseller_rank)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        price_hist_rows,
    )
    db.executemany(
        """
        INSERT INTO change_events
            (id, competitor_id, event_type, severity, title, summary, entity_id, old_value, new_value, diff_text, metadata_json, occurred_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        event_rows,
    )
    db.executemany(
        """
        INSERT INTO email_events
            (id, competitor_id, message_id, sender, subject, offer_percent, discount_code, preview_text, links_json, received_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        email_rows,
    )

    # Default alert rules (placeholders ready once Slack/Resend env keys are set)
    default_rules = [
        ("rule-launches", "New Competitor Launches", "product_launched", "slack", True, now - timedelta(days=30)),
        ("rule-promos", "Flash Sales & Price Drops", "sale_started,price_change,page_changed", "slack", True, now - timedelta(days=30)),
        ("rule-tech", "Tech Stack Changes", "app_installed,app_removed", "email", True, now - timedelta(days=15)),
        ("rule-digest", "Monday Weekly Digest", "all", "email", False, now - timedelta(days=10)),
    ]
    db.executemany(
        "INSERT INTO alert_rules (id, name, event_types, channel, enabled, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        default_rules,
    )

    run_sql_models(db)
    return {
        "competitors": len(DEMO_BRANDS),
        "products": total_products,
        "events": total_events,
        "emails": total_emails,
        "seeded": 1,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed deterministic 90-day Open Trendtrack demo data.")
    parser.add_argument("--reset", action="store_true", help="Clear existing database rows before seeding.")
    args = parser.parse_args()

    db = get_db()
    stats = seed_demo_data(db, reset=args.reset or True)
    print(f"Seeded Open Trendtrack demo dataset: {stats}")


if __name__ == "__main__":
    main()
