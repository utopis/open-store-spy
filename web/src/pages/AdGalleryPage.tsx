import React, { useEffect, useState } from 'react';
import { Download, Flame, Layers, Loader2, Search, Sparkles } from 'lucide-react';
import { api } from '../api';
import { AdCard } from '../components/AdCard';
import type { CompetitorItem, MetaAdItem, SwipeBoard } from '../types';

interface AdGalleryPageProps {
  onSelectStore: (id: string) => void;
}

const TIER_FILTERS = [
  { key: 'all', label: 'All Tiers' },
  { key: 'winners_plus', label: 'Winners 30d+' },
  { key: 'evergreen', label: 'Evergreen 90d+' },
  { key: 'gold', label: 'Gold 60–89d' },
  { key: 'winner', label: 'Winner 30–59d' },
  { key: 'testing', label: 'Testing 8–29d' },
  { key: 'new', label: 'New <8d' },
];

export const AdGalleryPage: React.FC<AdGalleryPageProps> = ({ onSelectStore }) => {
  const [ads, setAds] = useState<MetaAdItem[]>([]);
  const [summary, setSummary] = useState({ active: 0, winners: 0, gold: 0, evergreen: 0 });
  const [competitors, setCompetitors] = useState<CompetitorItem[]>([]);
  const [boards, setBoards] = useState<SwipeBoard[]>([]);
  const [competitorId, setCompetitorId] = useState('all');
  const [tier, setTier] = useState('all');
  const [format, setFormat] = useState('all');
  const [status, setStatus] = useState('active');
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState('days_desc');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [adsRes, compRes, boardsRes] = await Promise.all([
        api.getAllAds({ competitorId, tier, format, status, search, sort }),
        api.getCompetitors(),
        api.getBoards(),
      ]);
      setAds(adsRes.items);
      setSummary(adsRes.summary);
      setCompetitors(compRes.items);
      setBoards(boardsRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load Meta ad gallery');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [competitorId, tier, format, status, sort]);

  useEffect(() => {
    const t = setTimeout(() => {
      void api
        .getAllAds({ competitorId, tier, format, status, search, sort })
        .then((r) => {
          setAds(r.items);
          setSummary(r.summary);
        })
        .catch((err) => setError(err instanceof Error ? err.message : 'Failed to filter ads'));
    }, 200);
    return () => clearTimeout(t);
  }, [search]);

  const exportParams = new URLSearchParams();
  if (competitorId !== 'all') exportParams.set('competitor_id', competitorId);
  if (tier !== 'all') exportParams.set('tier', tier);
  if (format !== 'all') exportParams.set('format', format);
  if (status) exportParams.set('status', status);
  if (search.trim()) exportParams.set('search', search.trim());
  const exportHref = `/api/ads/export.csv?${exportParams.toString()}`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Meta Ad Gallery</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Browse live Meta Ad Library creatives across every watched store, spot 30d/60d/90d+ winners, and save to Swipe Boards.
          </p>
        </div>

        <a
          href={exportHref}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
        >
          <Download className="h-3.5 w-3.5" />
          Export Ads CSV
        </a>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { label: 'Active Meta Ads', value: summary.active, sub: 'Across watched brands', Icon: Layers, tone: 'text-accent' },
          { label: 'Winners (30d+)', value: summary.winners, sub: 'Proven scaling creatives', Icon: Flame, tone: 'text-indigo-400' },
          { label: 'Gold (60–89d)', value: summary.gold, sub: 'Sustained ROAS winners', Icon: Sparkles, tone: 'text-amber-400' },
          { label: 'Evergreen (90d+)', value: summary.evergreen, sub: 'Control ads to model', Icon: Sparkles, tone: 'text-emerald-400' },
        ].map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4"
          >
            <div className="flex items-center justify-between text-xs text-slate-500 dark:text-zinc-400">
              <span>{kpi.label}</span>
              <kpi.Icon className={`h-3.5 w-3.5 ${kpi.tone}`} />
            </div>
            <div className="mt-1.5 text-2xl font-bold tracking-tight">{kpi.value}</div>
            <div className="mt-0.5 text-[11px] text-slate-400 dark:text-zinc-500">{kpi.sub}</div>
          </div>
        ))}
      </div>

      {/* Filter Bar */}
      <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          {TIER_FILTERS.map((t) => (
            <button
              key={t.key}
              onClick={() => setTier(t.key)}
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                tier === t.key
                  ? 'bg-accent text-white'
                  : 'border border-slate-200 dark:border-obsidian-700 text-slate-600 dark:text-zinc-400 hover:border-accent'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search hook, ad copy, CTA, or brand..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-accent"
            />
          </div>

          <select
            value={competitorId}
            onChange={(e) => setCompetitorId(e.target.value)}
            className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
          >
            <option value="all">All Watched Brands</option>
            {competitors.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.active_ads_count ?? 0})
              </option>
            ))}
          </select>

          <select
            value={format}
            onChange={(e) => setFormat(e.target.value)}
            className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
          >
            <option value="all">All Formats</option>
            <option value="VIDEO">Video</option>
            <option value="IMAGE">Image</option>
            <option value="CAROUSEL">Carousel</option>
          </select>

          <div className="flex gap-2">
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="flex-1 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
            >
              <option value="active">Active</option>
              <option value="all">All Status</option>
              <option value="inactive">Stopped</option>
            </select>
            <select
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className="flex-1 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
            >
              <option value="days_desc">Longest Running</option>
              <option value="newest">Newest</option>
              <option value="oldest">Oldest</option>
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-400">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-16 text-xs text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading Meta ad creatives...
        </div>
      ) : ads.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 dark:border-obsidian-700 p-12 text-center text-xs text-slate-500 dark:text-zinc-400">
          No Meta ads match your current filters. Try clearing filters or attach a Meta Page ID to a competitor store.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {ads.map((ad) => (
            <AdCard
              key={ad.id}
              ad={ad}
              boards={boards}
              onBoardChanged={() => void loadData()}
              onSelectStore={onSelectStore}
            />
          ))}
        </div>
      )}
    </div>
  );
};
