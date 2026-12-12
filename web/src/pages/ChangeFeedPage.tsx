import React, { useEffect, useState } from 'react';
import { ChevronDown, ChevronRight, Download, Loader2, Search } from 'lucide-react';
import { api, formatDateShort, formatRelativeDate } from '../api';
import { EVENT_TYPE_OPTIONS, EventBadge } from '../components/EventBadge';
import type { ChangeEvent, CompetitorItem } from '../types';

interface ChangeFeedPageProps {
  onSelectStore: (id: string) => void;
}

export const ChangeFeedPage: React.FC<ChangeFeedPageProps> = ({ onSelectStore }) => {
  const [events, setEvents] = useState<ChangeEvent[]>([]);
  const [stores, setStores] = useState<CompetitorItem[]>([]);
  const [eventType, setEventType] = useState('all');
  const [competitorId, setCompetitorId] = useState('all');
  const [severity, setSeverity] = useState('all');
  const [days, setDays] = useState(90);
  const [search, setSearch] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    void api
      .getCompetitors()
      .then((r) => setStores(r.items))
      .catch(() => {
        // non-blocking store dropdown load
      });
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      setLoading(true);
      setError('');
      void api
        .getEvents({ eventType, competitorId, severity, days, search })
        .then((r) => setEvents(r.items))
        .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load change feed'))
        .finally(() => setLoading(false));
    }, 150);
    return () => clearTimeout(t);
  }, [eventType, competitorId, severity, days, search]);

  const exportParams = new URLSearchParams({
    event_type: eventType,
    competitor_id: competitorId,
    severity,
    days: String(days),
  });
  if (search.trim()) exportParams.set('search', search.trim());
  const exportUrl = `/api/events/export.csv?${exportParams.toString()}`;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Global Change Feed</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Real-time stream of every competitor launch, price shift, promo, tech swap, and offer page diff.
          </p>
        </div>

        <a
          href={exportUrl}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
        >
          <Download className="h-3.5 w-3.5" /> Export Feed CSV
        </a>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search events, SKUs, apps, promo codes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-accent"
          />
        </div>

        <select
          value={eventType}
          onChange={(e) => setEventType(e.target.value)}
          className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
        >
          {EVENT_TYPE_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>

        <select
          value={competitorId}
          onChange={(e) => setCompetitorId(e.target.value)}
          className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
        >
          <option value="all">All Stores</option>
          {stores.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>

        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-1.5 text-xs outline-none focus:border-accent"
        >
          <option value="all">All Impact</option>
          <option value="high">High Signal</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>

        <div className="inline-flex rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 p-0.5 text-xs">
          {[7, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`rounded-md px-2 py-1 font-medium ${
                days === d ? 'bg-accent text-white' : 'text-slate-500 dark:text-zinc-400'
              }`}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-500">
          {error}
        </div>
      )}

      {/* Events Table */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900">
        {loading && events.length === 0 ? (
          <div className="flex items-center justify-center py-14 text-xs text-slate-500">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading change feed...
          </div>
        ) : events.length === 0 ? (
          <div className="p-10 text-center space-y-2">
            <p className="text-sm font-semibold">No change events match your filters</p>
            <p className="text-xs text-slate-500 dark:text-zinc-400">
              Try expanding the time window or resetting active filters.
            </p>
            <button
              onClick={() => {
                setEventType('all');
                setCompetitorId('all');
                setSeverity('all');
                setDays(90);
                setSearch('');
              }}
              className="mt-1 rounded-lg border border-slate-200 dark:border-obsidian-700 px-3 py-1.5 text-xs font-medium hover:border-accent"
            >
              Reset Filters
            </button>
          </div>
        ) : (
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 text-[11px] uppercase tracking-wider text-slate-500 dark:text-zinc-400">
            <tr>
              <th className="px-4 py-3">When</th>
              <th className="px-3 py-3">Store</th>
              <th className="px-3 py-3">Type</th>
              <th className="px-3 py-3">Change Detail</th>
              <th className="px-3 py-3">Before → After</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-obsidian-800">
            {events.map((ev) => {
              const hasDiff = Boolean(ev.diff_text && ev.diff_text.trim().length > 0);
              const isExpanded = expandedId === ev.id;
              return (
                <React.Fragment key={ev.id}>
                  <tr className="hover:bg-slate-50/80 dark:hover:bg-obsidian-850/60">
                    <td className="px-4 py-3 whitespace-nowrap text-slate-500 dark:text-zinc-400">
                      <div>{formatRelativeDate(ev.occurred_at)}</div>
                      <div className="text-[10px]">{formatDateShort(ev.occurred_at)}</div>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <button
                        onClick={() => onSelectStore(ev.competitor_id)}
                        className="font-semibold hover:text-accent text-left"
                      >
                        {ev.competitor_name}
                      </button>
                      <div className="font-mono text-[10px] text-slate-400">{ev.competitor_domain}</div>
                    </td>
                    <td className="px-3 py-3">
                      <EventBadge type={ev.event_type} />
                    </td>
                    <td className="px-3 py-3 max-w-md">
                      <div className="flex items-start gap-1.5">
                        {hasDiff && (
                          <button
                            onClick={() => setExpandedId(isExpanded ? null : ev.id)}
                            className="mt-0.5 text-accent"
                            title="Toggle page diff"
                          >
                            {isExpanded ? (
                              <ChevronDown className="h-3.5 w-3.5" />
                            ) : (
                              <ChevronRight className="h-3.5 w-3.5" />
                            )}
                          </button>
                        )}
                        <div>
                          <div className="font-medium text-slate-900 dark:text-zinc-100">{ev.title}</div>
                          <div className="text-[11px] text-slate-500 dark:text-zinc-400">{ev.summary}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-3 font-mono text-[11px]">
                      {ev.old_value && (
                        <span className="text-rose-500 line-through block">{ev.old_value}</span>
                      )}
                      {ev.new_value && <span className="text-emerald-500 block">{ev.new_value}</span>}
                    </td>
                  </tr>
                  {isExpanded && hasDiff && (
                    <tr className="bg-slate-50 dark:bg-obsidian-950">
                      <td colSpan={5} className="px-5 py-3">
                        <pre className="overflow-x-auto rounded-lg border border-slate-200 dark:border-obsidian-800 bg-obsidian-950 p-3 font-mono text-[11px] leading-relaxed text-zinc-300">
                          {ev.diff_text}
                        </pre>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
        )}
      </div>
    </div>
  );
};
