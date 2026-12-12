import React, { useEffect, useState } from 'react';
import {
  ArrowLeft,
  ArrowUpDown,
  Cpu,
  Download,
  ExternalLink,
  FileDiff,
  Flame,
  Globe,
  History,
  Loader2,
  Mail,
  Package,
  RefreshCw,
  Save,
  Search,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatDateShort, formatRelativeDate } from '../api';
import { AdCard } from '../components/AdCard';
import { EVENT_TYPE_OPTIONS, EventBadge } from '../components/EventBadge';
import { Sparkline } from '../components/Sparkline';
import type {
  AdVelocityPoint,
  ChangeEvent,
  CompetitorItem,
  EmailCalendarPoint,
  EmailItem,
  MetaAdItem,
  PageComparison,
  ProductItem,
  SwipeBoard,
  TechChip,
} from '../types';

interface StoreDetailPageProps {
  competitorId: string;
  onBack: () => void;
  onDeleted: () => void;
}

type TabKey = 'products' | 'ads' | 'timeline' | 'diffs' | 'tech' | 'emails';

export const StoreDetailPage: React.FC<StoreDetailPageProps> = ({
  competitorId,
  onBack,
  onDeleted,
}) => {
  const [tab, setTab] = useState<TabKey>('products');
  const [comp, setComp] = useState<CompetitorItem | null>(null);
  const [techStack, setTechStack] = useState<TechChip[]>([]);
  const [techHistory, setTechHistory] = useState<ChangeEvent[]>([]);
  const [products, setProducts] = useState<ProductItem[]>([]);
  const [timeline, setTimeline] = useState<ChangeEvent[]>([]);
  const [comparisons, setComparisons] = useState<PageComparison[]>([]);
  const [emails, setEmails] = useState<EmailItem[]>([]);
  const [emailCal, setEmailCal] = useState<EmailCalendarPoint[]>([]);
  const [metaAds, setMetaAds] = useState<MetaAdItem[]>([]);
  const [adSummary, setAdSummary] = useState({ total: 0, active: 0, winners: 0, gold: 0, evergreen: 0 });
  const [adVelocity, setAdVelocity] = useState<AdVelocityPoint[]>([]);
  const [boards, setBoards] = useState<SwipeBoard[]>([]);
  const [adTier, setAdTier] = useState('all');
  const [adFormat, setAdFormat] = useState('all');
  const [adSearch, setAdSearch] = useState('');
  const [metaPageInput, setMetaPageInput] = useState('');
  const [savingPageId, setSavingPageId] = useState(false);
  const [syncingAds, setSyncingAds] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // Filters
  const [prodSearch, setProdSearch] = useState('');
  const [onSaleOnly, setOnSaleOnly] = useState(false);
  const [sortBy, setSortBy] = useState('bestseller_score');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [timelineFilter, setTimelineFilter] = useState('all');
  const [scanning, setScanning] = useState(false);
  const [scanMsg, setScanMsg] = useState<{ type: 'info' | 'error'; text: string } | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [detail, prodRes, tlRes, pageRes, emailRes, adsRes, velRes, boardsRes] = await Promise.all([
        api.getCompetitorDetail(competitorId),
        api.getCompetitorProducts(competitorId, {
          search: prodSearch,
          onSaleOnly,
          sortBy,
          sortDir,
        }),
        api.getCompetitorTimeline(competitorId, timelineFilter, 90),
        api.getCompetitorPages(competitorId),
        api.getCompetitorEmails(competitorId),
        api.getCompetitorAds(competitorId, { tier: adTier, format: adFormat, search: adSearch }),
        api.getCompetitorAdVelocity(competitorId, 90),
        api.getBoards(),
      ]);
      setComp(detail.competitor);
      setMetaPageInput(detail.competitor.meta_page_id ?? '');
      setTechStack(detail.tech_stack);
      setTechHistory(detail.tech_history);
      setProducts(prodRes.items);
      setTimeline(tlRes.items);
      setComparisons(pageRes.comparisons);
      setEmails(emailRes.emails);
      setEmailCal(emailRes.calendar);
      setMetaAds(adsRes.items);
      setAdSummary(adsRes.summary);
      setAdVelocity(velRes.items);
      setBoards(boardsRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load store intelligence');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, [competitorId]);

  useEffect(() => {
    void api
      .getCompetitorProducts(competitorId, { search: prodSearch, onSaleOnly, sortBy, sortDir })
      .then((r) => setProducts(r.items))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to filter products'));
  }, [prodSearch, onSaleOnly, sortBy, sortDir]);

  useEffect(() => {
    void api
      .getCompetitorTimeline(competitorId, timelineFilter, 90)
      .then((r) => setTimeline(r.items))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to filter timeline'));
  }, [timelineFilter]);

  useEffect(() => {
    void api
      .getCompetitorAds(competitorId, { tier: adTier, format: adFormat, search: adSearch })
      .then((r) => {
        setMetaAds(r.items);
        setAdSummary(r.summary);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to filter Meta ads'));
  }, [adTier, adFormat, adSearch]);

  const handleSaveMetaPageId = async () => {
    setSavingPageId(true);
    try {
      const res = await api.updateCompetitor(competitorId, { meta_page_id: metaPageInput.trim() });
      setComp(res.item);
      setScanMsg({ type: 'info', text: 'Updated Meta Page ID.' });
    } catch (err) {
      setScanMsg({ type: 'error', text: err instanceof Error ? err.message : 'Failed to update Meta Page ID' });
    } finally {
      setSavingPageId(false);
    }
  };

  const handleSyncMetaAds = async () => {
    setSyncingAds(true);
    setScanMsg(null);
    try {
      const res = await api.syncCompetitorAds(competitorId);
      setScanMsg({
        type: res.status === 'warning' || res.status === 'missing_page_id' ? 'error' : 'info',
        text: res.message || `Synced ${res.ads_synced ?? 0} Meta ads.`,
      });
      await loadAll();
    } catch (err) {
      setScanMsg({ type: 'error', text: err instanceof Error ? err.message : 'Meta ad sync failed' });
    } finally {
      setSyncingAds(false);
    }
  };

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir(sortDir === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(col);
      setSortDir('desc');
    }
  };

  const handleScan = async () => {
    setScanning(true);
    setScanMsg(null);
    try {
      const res = await api.scanCompetitor(competitorId);
      setScanMsg({
        type: res.status === 'error' ? 'error' : 'info',
        text:
          res.message ||
          `Scan complete (${res.products_scraped ?? 0} products, ${res.events_created ?? 0} changes).`,
      });
      await loadAll();
    } catch (err) {
      setScanMsg({ type: 'error', text: err instanceof Error ? err.message : 'Scan failed' });
    } finally {
      setScanning(false);
    }
  };

  const handleDelete = async () => {
    if (!comp) return;
    setDeleting(true);
    try {
      await api.deleteCompetitor(comp.id);
      onDeleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove store');
      setDeleting(false);
      setConfirmDelete(false);
    }
  };

  if (loading && !comp) {
    return (
      <div className="flex items-center justify-center py-20 text-xs text-slate-500">
        <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading store intelligence...
      </div>
    );
  }

  if (!comp) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-center space-y-3">
        <p className="text-xs text-rose-500">{error || 'Store not found.'}</p>
        <button
          onClick={onBack}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Watchlist
        </button>
      </div>
    );
  }

  const prodExportParams = new URLSearchParams();
  if (prodSearch.trim()) prodExportParams.set('search', prodSearch.trim());
  if (onSaleOnly) prodExportParams.set('on_sale_only', 'true');
  const prodExportHref = `/api/competitors/${comp.id}/products/export.csv${
    prodExportParams.toString() ? `?${prodExportParams.toString()}` : ''
  }`;
  const timelineExportHref = `/api/events/export.csv?competitor_id=${encodeURIComponent(
    comp.id
  )}&event_type=${encodeURIComponent(timelineFilter)}`;

  return (
    <div className="space-y-5">
      {/* Top Breadcrumb + Actions */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <button
            onClick={onBack}
            className="mb-2 inline-flex items-center gap-1 text-xs text-slate-500 dark:text-zinc-400 hover:text-accent"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Watchlist
          </button>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl font-semibold tracking-tight">{comp.name}</h1>
            <span className="rounded-full border border-slate-200 dark:border-obsidian-700 bg-slate-100 dark:bg-obsidian-850 px-2.5 py-0.5 font-mono text-[11px] text-slate-600 dark:text-zinc-300">
              {comp.domain}
            </span>
            <span className="rounded-full bg-accent/15 px-2.5 py-0.5 text-[11px] font-medium text-accent">
              {comp.category}
            </span>
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-4 text-[11px] text-slate-500 dark:text-zinc-400">
            <span className="inline-flex items-center gap-1">
              <Globe className="h-3 w-3" /> {comp.hosting || 'Shopify Edge'} ({comp.dns_provider || 'DNS'})
            </span>
            <span className="inline-flex items-center gap-1">
              <ShieldCheck className="h-3 w-3" /> SSL: {comp.ssl_issuer || 'Verified'}
            </span>
            <span>Theme: {comp.theme_name || 'OS 2.0'}</span>
            <span>Last scan: {formatRelativeDate(comp.last_scanned_at)}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleScan}
            disabled={scanning}
            className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${scanning ? 'animate-spin' : ''}`} />
            Scan Now
          </button>
          {confirmDelete ? (
            <div className="inline-flex items-center gap-1.5">
              <button
                onClick={handleDelete}
                disabled={deleting}
                className="rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {deleting ? 'Removing...' : 'Confirm Remove'}
              </button>
              <button
                onClick={() => setConfirmDelete(false)}
                className="rounded-lg border border-slate-200 dark:border-obsidian-700 px-2.5 py-1.5 text-xs hover:bg-slate-100 dark:hover:bg-obsidian-800"
              >
                Cancel
              </button>
            </div>
          ) : (
            <button
              onClick={() => setConfirmDelete(true)}
              aria-label="Remove store from watchlist"
              title="Remove store from watchlist"
              className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 px-2.5 py-1.5 text-xs text-rose-500 hover:bg-rose-500/10"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-500">
          {error}
        </div>
      )}

      {scanMsg && (
        <div
          className={`flex items-center justify-between rounded-lg border px-4 py-2 text-xs ${
            scanMsg.type === 'error'
              ? 'border-rose-500/30 bg-rose-500/10 text-rose-500'
              : 'border-accent/30 bg-accent/10 text-slate-800 dark:text-zinc-200'
          }`}
        >
          <span>{scanMsg.text}</span>
          <button onClick={() => setScanMsg(null)} className="ml-4 opacity-70 hover:opacity-100">
            Dismiss
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-nowrap overflow-x-auto gap-1 border-b border-slate-200 dark:border-obsidian-800">
        {(
          [
            { key: 'products', label: `Products (${products.length})`, Icon: Package },
            { key: 'ads', label: `Meta Ads & Velocity (${adSummary.active})`, Icon: Flame },
            { key: 'timeline', label: `Timeline (${timeline.length})`, Icon: History },
            { key: 'diffs', label: `Page Diffs (${comparisons.length})`, Icon: FileDiff },
            { key: 'tech', label: `Tech Stack (${techStack.length})`, Icon: Cpu },
            { key: 'emails', label: `Email Calendar (${emails.length})`, Icon: Mail },
          ] as const
        ).map(({ key, label, Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap border-b-2 px-4 py-2.5 text-xs font-medium transition ${
              tab === key
                ? 'border-accent text-accent'
                : 'border-transparent text-slate-500 dark:text-zinc-400 hover:text-slate-800 dark:hover:text-zinc-200'
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </button>
        ))}
      </div>

      {/* Tab 2: Meta Ads & Velocity */}
      {tab === 'ads' && (
        <div className="space-y-5">
          {/* Meta Page ID & Sync Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium text-slate-600 dark:text-zinc-400">Meta Page ID:</span>
              <input
                type="text"
                placeholder="Numeric Page ID"
                value={metaPageInput}
                onChange={(e) => setMetaPageInput(e.target.value)}
                className="w-44 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1 text-xs font-mono outline-none focus:border-accent"
              />
              <button
                onClick={() => void handleSaveMetaPageId()}
                disabled={savingPageId}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-obsidian-700 px-2.5 py-1 text-xs font-medium hover:border-accent"
              >
                <Save className="h-3 w-3" /> Save ID
              </button>
            </div>
            <button
              onClick={() => void handleSyncMetaAds()}
              disabled={syncingAds}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${syncingAds ? 'animate-spin' : ''}`} />
              Sync Meta Ads
            </button>
          </div>

          {/* Ad Summary KPIs + Velocity Chart */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="grid grid-cols-2 gap-3">
              {[
                { label: 'Active Ads', value: adSummary.active, tone: 'text-accent' },
                { label: 'Winners (30d+)', value: adSummary.winners, tone: 'text-indigo-400' },
                { label: 'Gold (60–89d)', value: adSummary.gold, tone: 'text-amber-400' },
                { label: 'Evergreen (90d+)', value: adSummary.evergreen, tone: 'text-emerald-400' },
              ].map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-3.5 flex flex-col justify-between"
                >
                  <span className="text-[11px] text-slate-500 dark:text-zinc-400">{stat.label}</span>
                  <span className={`mt-2 text-2xl font-bold tabular-nums ${stat.tone}`}>{stat.value}</span>
                </div>
              ))}
            </div>

            <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
              <div className="mb-2 flex items-center justify-between">
                <div>
                  <h3 className="text-xs font-semibold">Active Meta Ad Count &amp; Velocity (90d)</h3>
                  <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                    Tracks active ad volume vs. 30d+ proven winners over time
                  </p>
                </div>
              </div>
              <div className="h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={adVelocity} margin={{ top: 6, right: 8, left: -24, bottom: 0 }}>
                    <defs>
                      <linearGradient id="adVelGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis
                      dataKey="date"
                      tick={{ fontSize: 10, fill: '#71717a' }}
                      tickFormatter={(v: string) => v.slice(5)}
                    />
                    <YAxis tick={{ fontSize: 10, fill: '#71717a' }} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#111118',
                        borderColor: '#272736',
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: '#f4f4f5',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="active_ad_count"
                      name="Active Ads"
                      stroke="#6366f1"
                      strokeWidth={2}
                      fill="url(#adVelGrad)"
                    />
                    <Area
                      type="monotone"
                      dataKey="winner_count"
                      name="Winners (30d+)"
                      stroke="#10b981"
                      strokeWidth={1.5}
                      fill="none"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Ad Filters */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              {[
                { key: 'all', label: 'All' },
                { key: 'winners_plus', label: 'Winners 30d+' },
                { key: 'evergreen', label: 'Evergreen 90d+' },
                { key: 'gold', label: 'Gold 60d+' },
                { key: 'testing', label: 'Testing' },
                { key: 'new', label: 'New' },
              ].map((t) => (
                <button
                  key={t.key}
                  onClick={() => setAdTier(t.key)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    adTier === t.key
                      ? 'bg-accent text-white'
                      : 'border border-slate-200 dark:border-obsidian-700 text-slate-600 dark:text-zinc-400 hover:border-accent'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search ad copy..."
                  value={adSearch}
                  onChange={(e) => setAdSearch(e.target.value)}
                  className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-accent"
                />
              </div>
              <select
                value={adFormat}
                onChange={(e) => setAdFormat(e.target.value)}
                className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
              >
                <option value="all">All Formats</option>
                <option value="VIDEO">Video</option>
                <option value="IMAGE">Image</option>
                <option value="CAROUSEL">Carousel</option>
              </select>
            </div>
          </div>

          {/* Creative Gallery Grid */}
          {metaAds.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 dark:border-obsidian-700 p-10 text-center text-xs text-slate-500 dark:text-zinc-400">
              No Meta ads found for these filters. Attach a Meta Page ID above and click <strong>Sync Meta Ads</strong>.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {metaAds.map((ad) => (
                <AdCard key={ad.id} ad={ad} boards={boards} onBoardChanged={() => void loadAll()} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 1: Products + Sparklines */}
      {tab === 'products' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search SKU or product type..."
                  value={prodSearch}
                  onChange={(e) => setProdSearch(e.target.value)}
                  className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-accent"
                />
              </div>
              <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={onSaleOnly}
                  onChange={(e) => setOnSaleOnly(e.target.checked)}
                  className="rounded text-accent"
                />
                On Sale Only
              </label>
            </div>
            <a
              href={prodExportHref}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
            >
              <Download className="h-3.5 w-3.5" /> Export Products CSV
            </a>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 text-[11px] uppercase tracking-wider text-slate-500 dark:text-zinc-400">
                <tr>
                  <th className="px-4 py-3">
                    <button onClick={() => toggleSort('title')} className="inline-flex items-center gap-1">
                      Product <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3">
                    <button onClick={() => toggleSort('price')} className="inline-flex items-center gap-1">
                      Price <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3">90d Price Trend</th>
                  <th className="px-3 py-3">
                    <button
                      onClick={() => toggleSort('bestseller_score')}
                      className="inline-flex items-center gap-1"
                    >
                      Est. Best-Seller <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3">
                    <button onClick={() => toggleSort('review_count')} className="inline-flex items-center gap-1">
                      Reviews / Restocks <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </th>
                  <th className="px-3 py-3">Status</th>
                  <th className="px-3 py-3">First Seen</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
                {products.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-10 text-center text-xs text-slate-500 dark:text-zinc-400">
                      No products match the current search or sale filter.
                    </td>
                  </tr>
                ) : (
                products.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/80 dark:hover:bg-obsidian-850/60">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900 dark:text-zinc-100 flex items-center gap-1.5">
                        {p.title}
                        {p.bestseller_rank && p.bestseller_rank <= 3 && (
                          <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-500">
                            #{p.bestseller_rank}
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-slate-500 dark:text-zinc-400">
                        {p.product_type} · {p.variants_count} variants · {p.images_count} imgs
                      </div>
                    </td>
                    <td className="px-3 py-3 tabular-nums whitespace-nowrap">
                      <div className="font-semibold">${p.price.toFixed(2)}</div>
                      {p.compare_at_price && p.compare_at_price > p.price && (
                        <div className="text-[11px] text-emerald-500">
                          <span className="line-through text-slate-400 mr-1">
                            ${p.compare_at_price.toFixed(2)}
                          </span>
                          -{p.discount_pct}%
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-3">
                      <Sparkline data={p.price_history} />
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-200 dark:bg-obsidian-800">
                          <div
                            className="h-full rounded-full bg-accent"
                            style={{ width: `${Math.min(100, p.bestseller_score)}%` }}
                          />
                        </div>
                        <span className="font-mono text-[11px] font-semibold tabular-nums">
                          {p.bestseller_score}
                        </span>
                      </div>
                    </td>
                    <td className="px-3 py-3 text-[11px] text-slate-600 dark:text-zinc-300 tabular-nums">
                      {p.review_count} reviews · {p.restock_count} restocks
                    </td>
                    <td className="px-3 py-3">
                      {p.removed_at ? (
                        <span className="rounded-full bg-rose-500/15 px-2 py-0.5 text-[10px] font-medium text-rose-500">
                          Removed
                        </span>
                      ) : p.available ? (
                        <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-medium text-emerald-500">
                          In Stock
                        </span>
                      ) : (
                        <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-medium text-amber-500">
                          Sold Out
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-3 text-[11px] text-slate-500 dark:text-zinc-400 whitespace-nowrap">
                      {formatDateShort(p.first_seen_at)}
                    </td>
                  </tr>
                ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Unified Competitor Timeline */}
      {tab === 'timeline' && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <select
              value={timelineFilter}
              onChange={(e) => setTimelineFilter(e.target.value)}
              className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs outline-none focus:border-accent"
            >
              {EVENT_TYPE_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
            <a
              href={timelineExportHref}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
            >
              <Download className="h-3.5 w-3.5" /> Export Timeline CSV
            </a>
          </div>

          <div className="space-y-2.5">
            {timeline.length === 0 ? (
              <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-8 text-center text-xs text-slate-500 dark:text-zinc-400">
                No timeline events match this filter yet.
              </div>
            ) : (
            timeline.map((ev) => (
              <div
                key={ev.id}
                className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <EventBadge type={ev.event_type} />
                    <span className="text-sm font-medium">{ev.title}</span>
                  </div>
                  <span className="text-xs text-slate-500 dark:text-zinc-400">
                    {formatDateShort(ev.occurred_at)} · {formatRelativeDate(ev.occurred_at)}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-600 dark:text-zinc-400">{ev.summary}</p>
                {(ev.old_value || ev.new_value) && (
                  <div className="mt-2 flex flex-wrap items-center gap-2 font-mono text-[11px]">
                    {ev.old_value && (
                      <span className="rounded bg-rose-500/10 px-2 py-0.5 text-rose-500 line-through">
                        {ev.old_value}
                      </span>
                    )}
                    {ev.old_value && ev.new_value && <span className="text-slate-400">→</span>}
                    {ev.new_value && (
                      <span className="rounded bg-emerald-500/10 px-2 py-0.5 text-emerald-500">
                        {ev.new_value}
                      </span>
                    )}
                  </div>
                )}
              </div>
            ))
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Side-by-Side Page Change Diffs */}
      {tab === 'diffs' && (
        <div className="space-y-4">
          {comparisons.length === 0 ? (
            <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-8 text-center text-xs text-slate-500">
              No consecutive page diffs recorded yet. Run two scans over time to see side-by-side copy changes.
            </div>
          ) : (
            comparisons.map((cmp) => (
              <div
                key={cmp.id}
                className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 overflow-hidden"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 px-4 py-3">
                  <div>
                    <span className="text-xs font-semibold uppercase tracking-wider text-accent">
                      {cmp.page_type} copy diff
                    </span>
                    <p className="font-mono text-[11px] text-slate-500 dark:text-zinc-400">{cmp.url}</p>
                  </div>
                  <div className="text-[11px] text-slate-500 dark:text-zinc-400">
                    {formatDateShort(cmp.previous_scanned_at)} → {formatDateShort(cmp.current_scanned_at)}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-200 dark:divide-obsidian-800 font-mono text-xs">
                  <div className="bg-slate-50/40 dark:bg-obsidian-950/30">
                    <div className="border-b border-slate-200 dark:border-obsidian-800 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-rose-500">
                      Previous Snapshot ({formatDateShort(cmp.previous_scanned_at)})
                    </div>
                    <div className="divide-y divide-slate-100 dark:divide-obsidian-800/50">
                      {cmp.side_by_side.map((row, idx) => (
                        <div
                          key={idx}
                          className={`px-3 py-1.5 whitespace-pre-wrap break-words min-h-[28px] ${
                            row.type === 'removed' || row.type === 'changed'
                              ? 'bg-rose-500/10 text-rose-700 dark:text-rose-300'
                              : 'text-slate-600 dark:text-zinc-400'
                          }`}
                        >
                          {row.left || ' '}
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="bg-slate-50/40 dark:bg-obsidian-950/30">
                    <div className="border-b border-slate-200 dark:border-obsidian-800 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-500">
                      Current Snapshot ({formatDateShort(cmp.current_scanned_at)})
                    </div>
                    <div className="divide-y divide-slate-100 dark:divide-obsidian-800/50">
                      {cmp.side_by_side.map((row, idx) => (
                        <div
                          key={idx}
                          className={`px-3 py-1.5 whitespace-pre-wrap break-words min-h-[28px] ${
                            row.type === 'added' || row.type === 'changed'
                              ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                              : 'text-slate-600 dark:text-zinc-400'
                          }`}
                        >
                          {row.right || ' '}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab 4: Tech Stack & History */}
      {tab === 'tech' && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <h3 className="text-sm font-semibold mb-3">Detected Apps &amp; Pixels</h3>
            {techStack.length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                No storefront apps detected yet. Click Scan Now to fingerprint this store.
              </p>
            ) : (
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {techStack.map((t) => (
                <div
                  key={t.name}
                  className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-slate-50/70 dark:bg-obsidian-950/60 p-3 flex items-center justify-between"
                >
                  <div>
                    <p className="text-xs font-semibold">{t.name}</p>
                    <p className="text-[11px] text-slate-500 dark:text-zinc-400">{t.category}</p>
                    {t.evidence && (
                      <p className="font-mono text-[10px] text-slate-400 dark:text-zinc-500 mt-0.5">
                        {t.evidence}
                      </p>
                    )}
                  </div>
                  <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] text-emerald-500">
                    {Math.round(t.confidence * 100)}%
                  </span>
                </div>
              ))}
            </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <h3 className="text-sm font-semibold mb-3">Install & Uninstall History</h3>
            {techHistory.length === 0 ? (
              <p className="text-xs text-slate-500">No stack swaps detected yet.</p>
            ) : (
              <div className="space-y-2.5">
                {techHistory.map((ev) => (
                  <div
                    key={ev.id}
                    className="rounded-lg border border-slate-100 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 p-3"
                  >
                    <div className="flex items-center justify-between mb-1">
                      <EventBadge type={ev.event_type} />
                      <span className="text-[11px] text-slate-400">{formatDateShort(ev.occurred_at)}</span>
                    </div>
                    <p className="text-xs font-medium">{ev.title}</p>
                    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-zinc-400">{ev.summary}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 5: Email Calendar & Newsletter Log */}
      {tab === 'emails' && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-sm font-semibold">90-Day Email Send Frequency Heatmap</h3>
                <p className="text-xs text-slate-500 dark:text-zinc-400">
                  Captured newsletter & promo cadence (Mailpit catch-all in live mode)
                </p>
              </div>
              <span className="text-xs font-medium text-accent">{emails.length} emails logged</span>
            </div>
            {emailCal.length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                No email send history captured yet.
              </p>
            ) : (
            <div className="flex flex-wrap gap-1.5">
              {emailCal.map((pt) => (
                <div
                  key={pt.date}
                  title={`${pt.date}: ${pt.emails_sent} email(s) — ${pt.subjects}`}
                  className={`h-6 w-6 rounded text-[10px] font-mono flex items-center justify-center border ${
                    pt.max_offer_pct >= 20
                      ? 'bg-amber-500/25 border-amber-500/40 text-amber-400 font-bold'
                      : pt.max_offer_pct > 0
                        ? 'bg-accent/25 border-accent/40 text-accent'
                        : 'bg-emerald-500/20 border-emerald-500/30 text-emerald-400'
                  }`}
                >
                  {pt.max_offer_pct > 0 ? `${Math.round(pt.max_offer_pct)}` : pt.emails_sent}
                </div>
              ))}
            </div>
            )}
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 text-[11px] uppercase tracking-wider text-slate-500 dark:text-zinc-400">
                <tr>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Subject Line</th>
                  <th className="px-4 py-3">Offer</th>
                  <th className="px-4 py-3">Promo Code</th>
                  <th className="px-4 py-3">Sender</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
                {emails.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-xs text-slate-500 dark:text-zinc-400">
                      No newsletters captured for this store yet. Configure Mailpit in Settings &amp; Connect to collect live emails.
                    </td>
                  </tr>
                ) : (
                emails.slice(0, 30).map((em) => (
                  <tr key={em.id} className="hover:bg-slate-50/70 dark:hover:bg-obsidian-850/50">
                    <td className="px-4 py-2.5 whitespace-nowrap text-slate-500 dark:text-zinc-400">
                      {formatDateShort(em.received_at)}
                    </td>
                    <td className="px-4 py-2.5 font-medium">{em.subject}</td>
                    <td className="px-4 py-2.5">
                      {em.offer_percent ? (
                        <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[11px] font-semibold text-amber-500">
                          {em.offer_percent}% OFF
                        </span>
                      ) : (
                        <span className="text-slate-400">Content / Drop</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-emerald-500">
                      {em.discount_code || '—'}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-slate-500 dark:text-zinc-400">
                      {em.sender}
                    </td>
                  </tr>
                ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Store URL link */}
      <div className="flex justify-end">
        <a
          href={comp.store_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-accent"
        >
          {comp.store_url} <ExternalLink className="h-3 w-3" />
        </a>
      </div>
    </div>
  );
};
