import type {
  AlertRule,
  AdVelocityPoint,
  ChangeEvent,
  CompetitorItem,
  DashboardOverview,
  EmailCalendarPoint,
  EmailItem,
  HealthResponse,
  MetaAdItem,
  PageComparison,
  PricePromoTrendPoint,
  ProductItem,
  SettingsResponse,
  SwipeBoard,
  TechChip,
  TechLeaderboardItem,
} from './types';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (Array.isArray(body?.detail)) {
        detail = body.detail
          .map((item: { msg?: string; loc?: unknown[] }) => item?.msg || JSON.stringify(item))
          .join('; ');
      } else if (body?.detail) {
        detail = String(body.detail);
      }
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<HealthResponse>('/api/health'),

  getOverview: (days = 30) => request<DashboardOverview>(`/api/dashboard/overview?days=${days}`),

  getCompetitors: (search = '', category = 'all') => {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (category && category !== 'all') params.set('category', category);
    const qs = params.toString();
    return request<{ items: CompetitorItem[]; categories: string[]; total: number }>(
      `/api/competitors${qs ? `?${qs}` : ''}`
    );
  },

  addCompetitor: (payload: {
    url: string;
    name?: string;
    category: string;
    meta_page_id?: string;
    meta_country?: string;
    scan_now: boolean;
  }) =>
    request<{ item: CompetitorItem; scan_result: unknown }>('/api/competitors', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateCompetitor: (
    id: string,
    payload: { name?: string; category?: string; meta_page_id?: string; meta_country?: string }
  ) =>
    request<{ item: CompetitorItem }>(`/api/competitors/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteCompetitor: (id: string) =>
    request<{ deleted: boolean }>(`/api/competitors/${id}`, { method: 'DELETE' }),

  scanCompetitor: (id: string) =>
    request<{ status: string; message?: string; events_created?: number; products_scraped?: number }>(
      `/api/competitors/${id}/scan`,
      { method: 'POST' }
    ),

  getCompetitorDetail: (id: string) =>
    request<{
      competitor: CompetitorItem;
      tech_stack: TechChip[];
      tech_history: ChangeEvent[];
      price_trend: PricePromoTrendPoint[];
    }>(`/api/competitors/${id}`),

  getCompetitorProducts: (
    id: string,
    opts: { search?: string; onSaleOnly?: boolean; sortBy?: string; sortDir?: string } = {}
  ) => {
    const params = new URLSearchParams();
    if (opts.search) params.set('search', opts.search);
    if (opts.onSaleOnly) params.set('on_sale_only', 'true');
    if (opts.sortBy) params.set('sort_by', opts.sortBy);
    if (opts.sortDir) params.set('sort_dir', opts.sortDir);
    return request<{ items: ProductItem[]; total: number }>(
      `/api/competitors/${id}/products?${params.toString()}`
    );
  },

  getCompetitorTimeline: (id: string, eventType = 'all', days = 90) =>
    request<{ items: ChangeEvent[]; total: number }>(
      `/api/competitors/${id}/timeline?event_type=${encodeURIComponent(eventType)}&days=${days}`
    ),

  getCompetitorPages: (id: string) =>
    request<{ snapshots: unknown[]; comparisons: PageComparison[] }>(`/api/competitors/${id}/pages`),

  getCompetitorEmails: (id: string) =>
    request<{ emails: EmailItem[]; calendar: EmailCalendarPoint[] }>(`/api/competitors/${id}/emails`),

  getEvents: (opts: {
    eventType?: string;
    competitorId?: string;
    severity?: string;
    days?: number;
    search?: string;
  }) => {
    const params = new URLSearchParams();
    if (opts.eventType) params.set('event_type', opts.eventType);
    if (opts.competitorId) params.set('competitor_id', opts.competitorId);
    if (opts.severity) params.set('severity', opts.severity);
    if (opts.days) params.set('days', String(opts.days));
    if (opts.search) params.set('search', opts.search);
    return request<{ items: ChangeEvent[]; total: number }>(`/api/events?${params.toString()}`);
  },

  getPricePromo: (days = 90, competitorId = 'all') =>
    request<{
      days: number;
      global_daily: PricePromoTrendPoint[];
      per_store: PricePromoTrendPoint[];
      promo_events: ChangeEvent[];
    }>(`/api/analytics/price-promo?days=${days}&competitor_id=${encodeURIComponent(competitorId)}`),

  getTechLeaderboard: (category = 'all', search = '') => {
    const params = new URLSearchParams();
    if (category && category !== 'all') params.set('category', category);
    if (search) params.set('search', search);
    return request<{
      items: TechLeaderboardItem[];
      categories: string[];
      recent_swaps: ChangeEvent[];
    }>(`/api/analytics/tech-leaderboard?${params.toString()}`);
  },

  getAlerts: () =>
    request<{
      rules: AlertRule[];
      channels_configured: { slack: boolean; email: boolean; webhook: boolean };
      digest_preview: {
        window_days: number;
        total_events: number;
        by_type: Array<{ event_type: string; cnt: number }>;
        highlights: ChangeEvent[];
      };
      inbound_webhook_url: string;
    }>('/api/alerts'),

  createAlertRule: (payload: { name: string; event_types: string[]; channel: string; enabled: boolean }) =>
    request<{ rule: AlertRule }>('/api/alerts', { method: 'POST', body: JSON.stringify(payload) }),

  updateAlertRule: (id: string, payload: { enabled?: boolean }) =>
    request<{ rule: AlertRule }>(`/api/alerts/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  deleteAlertRule: (id: string) =>
    request<{ deleted: boolean }>(`/api/alerts/${id}`, { method: 'DELETE' }),

  pollMailpit: () =>
    request<{ ingested: number; configured: boolean; message: string }>('/api/alerts/poll-mailpit', {
      method: 'POST',
    }),

  getSettings: () => request<SettingsResponse>('/api/settings'),

  saveSettings: (values: Record<string, string>) =>
    request<{ saved: boolean; updated_keys: string[]; mode: 'demo' | 'live' }>('/api/settings', {
      method: 'POST',
      body: JSON.stringify({ values }),
    }),

  resetDemo: () => request<{ reset: boolean }>('/api/demo/reset', { method: 'POST' }),

  // Meta Ad Library, Velocity & Swipe Boards
  getCompetitorAds: (
    id: string,
    opts: { tier?: string; format?: string; status?: string; search?: string; sort?: string } = {}
  ) => {
    const params = new URLSearchParams();
    if (opts.tier && opts.tier !== 'all') params.set('tier', opts.tier);
    if (opts.format && opts.format !== 'all') params.set('format', opts.format);
    if (opts.status && opts.status !== 'all') params.set('status', opts.status);
    if (opts.search) params.set('search', opts.search);
    if (opts.sort) params.set('sort', opts.sort);
    const qs = params.toString();
    return request<{
      items: MetaAdItem[];
      total: number;
      summary: { total: number; active: number; winners: number; gold: number; evergreen: number };
      meta_page_id: string;
      meta_country: string;
    }>(`/api/competitors/${id}/ads${qs ? `?${qs}` : ''}`);
  },

  syncCompetitorAds: (id: string) =>
    request<{
      status: string;
      message?: string;
      ads_synced?: number;
      active_ads?: number;
      new_ads?: number;
      stopped_ads?: number;
    }>(`/api/competitors/${id}/ads/sync`, { method: 'POST' }),

  getCompetitorAdVelocity: (id: string, days = 90) =>
    request<{ items: AdVelocityPoint[]; days: number }>(`/api/competitors/${id}/ad-velocity?days=${days}`),

  getAllAds: (
    opts: {
      competitorId?: string;
      tier?: string;
      format?: string;
      status?: string;
      search?: string;
      sort?: string;
    } = {}
  ) => {
    const params = new URLSearchParams();
    if (opts.competitorId && opts.competitorId !== 'all') params.set('competitor_id', opts.competitorId);
    if (opts.tier && opts.tier !== 'all') params.set('tier', opts.tier);
    if (opts.format && opts.format !== 'all') params.set('format', opts.format);
    if (opts.status) params.set('status', opts.status);
    if (opts.search) params.set('search', opts.search);
    if (opts.sort) params.set('sort', opts.sort);
    const qs = params.toString();
    return request<{
      items: MetaAdItem[];
      total: number;
      summary: { active: number; winners: number; gold: number; evergreen: number };
    }>(`/api/ads${qs ? `?${qs}` : ''}`);
  },

  getBoards: () => request<{ items: SwipeBoard[]; total: number }>('/api/boards'),

  createBoard: (payload: { name: string; description?: string }) =>
    request<{ item: SwipeBoard }>('/api/boards', { method: 'POST', body: JSON.stringify(payload) }),

  deleteBoard: (boardId: string) =>
    request<{ deleted: boolean }>(`/api/boards/${boardId}`, { method: 'DELETE' }),

  saveAdToBoard: (boardId: string, adId: string, note = '') =>
    request<{ saved: boolean; action: string }>(`/api/boards/${boardId}/ads`, {
      method: 'POST',
      body: JSON.stringify({ ad_id: adId, note }),
    }),

  removeAdFromBoard: (boardId: string, adId: string) =>
    request<{ removed: boolean }>(`/api/boards/${boardId}/ads/${adId}`, { method: 'DELETE' }),
};

export function formatRelativeDate(iso: string | null | undefined): string {
  if (!iso) return 'Never';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  const diffMs = Date.now() - dt.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 30) return `${diffDays}d ago`;
  return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

export function formatDateShort(iso: string | null | undefined): string {
  if (!iso) return '—';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}
