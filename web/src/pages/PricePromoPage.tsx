import React, { useEffect, useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, formatDateShort } from '../api';
import { EventBadge } from '../components/EventBadge';
import type { ChangeEvent, CompetitorItem, PricePromoTrendPoint } from '../types';

export const PricePromoPage: React.FC = () => {
  const [days, setDays] = useState(90);
  const [competitorId, setCompetitorId] = useState('all');
  const [stores, setStores] = useState<CompetitorItem[]>([]);
  const [globalDaily, setGlobalDaily] = useState<PricePromoTrendPoint[]>([]);
  const [promoEvents, setPromoEvents] = useState<ChangeEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    void api
      .getCompetitors()
      .then((r) => setStores(r.items))
      .catch(() => {
        // non-blocking store list load
      });
  }, []);

  useEffect(() => {
    setLoading(true);
    setError('');
    void api
      .getPricePromo(days, competitorId)
      .then((res) => {
        setGlobalDaily(res.global_daily);
        setPromoEvents(res.promo_events);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load price & promo trends'))
      .finally(() => setLoading(false));
  }, [days, competitorId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Price & Promo Tracker</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Monitor average catalog pricing, flash sale spikes, and compare-at discount cadence across competitors.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={competitorId}
            onChange={(e) => setCompetitorId(e.target.value)}
            className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs outline-none focus:border-accent"
          >
            <option value="all">All Watched Brands</option>
            {stores.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>

          <div className="inline-flex rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 p-0.5 text-xs">
            {[14, 30, 90].map((d) => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`rounded-md px-2.5 py-1 font-medium ${
                  days === d ? 'bg-accent text-white' : 'text-slate-500 dark:text-zinc-400'
                }`}
              >
                {d}d
              </button>
            ))}
          </div>

          <a
            href={`/api/analytics/price-promo/export.csv?days=${days}&competitor_id=${encodeURIComponent(competitorId)}`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
          >
            <Download className="h-3.5 w-3.5" /> Export CSV
          </a>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-500">
          {error}
        </div>
      )}

      {loading && globalDaily.length === 0 ? (
        <div className="flex items-center justify-center py-16 text-xs text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading pricing &amp; promo analytics...
        </div>
      ) : (
        <>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <h2 className="text-sm font-semibold">Promo Intensity (% of Catalog On Sale)</h2>
          <p className="text-xs text-slate-500 dark:text-zinc-400 mb-3">
            Spikes reveal competitor sitewide sales, archive drops, and holiday promos
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={globalDaily} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <defs>
                  <linearGradient id="promoGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#71717a' }} tickFormatter={(v: string) => v.slice(5)} />
                <YAxis tick={{ fontSize: 10, fill: '#71717a' }} unit="%" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111118',
                    borderColor: '#272736',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f4f4f5',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Area
                  type="monotone"
                  dataKey="pct_on_sale"
                  name="% Catalog On Sale"
                  stroke="#f59e0b"
                  strokeWidth={2}
                  fill="url(#promoGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <h2 className="text-sm font-semibold">Average Catalog Price ($)</h2>
          <p className="text-xs text-slate-500 dark:text-zinc-400 mb-3">
            Tracks net selling price movements including permanent hikes and promo dips
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={globalDaily} margin={{ top: 8, right: 12, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#71717a' }} tickFormatter={(v: string) => v.slice(5)} />
                <YAxis tick={{ fontSize: 10, fill: '#71717a' }} tickFormatter={(v: number) => `$${v}`} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111118',
                    borderColor: '#272736',
                    borderRadius: '8px',
                    fontSize: '12px',
                    color: '#f4f4f5',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line
                  type="monotone"
                  dataKey="avg_price"
                  name="Avg Selling Price ($)"
                  stroke="#111113"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Promo Events Table */}
      <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 overflow-hidden">
        <div className="border-b border-slate-200 dark:border-obsidian-800 px-4 py-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold">Recent Price & Promotional Moves</h2>
          <span className="text-xs text-slate-500 dark:text-zinc-400">{promoEvents.length} events</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 text-[11px] uppercase tracking-wider text-slate-500 dark:text-zinc-400">
              <tr>
                <th className="px-4 py-2.5">Date</th>
                <th className="px-3 py-2.5">Brand</th>
                <th className="px-3 py-2.5">Move</th>
                <th className="px-3 py-2.5">Details</th>
                <th className="px-3 py-2.5">Price Delta</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
              {promoEvents.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-xs text-slate-500 dark:text-zinc-400">
                    No price or promo moves recorded for this selection in the last {days} days.
                  </td>
                </tr>
              ) : (
                promoEvents.map((ev) => (
                  <tr key={ev.id} className="hover:bg-slate-50/70 dark:hover:bg-obsidian-850/50">
                    <td className="px-4 py-2.5 whitespace-nowrap text-slate-500 dark:text-zinc-400">
                      {formatDateShort(ev.occurred_at)}
                    </td>
                    <td className="px-3 py-2.5 font-semibold whitespace-nowrap">{ev.competitor_name}</td>
                    <td className="px-3 py-2.5">
                      <EventBadge type={ev.event_type} />
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-medium">{ev.title}</div>
                      <div className="text-[11px] text-slate-500 dark:text-zinc-400">{ev.summary}</div>
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[11px] whitespace-nowrap">
                      {ev.old_value && <span className="text-rose-500 line-through mr-1.5">{ev.old_value}</span>}
                      {ev.new_value && <span className="text-emerald-500">{ev.new_value}</span>}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
        </>
      )}
    </div>
  );
};
