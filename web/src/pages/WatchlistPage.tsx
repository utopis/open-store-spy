import React, { useEffect, useState } from 'react';
import {
  Activity,
  ArrowUpRight,
  Cpu,
  Download,
  Flame,
  Loader2,
  Package,
  Percent,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Store,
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
import { api, formatRelativeDate } from '../api';
import { AddCompetitorModal } from '../components/AddCompetitorModal';
import { EventBadge } from '../components/EventBadge';
import type { CompetitorItem, DashboardOverview } from '../types';

interface WatchlistPageProps {
  onSelectStore: (id: string) => void;
  onModeRefresh: () => void;
}

export const WatchlistPage: React.FC<WatchlistPageProps> = ({ onSelectStore, onModeRefresh }) => {
  const [days, setDays] = useState<number>(30);
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [competitors, setCompetitors] = useState<CompetitorItem[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [scanningId, setScanningId] = useState<string | null>(null);
  const [scanNotice, setScanNotice] = useState<{ type: 'info' | 'error'; text: string } | null>(null);
  const [addOpen, setAddOpen] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [ov, compRes] = await Promise.all([
        api.getOverview(days),
        api.getCompetitors(search, category),
      ]);
      setOverview(ov);
      setCompetitors(compRes.items);
      setCategories(compRes.categories);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load competitor watchlist');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [days, category]);

  useEffect(() => {
    const t = setTimeout(() => {
      void api
        .getCompetitors(search, category)
        .then((r) => {
          setCompetitors(r.items);
          setError('');
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : 'Failed to filter competitors');
        });
    }, 200);
    return () => clearTimeout(t);
  }, [search]);

  const handleScan = async (e: React.MouseEvent, comp: CompetitorItem) => {
    e.stopPropagation();
    setScanningId(comp.id);
    setScanNotice(null);
    try {
      const res = await api.scanCompetitor(comp.id);
      const isErr = res.status === 'error';
      setScanNotice({
        type: isErr ? 'error' : 'info',
        text: res.message
          ? `${comp.name}: ${res.message}`
          : `Scanned ${comp.name} — ${res.products_scraped ?? 0} SKUs, ${res.events_created ?? 0} changes detected.`,
      });
      await loadData();
    } catch (err) {
      setScanNotice({
        type: 'error',
        text: err instanceof Error ? err.message : 'Scan failed',
      });
    } finally {
      setScanningId(null);
    }
  };

  const exportParams = new URLSearchParams();
  if (search.trim()) exportParams.set('search', search.trim());
  if (category && category !== 'all') exportParams.set('category', category);
  const exportHref = `/api/competitors/export.csv${exportParams.toString() ? `?${exportParams.toString()}` : ''}`;

  const kpis = overview?.kpis;

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Competitor Watchlist</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Free Trendtrack alternative — track DTC store catalogs, pricing shifts, tech swaps, page diffs, and live Meta ads in one place.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 p-0.5 text-xs">
            {[7, 30, 90].map((d) => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  days === d
                    ? 'bg-accent text-white'
                    : 'text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-zinc-200'
                }`}
              >
                {d}d
              </button>
            ))}
          </div>

          <a
            href={exportHref}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
          >
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </a>

          <button
            onClick={() => setAddOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-accent-hover transition"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Competitor
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center justify-between rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-500">
          <span>{error}</span>
          <button onClick={() => void loadData()} className="font-semibold underline ml-4">
            Retry
          </button>
        </div>
      )}

      {scanNotice && (
        <div
          className={`flex items-center justify-between rounded-lg border px-4 py-2.5 text-xs ${
            scanNotice.type === 'error'
              ? 'border-rose-500/30 bg-rose-500/10 text-rose-500'
              : 'border-accent/30 bg-accent/10 text-slate-800 dark:text-zinc-200'
          }`}
        >
          <span>{scanNotice.text}</span>
          <button onClick={() => setScanNotice(null)} className="opacity-70 hover:opacity-100 ml-4">
            Dismiss
          </button>
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <KpiCard
          label="Tracked Stores"
          value={kpis ? String(kpis.tracked_stores) : '—'}
          sub={`${kpis?.total_products ?? 0} active SKUs`}
          Icon={Store}
        />
        <KpiCard
          label="Active Meta Ads"
          value={kpis ? String(kpis.active_ads_count ?? 0) : '—'}
          sub={`${kpis?.winner_ads_count ?? 0} winners (30d+)`}
          Icon={Flame}
          accent="text-indigo-400"
        />
        <KpiCard
          label={`Changes (${days}d)`}
          value={kpis ? String(kpis.total_events) : '—'}
          sub={`${kpis?.page_changes ?? 0} page copy diffs`}
          Icon={Activity}
        />
        <KpiCard
          label={`New Launches (${days}d)`}
          value={kpis ? String(kpis.new_launches) : '—'}
          sub="Detected via catalog diff"
          Icon={Sparkles}
          accent="text-emerald-500"
        />
        <KpiCard
          label="Active Sale SKUs"
          value={kpis ? String(kpis.active_sale_skus) : '—'}
          sub={kpis?.avg_discount_pct ? `Avg -${kpis.avg_discount_pct}% off` : 'No active markdowns'}
          Icon={Percent}
          accent="text-amber-500"
        />
        <KpiCard
          label={`Tech Swaps (${days}d)`}
          value={kpis ? String(kpis.tech_changes) : '—'}
          sub={`Avg catalog $${kpis?.avg_catalog_price?.toFixed(0) ?? '0'}`}
          Icon={Cpu}
          accent="text-violet-400"
        />
      </div>

      {/* Change Velocity Chart + High-Signal Feed */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Competitor Change Velocity</h2>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                Daily launches, price/promo shifts, and tech/page updates across watched stores
              </p>
            </div>
            <span className="rounded-md bg-slate-100 dark:bg-obsidian-800 px-2 py-0.5 text-[11px] text-slate-500 dark:text-zinc-400">
              Last {days} days
            </span>
          </div>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={overview?.velocity ?? []} margin={{ top: 8, right: 8, left: -24, bottom: 0 }}>
                <defs>
                  <linearGradient id="velGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#7c5cff" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#7c5cff" stopOpacity={0.0} />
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
                  dataKey="total"
                  name="Total Events"
                  stroke="#7c5cff"
                  strokeWidth={2}
                  fill="url(#velGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="pricing"
                  name="Pricing & Promos"
                  stroke="#f59e0b"
                  strokeWidth={1.5}
                  fill="none"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 flex flex-col">
          <h2 className="text-sm font-semibold mb-3">Latest High-Signal Moves</h2>
          <div className="space-y-2.5 overflow-y-auto max-h-52 pr-1">
            {(overview?.recent_events ?? []).length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 dark:border-obsidian-800 p-4 text-center text-xs text-slate-500 dark:text-zinc-400">
                No changes recorded in the last {days} days.
              </div>
            ) : (
              (overview?.recent_events ?? []).slice(0, 6).map((ev) => (
                <div
                  key={ev.id}
                  onClick={() => onSelectStore(ev.competitor_id)}
                  className="cursor-pointer rounded-lg border border-slate-100 dark:border-obsidian-800 bg-slate-50/70 dark:bg-obsidian-950/60 p-2.5 hover:border-accent/40 transition"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <EventBadge type={ev.event_type} />
                    <span className="text-[11px] text-slate-400 dark:text-zinc-500">
                      {formatRelativeDate(ev.occurred_at)}
                    </span>
                  </div>
                  <p className="text-xs font-medium leading-snug line-clamp-1">{ev.title}</p>
                  <p className="text-[11px] text-slate-500 dark:text-zinc-400">{ev.competitor_name}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Filter watched stores by name or domain..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 pl-9 pr-3 py-1.5 text-xs outline-none focus:border-accent"
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {['all', ...categories].map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                category === cat
                  ? 'border-accent bg-accent/15 text-accent'
                  : 'border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 text-slate-600 dark:text-zinc-400 hover:border-slate-300 dark:hover:border-obsidian-700'
              }`}
            >
              {cat === 'all' ? 'All Categories' : cat}
            </button>
          ))}
        </div>
      </div>

      {/* Store Cards Grid */}
      {loading && competitors.length === 0 ? (
        <div className="flex items-center justify-center py-16 text-xs text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading watchlist...
        </div>
      ) : competitors.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-10 text-center space-y-3">
          <p className="text-sm font-semibold">No matching competitors found</p>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            {search || category !== 'all'
              ? 'Try clearing your search query or category filter.'
              : 'Add your first competitor Shopify store to start tracking catalog, pricing, and tech changes.'}
          </p>
          <div className="flex items-center justify-center gap-2 pt-1">
            {(search || category !== 'all') && (
              <button
                onClick={() => {
                  setSearch('');
                  setCategory('all');
                }}
                className="rounded-lg border border-slate-200 dark:border-obsidian-700 px-3 py-1.5 text-xs font-medium hover:border-accent"
              >
                Clear Filters
              </button>
            )}
            <button
              onClick={() => setAddOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-accent-hover"
            >
              <Plus className="h-3.5 w-3.5" /> Add Competitor
            </button>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {competitors.map((comp) => (
            <div
              key={comp.id}
              onClick={() => onSelectStore(comp.id)}
              className="group cursor-pointer rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 transition hover:border-accent/50 hover:shadow-lg hover:shadow-accent/5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-semibold group-hover:text-accent transition">
                        {comp.name}
                      </h3>
                      {comp.on_sale_count > 0 && (
                        <span className="rounded-full bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 text-[10px] font-semibold text-amber-500">
                          {comp.on_sale_count} ON SALE
                        </span>
                      )}
                    </div>
                    <p className="font-mono text-[11px] text-slate-500 dark:text-zinc-400 mt-0.5">
                      {comp.domain} · {comp.category}
                    </p>
                  </div>

                  <button
                    onClick={(e) => handleScan(e, comp)}
                    disabled={scanningId === comp.id}
                    title="Scan store now"
                    className="rounded-lg border border-slate-200 dark:border-obsidian-700 p-1.5 text-slate-500 dark:text-zinc-400 hover:border-accent hover:text-accent transition"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${scanningId === comp.id ? 'animate-spin' : ''}`} />
                  </button>
                </div>

                {/* Store Metrics Strip */}
                <div className="mt-4 grid grid-cols-4 gap-2 rounded-lg bg-slate-50 dark:bg-obsidian-950/70 border border-slate-100 dark:border-obsidian-800/80 p-2.5">
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-400 dark:text-zinc-500">
                      Products
                    </p>
                    <p className="mt-0.5 flex items-center gap-1 text-sm font-semibold tabular-nums">
                      <Package className="h-3.5 w-3.5 text-slate-400" />
                      {comp.product_count}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-400 dark:text-zinc-500">
                      Avg Price
                    </p>
                    <p className="mt-0.5 text-sm font-semibold tabular-nums">
                      ${comp.avg_price.toFixed(0)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-400 dark:text-zinc-500">
                      Live Ads
                    </p>
                    <p className="mt-0.5 flex items-center gap-1 text-sm font-semibold tabular-nums text-indigo-400">
                      {comp.active_ads_count ?? 0}
                      {(comp.ads_velocity_7d ?? 0) !== 0 && (
                        <span
                          className={`text-[10px] font-semibold ${
                            (comp.ads_velocity_7d ?? 0) > 0 ? 'text-emerald-400' : 'text-rose-400'
                          }`}
                        >
                          {(comp.ads_velocity_7d ?? 0) > 0 ? '+' : ''}
                          {comp.ads_velocity_7d}
                        </span>
                      )}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-400 dark:text-zinc-500">
                      30d Moves
                    </p>
                    <p className="mt-0.5 text-sm font-semibold tabular-nums text-accent">
                      {comp.events_30d}
                    </p>
                  </div>
                </div>

                {/* Tech Stack Chips */}
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {comp.tech_stack
                    .filter((t) => t.name !== 'Shopify')
                    .slice(0, 6)
                    .map((t) => (
                      <span
                        key={t.name}
                        className="rounded-md border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-850 px-2 py-0.5 text-[11px] font-medium text-slate-700 dark:text-zinc-300"
                      >
                        {t.name}
                      </span>
                    ))}
                  {comp.tech_count > 7 && (
                    <span className="rounded-md px-1.5 py-0.5 text-[11px] text-slate-400 dark:text-zinc-500">
                      +{comp.tech_count - 7} more
                    </span>
                  )}
                </div>
              </div>

              {/* Last Change Footer */}
              <div className="mt-4 flex items-center justify-between border-t border-slate-100 dark:border-obsidian-800 pt-3 text-xs">
                <div className="min-w-0 pr-2">
                  <span className="text-[10px] uppercase tracking-wider text-slate-400 dark:text-zinc-500 block">
                    Last Change · {formatRelativeDate(comp.last_change_at)}
                  </span>
                  <span className="text-xs text-slate-700 dark:text-zinc-300 truncate block">
                    {comp.last_event_title ?? 'Awaiting first snapshot'}
                  </span>
                </div>
                <ArrowUpRight className="h-4 w-4 shrink-0 text-slate-400 group-hover:text-accent transition" />
              </div>
            </div>
          ))}
        </div>
      )}

      <AddCompetitorModal
        open={addOpen}
        onClose={() => setAddOpen(false)}
        onAdded={() => {
          void loadData();
          onModeRefresh();
        }}
      />
    </div>
  );
};

interface KpiCardProps {
  label: string;
  value: string;
  sub: string;
  Icon: React.ComponentType<{ className?: string }>;
  accent?: string;
}

const KpiCard: React.FC<KpiCardProps> = ({ label, value, sub, Icon, accent = 'text-accent' }) => (
  <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
    <div className="flex items-center justify-between">
      <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-zinc-400">
        {label}
      </span>
      <Icon className={`h-4 w-4 ${accent}`} />
    </div>
    <p className="mt-2 text-2xl font-bold tracking-tight tabular-nums">{value}</p>
    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-zinc-400">{sub}</p>
  </div>
);
