import React, { useEffect, useState } from 'react';
import { Download, Loader2, Search } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatDateShort } from '../api';
import { EventBadge } from '../components/EventBadge';
import type { ChangeEvent, TechLeaderboardItem } from '../types';

export const TechLeaderboardPage: React.FC = () => {
  const [items, setItems] = useState<TechLeaderboardItem[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [recentSwaps, setRecentSwaps] = useState<ChangeEvent[]>([]);
  const [category, setCategory] = useState('all');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const t = setTimeout(() => {
      setLoading(true);
      setError('');
      void api
        .getTechLeaderboard(category, search)
        .then((res) => {
          setItems(res.items);
          setCategories(res.categories);
          setRecentSwaps(res.recent_swaps);
        })
        .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load tech leaderboard'))
        .finally(() => setLoading(false));
    }, 150);
    return () => clearTimeout(t);
  }, [category, search]);

  const exportParams = new URLSearchParams();
  if (category && category !== 'all') exportParams.set('category', category);
  if (search.trim()) exportParams.set('search', search.trim());
  const exportHref = `/api/analytics/tech-leaderboard/export.csv${exportParams.toString() ? `?${exportParams.toString()}` : ''}`;

  const topChart = items.filter((i) => i.app_name !== 'Shopify').slice(0, 12);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Tech Stack Leaderboard</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            See which Shopify apps, attribution pixels, CRO tools, and page builders top competitors rely on.
          </p>
        </div>

        <a
          href={exportHref}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
        >
          <Download className="h-3.5 w-3.5" /> Export Tech CSV
        </a>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-500">
          {error}
        </div>
      )}

      {/* Adoption Chart + Recent Swaps */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <h2 className="text-sm font-semibold mb-1">Top Adopted Apps & Pixels</h2>
          <p className="text-xs text-slate-500 dark:text-zinc-400 mb-3">
            Percentage of watched competitor stores running each integration
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topChart}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 24, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" horizontal={false} />
                <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 10, fill: '#71717a' }} />
                <YAxis
                  type="category"
                  dataKey="app_name"
                  width={105}
                  tick={{ fontSize: 11, fill: '#a1a1aa' }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111118',
                    borderColor: '#272736',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f4f4f5',
                  }}
                />
                <Bar dataKey="adoption_pct" name="Adoption %" fill="#111113" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 flex flex-col">
          <h2 className="text-sm font-semibold mb-3">Recent Stack Migrations</h2>
          <div className="space-y-2.5 overflow-y-auto max-h-72 pr-1">
            {recentSwaps.length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-zinc-400">No stack migrations recorded yet.</p>
            ) : (
              recentSwaps.map((ev) => (
                <div
                  key={ev.id}
                  className="rounded-lg border border-slate-100 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 p-2.5"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <EventBadge type={ev.event_type} />
                    <span className="text-[10px] text-slate-400">{formatDateShort(ev.occurred_at)}</span>
                  </div>
                  <p className="text-xs font-semibold">{ev.competitor_name}</p>
                  <p className="text-xs text-slate-700 dark:text-zinc-300">{ev.title}</p>
                  <p className="text-[11px] text-slate-500 dark:text-zinc-400 mt-0.5">{ev.summary}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Filters + Full Leaderboard Table */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search app or brand..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-accent"
            />
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-lg border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs outline-none focus:border-accent"
          >
            <option value="all">All Categories</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 text-[11px] uppercase tracking-wider text-slate-500 dark:text-zinc-400">
              <tr>
                <th className="px-4 py-3">App / Tool</th>
                <th className="px-3 py-3">Category</th>
                <th className="px-3 py-3">Stores Using</th>
                <th className="px-3 py-3">Adoption %</th>
                <th className="px-3 py-3">Detected On</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
              {loading && items.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-xs text-slate-500">
                    <Loader2 className="inline mr-2 h-4 w-4 animate-spin" /> Loading tech stack...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-xs text-slate-500 dark:text-zinc-400">
                    No apps match your search or category filter.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.app_name} className="hover:bg-slate-50/70 dark:hover:bg-obsidian-850/50">
                    <td className="px-4 py-3 font-semibold">{item.app_name}</td>
                    <td className="px-3 py-3">
                      <span className="rounded-full border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-850 px-2.5 py-0.5 text-[11px] text-slate-600 dark:text-zinc-300">
                        {item.category}
                      </span>
                    </td>
                    <td className="px-3 py-3 font-mono font-semibold tabular-nums">{item.store_count}</td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-200 dark:bg-obsidian-800">
                          <div
                            className="h-full rounded-full bg-accent"
                            style={{ width: `${Math.min(100, item.adoption_pct)}%` }}
                          />
                        </div>
                        <span className="font-mono text-[11px] tabular-nums">{item.adoption_pct}%</span>
                      </div>
                    </td>
                    <td className="px-3 py-3 text-[11px] text-slate-600 dark:text-zinc-400">
                      {item.store_names}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
