import { useEffect, useState } from 'react';

export interface PackCreative {
  id: string;
  brand_id: string;
  brand: string;
  vertical: string;
  thumbnail: string;
  format: string;
  media_type: string;
  tags: string[];
  duration_s: number | null;
  duration_estimated?: boolean;
  headline: string;
  primary_text: string;
  hook_spoken: string;
  hook_visual: string;
  hook_mechanic: string;
  transcript: string;
  why_it_wins: string;
  structure: Array<{ t: string; beat: string }>;
  metrics: {
    days_running: number;
    spend_30d: number;
    impressions: number;
    revenue_30d: number;
    purchases: number;
    roas: number;
    cpa: number;
    ctr: number;
    hook_rate_3s: number;
    hold_rate_15s: number;
    cpm: number;
  };
}

export interface PackBrand {
  id: string;
  name: string;
  domain: string;
  category: string;
  vertical: string;
  aov: number;
  monthly_revenue: number;
  monthly_visits: number;
  monthly_orders: number;
  conversion_rate: number;
  est_monthly_ad_spend: number;
  blended_mer: number;
  returning_customer_rate: number;
  active_ads: number;
  revenue_trend_12m: number[];
  creative_ids: string[];
}

export interface DemoPack {
  creatives: Record<string, PackCreative>;
  brands: Record<string, PackBrand>;
}

let cached: Promise<DemoPack> | null = null;

export function loadDemoPack(): Promise<DemoPack> {
  if (!cached) {
    cached = Promise.all([fetch('/creatives/creatives.json'), fetch('/creatives/brands.json')])
      .then(async ([c, b]) => {
        const cr: PackCreative[] = c.ok ? await c.json() : [];
        const br: PackBrand[] = b.ok ? await b.json() : [];
        return {
          creatives: Object.fromEntries(cr.map((x) => [x.id, x])),
          brands: Object.fromEntries(br.map((x) => [x.id, x])),
        };
      })
      .catch(() => ({ creatives: {}, brands: {} }));
  }
  return cached;
}

export function useDemoPack(): DemoPack {
  const [pack, setPack] = useState<DemoPack>({ creatives: {}, brands: {} });
  useEffect(() => {
    let alive = true;
    void loadDemoPack().then((p) => alive && setPack(p));
    return () => {
      alive = false;
    };
  }, []);
  return pack;
}

/** Real creative thumbnails are served from /creatives/<id>.webp; the id keys the pack. */
export function creativeKey(thumbUrl: string | undefined | null): string | null {
  const m = /\/creatives\/(cr-\d+)\.webp$/.exec(thumbUrl ?? '');
  return m ? m[1] : null;
}

export const money = (n: number) =>
  n >= 1_000_000 ? '$' + (n / 1_000_000).toFixed(2) + 'M' : n >= 1000 ? '$' + (n / 1000).toFixed(n >= 100000 ? 0 : 1) + 'k' : '$' + Math.round(n);
export const compact = (n: number) => (n >= 1_000_000 ? (n / 1_000_000).toFixed(1) + 'M' : n >= 1000 ? (n / 1000).toFixed(n >= 100000 ? 0 : 1) + 'k' : String(n));
export const verticalLabel = (v: string) => ({ apparel: 'Apparel', skincare: 'Skincare', beauty: 'Beauty', wellness: 'Wellness', jewelry: 'Jewelry', home: 'Home', accessories: 'Accessories' } as Record<string, string>)[v] ?? v;
