export type AppMode = 'demo' | 'live';

export interface HealthResponse {
  status: string;
  mode: AppMode;
  version: string;
  competitors_count: number;
  products_count: number;
  events_count: number;
  active_ads_count?: number;
}

export interface TechChip {
  name: string;
  category: string;
  confidence: number;
  evidence?: string;
  first_seen_at?: string;
  last_seen_at?: string;
}

export interface CompetitorItem {
  id: string;
  domain: string;
  name: string;
  category: string;
  store_url: string;
  status: string;
  is_demo: boolean;
  created_at: string;
  last_scanned_at: string | null;
  dns_provider: string;
  ssl_issuer: string;
  hosting: string;
  theme_name: string;
  meta_page_id?: string;
  meta_country?: string;
  product_count: number;
  avg_price: number;
  median_price: number;
  on_sale_count: number;
  avg_discount_pct: number;
  collections_count: number;
  tech_count: number;
  active_ads_count?: number;
  winner_ads_count?: number;
  evergreen_ads_count?: number;
  ads_velocity_7d?: number;
  last_event_type: string | null;
  last_event_title: string | null;
  last_change_at: string | null;
  events_30d: number;
  tech_stack: TechChip[];
}

export interface ChangeEvent {
  id: string;
  competitor_id: string;
  competitor_name?: string;
  competitor_domain?: string;
  competitor_category?: string;
  event_type: string;
  severity: 'high' | 'medium' | 'low' | string;
  title: string;
  summary: string;
  entity_id?: string;
  old_value?: string;
  new_value?: string;
  diff_text?: string;
  metadata_json?: string;
  occurred_at: string;
}

export interface DashboardOverview {
  mode: AppMode;
  days: number;
  kpis: {
    tracked_stores: number;
    total_products: number;
    avg_catalog_price: number;
    active_sale_skus: number;
    avg_discount_pct: number;
    active_ads_count?: number;
    winner_ads_count?: number;
    total_events: number;
    new_launches: number;
    price_promo_moves: number;
    tech_changes: number;
    page_changes: number;
  };
  velocity: Array<{
    date: string;
    total: number;
    launches: number;
    pricing: number;
    site_tech: number;
  }>;
  recent_events: ChangeEvent[];
}

export interface PricePoint {
  date: string;
  price: number;
  compare_at: number | null;
}

export interface ProductItem {
  id: string;
  competitor_id: string;
  handle: string;
  title: string;
  product_type: string;
  price: number;
  compare_at_price: number | null;
  discount_pct: number;
  available: boolean;
  variants_count: number;
  images_count: number;
  bestseller_rank: number | null;
  review_count: number;
  restock_count: number;
  bestseller_score: number;
  first_seen_at: string;
  last_seen_at: string;
  removed_at: string | null;
  product_url: string;
  price_history: PricePoint[];
}

export interface PageDiffRow {
  type: 'equal' | 'added' | 'removed' | 'changed' | string;
  left: string;
  right: string;
}

export interface PageComparison {
  id: string;
  page_type: string;
  url: string;
  previous_scanned_at: string;
  current_scanned_at: string;
  previous_banner: string;
  current_banner: string;
  previous_hero: string;
  current_hero: string;
  side_by_side: PageDiffRow[];
}

export interface EmailItem {
  id: string;
  sender: string;
  subject: string;
  offer_percent: number | null;
  discount_code: string;
  preview_text: string;
  received_at: string;
}

export interface EmailCalendarPoint {
  date: string;
  emails_sent: number;
  max_offer_pct: number;
  subjects: string;
  discount_codes: string | null;
}

export interface PricePromoTrendPoint {
  date: string;
  competitor_id?: string;
  competitor_name?: string;
  avg_price: number;
  median_price?: number;
  product_count?: number;
  on_sale_count?: number;
  total_on_sale?: number;
  pct_on_sale: number;
  avg_discount_pct: number | null;
}

export interface TechLeaderboardItem {
  app_name: string;
  category: string;
  store_count: number;
  adoption_pct: number;
  store_names: string;
  avg_confidence: number;
}

export interface AlertRule {
  id: string;
  name: string;
  event_types: string;
  channel: string;
  enabled: boolean;
  created_at: string;
}

export interface IntegrationKeySpec {
  env: string;
  label: string;
  secret: boolean;
  placeholder: string;
  is_set: boolean;
  masked_value: string;
}

export interface IntegrationSpec {
  id: string;
  name: string;
  category: string;
  description: string;
  docs_url: string;
  how_to_get: string;
  configured: boolean;
  keys: IntegrationKeySpec[];
}

export interface SettingsResponse {
  mode: AppMode;
  app_mode: string;
  scan_cron_hour: number;
  database_path: string;
  integrations: IntegrationSpec[];
}

export type WinnerTier = 'new' | 'testing' | 'winner' | 'gold' | 'evergreen';

export interface MetaAdItem {
  id: string;
  competitor_id: string;
  competitor_name?: string;
  competitor_domain?: string;
  competitor_category?: string;
  ad_archive_id: string;
  page_id: string;
  page_name: string;
  is_active: boolean;
  display_format: string;
  body: string;
  headline: string;
  cta_text: string;
  landing_url: string;
  media_type: string;
  media_url: string;
  thumb_url: string;
  publisher_platforms: string[];
  start_date: string | null;
  end_date: string | null;
  days_running: number;
  winner_tier: WinnerTier | string;
  first_seen_at: string;
  last_seen_at: string;
  board_ids: string[];
  note?: string;
  added_at?: string;
}

export interface AdVelocityPoint {
  date: string;
  active_ad_count: number;
  new_ads_count: number;
  stopped_ads_count: number;
  winner_count: number;
  gold_count: number;
  evergreen_count: number;
}

export interface SwipeBoard {
  id: string;
  name: string;
  description: string;
  created_at: string;
  ad_count: number;
  ad_ids: string[];
  ads: MetaAdItem[];
}
