import React, { useEffect, useMemo, useState } from 'react';
import { ArrowUpRight, Command, Play, Search, X } from 'lucide-react';
import { api, formatRelativeDate } from '../api';
import type { CompetitorItem, MetaAdItem } from '../types';
import { CreativeDrawerBody } from '../components/CreativeDrawerBody';
import { compact, creativeKey, money, useDemoPack, verticalLabel } from '../demoPack';

interface DiscoverPageProps {
  onOpenStore: (id: string) => void;
}

type Band = 'High' | 'Rising' | 'Steady';

// Warm editorial palettes for generated creative tiles (no neon).
const PALETTES = [
  ['#EFE6DA', '#D9C3A5', '#3B2F25'],
  ['#E7ECE6', '#B9C8B4', '#26332A'],
  ['#F1E4E1', '#D8B4AC', '#3D2522'],
  ['#E6E8EE', '#B8BFD0', '#22283A'],
  ['#F2EBDD', '#E2CD9F', '#3A3020'],
  ['#ECE6EF', '#C9B8D2', '#2F2535'],
];

const hash = (s: string) => Array.from(s).reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);

function trafficBand(c: CompetitorItem): Band {
  const score = c.events_30d + (c.active_ads_count ?? 0) * 0.5 + c.product_count * 0.2;
  if (score >= 23) return 'High';
  if (score >= 19.5) return 'Rising';
  return 'Steady';
}

function Spark({ values, w = 120, h = 32 }: { values: number[]; w?: number; h?: number }) {
  if (values.length < 2) return <div style={{ height: h }} />;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const pts = values.map((v, i) => [(i / (values.length - 1)) * w, h - 2 - ((v - min) / span) * (h - 4)]);
  const d = pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');
  const up = values[values.length - 1] >= values[0];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full" style={{ height: h }} preserveAspectRatio="none">
      <path d={d} fill="none" stroke={up ? '#111113' : '#9A948A'} strokeWidth="1.4" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
      <circle cx={pts[pts.length - 1][0]} cy={pts[pts.length - 1][1]} r="2.4" fill={up ? '#1F8A5B' : '#B4532A'} />
    </svg>
  );
}

function CreativeTile({ ad }: { ad: MetaAdItem }) {
  const p = PALETTES[hash(ad.id) % PALETTES.length];
  if (ad.thumb_url && ad.thumb_url.startsWith('/creatives/')) {
    return (
      <div className="relative overflow-hidden rounded-[14px] bg-[#EFEDE6]" style={{ aspectRatio: hash(ad.id) % 3 === 0 ? '4 / 5' : '3 / 4' }}>
        <img src={ad.thumb_url} alt={ad.headline} loading="lazy" className="h-full w-full object-cover object-top transition duration-500 group-hover:scale-[1.03]" />
        <div className="absolute inset-x-0 top-0 flex items-center justify-between bg-gradient-to-b from-black/45 to-transparent p-3.5 text-[10px] font-medium uppercase tracking-[0.14em] text-white">
          <span>{ad.page_name}</span>
          {ad.media_type === 'video' && (
            <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-white/80 text-[#111113] backdrop-blur">
              <Play className="h-3 w-3 fill-current" />
            </span>
          )}
        </div>
      </div>
    );
  }
  const tall = hash(ad.id) % 3 === 0;
  const words = (ad.headline || ad.body).split(' ').slice(0, 9).join(' ');
  const hasPhoto = Boolean(ad.thumb_url && !ad.thumb_url.startsWith('data:image/svg'));
  return (
    <div
      className="relative overflow-hidden rounded-[14px]"
      style={{
        aspectRatio: tall ? '4 / 5' : '1 / 1',
        background: `radial-gradient(120% 90% at 20% 10%, ${p[0]} 0%, ${p[1]} 100%)`,
      }}
    >
      {hasPhoto ? (
        <>
          <img
            src={ad.thumb_url}
            alt={ad.headline || ad.page_name}
            className="absolute inset-0 h-full w-full object-cover transition duration-500 group-hover:scale-[1.03]"
            loading="lazy"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-black/25" />
          <div className="absolute inset-0 flex flex-col justify-between p-4 text-white">
            <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-[0.14em] text-white/90">
              <span className="rounded-full bg-black/40 px-2.5 py-0.5 backdrop-blur-sm">{ad.page_name}</span>
              {ad.media_type === 'video' && (
                <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-white/85 text-zinc-900 shadow-sm backdrop-blur">
                  <Play className="h-3 w-3 fill-current ml-0.5" />
                </span>
              )}
            </div>
            <p className="font-serif text-[20px] leading-[1.12] tracking-[-0.01em] drop-shadow-sm">{words}</p>
          </div>
        </>
      ) : (
        <>
          <div className="absolute -right-10 -bottom-10 h-48 w-48 rounded-full opacity-50" style={{ background: `radial-gradient(circle, #FFFFFF 0%, transparent 70%)` }} />
          <div className="absolute inset-0 flex flex-col justify-between p-5" style={{ color: p[2] }}>
            <div className="flex items-center justify-between text-[10px] font-medium uppercase tracking-[0.14em] opacity-70">
              <span>{ad.page_name}</span>
              {ad.media_type === 'video' && (
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-white/70 backdrop-blur">
                  <Play className="h-3 w-3 fill-current" />
                </span>
              )}
            </div>
            <p className="font-serif text-[22px] leading-[1.08] tracking-[-0.01em]">{words}</p>
          </div>
        </>
      )}
    </div>
  );
}

export const DiscoverPage: React.FC<DiscoverPageProps> = ({ onOpenStore }) => {
  const [stores, setStores] = useState<CompetitorItem[]>([]);
  const [ads, setAds] = useState<MetaAdItem[]>([]);
  const [trends, setTrends] = useState<Record<string, number[]>>({});
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('all');
  const [band, setBand] = useState<Band | 'all'>('all');
  const [tech, setTech] = useState('all');
  const [activeOnly, setActiveOnly] = useState(false);
  const [drawer, setDrawer] = useState<CompetitorItem | null>(null);
  const [adDrawer, setAdDrawer] = useState<MetaAdItem | null>(null);
  const [format, setFormat] = useState<'all' | 'VIDEO' | 'IMAGE'>('all');
  const pack = useDemoPack();
  const verticalOf = (s: CompetitorItem) => pack.brands[s.id]?.vertical ?? s.category;
  const [error, setError] = useState('');

  useEffect(() => {
    let alive = true;
    Promise.all([api.getCompetitors(), api.getAllAds({ sort: 'days_running' })])
      .then(async ([c, a]) => {
        if (!alive) return;
        setStores(c.items);
        setAds(a.items);
        const pairs = await Promise.all(
          c.items.map(async (s) => {
            try {
              const v = await api.getCompetitorAdVelocity(s.id, 90);
              return [s.id, v.items.map((p) => p.active_ad_count + p.winner_count * 0.6)] as const;
            } catch {
              return [s.id, [] as number[]] as const;
            }
          })
        );
        if (alive) setTrends(Object.fromEntries(pairs));
      })
      .catch((e) => alive && setError(e instanceof Error ? e.message : String(e)));
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        document.getElementById('spotlight')?.focus();
      }
      if (e.key === 'Escape') {
        setDrawer(null);
        setAdDrawer(null);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const categories = useMemo(() => Array.from(new Set(stores.map((s) => pack.brands[s.id]?.vertical ?? s.category))).sort(), [stores, pack]);
  const techs = useMemo(() => {
    const count = new Map<string, number>();
    stores.forEach((s) => s.tech_stack.forEach((t) => count.set(t.name, (count.get(t.name) ?? 0) + 1)));
    return Array.from(count.entries()).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([n]) => n);
  }, [stores]);

  const q = query.trim().toLowerCase();
  const visibleStores = stores.filter(
    (s) =>
      (category === 'all' || verticalOf(s) === category) &&
      (band === 'all' || trafficBand(s) === band) &&
      (tech === 'all' || s.tech_stack.some((t) => t.name === tech)) &&
      (!activeOnly || (s.active_ads_count ?? 0) > 0) &&
      (!q || [s.name, s.domain, s.category, ...s.tech_stack.map((t) => t.name)].join(' ').toLowerCase().includes(q))
  );
  const storeIds = new Set(visibleStores.map((s) => s.id));
  const adText = (a: MetaAdItem) => {
    const c = pack.creatives[creativeKey(a.thumb_url) ?? ''];
    return (a.headline + ' ' + a.body + ' ' + a.page_name + ' ' + (c ? c.tags.join(' ') + ' ' + c.transcript + ' ' + c.format : '')).toLowerCase();
  };
  const visibleAds = ads.filter(
    (a) => storeIds.has(a.competitor_id) && (!activeOnly || a.is_active) && (format === 'all' || a.display_format === format) && (!q || adText(a).includes(q))
  );

  // Interleave: store, ad, ad, store, ad ...
  const feed: Array<{ kind: 'store'; s: CompetitorItem } | { kind: 'ad'; a: MetaAdItem }> = [];
  let ai = 0;
  visibleStores.forEach((s) => {
    feed.push({ kind: 'store', s });
    for (let k = 0; k < 4 && ai < visibleAds.length; k++) feed.push({ kind: 'ad', a: visibleAds[ai++] });
  });
  while (ai < visibleAds.length) feed.push({ kind: 'ad', a: visibleAds[ai++] });

  const Pill = ({ on, children, onClick }: { on: boolean; children: React.ReactNode; onClick: () => void }) => (
    <button
      type="button"
      onClick={onClick}
      className={`whitespace-nowrap rounded-full px-3.5 py-1.5 text-[13px] transition ${
        on ? 'bg-[#111113] text-[#F6F5F1]' : 'bg-white text-[#55524B] ring-1 ring-black/[0.06] hover:text-[#111113] hover:ring-black/[0.12]'
      }`}
    >
      {children}
    </button>
  );

  return (
    <div>
      {/* Editorial header */}
      <div className="mx-auto max-w-3xl pt-14 text-center">
        <p className="text-[12px] font-medium uppercase tracking-[0.18em] text-[#8A857B]">
          {stores.length} stores · {ads.length} live creatives · updated daily
        </p>
        <h1 className="mt-4 font-serif text-[64px] leading-[0.98] tracking-[-0.02em] text-[#111113]">
          See what's working
          <br />
          <em className="text-[#6E6A61]">before</em> everyone else.
        </h1>
      </div>

      {/* Spotlight command bar */}
      <div className="mx-auto mt-10 max-w-2xl">
        <label className="flex items-center gap-3 rounded-2xl bg-white px-5 py-4 shadow-[0_1px_0_rgba(0,0,0,0.04),0_12px_32px_-12px_rgba(17,17,19,0.18)] ring-1 ring-black/[0.06] focus-within:ring-black/20">
          <Search className="h-[18px] w-[18px] text-[#8A857B]" />
          <input
            id="spotlight"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search stores, ads, hooks, or tech like Klaviyo…"
            className="flex-1 bg-transparent text-[16px] text-[#111113] placeholder:text-[#A6A197] focus:outline-none"
          />
          <kbd className="inline-flex items-center gap-0.5 rounded-md border border-black/[0.08] bg-[#F6F5F1] px-1.5 py-0.5 text-[11px] text-[#6E6A61]">
            <Command className="h-3 w-3" />K
          </kbd>
        </label>
        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          <Pill on={category === 'all'} onClick={() => setCategory('all')}>All categories</Pill>
          {categories.map((c) => (
            <Pill key={c} on={category === c} onClick={() => setCategory(category === c ? 'all' : c)}>{verticalLabel(c)}</Pill>
          ))}
        </div>
        <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
          {(['High', 'Rising', 'Steady'] as Band[]).map((b) => (
            <Pill key={b} on={band === b} onClick={() => setBand(band === b ? 'all' : b)}>
              {b} traffic
            </Pill>
          ))}
          <span className="mx-1 h-4 w-px bg-black/10" />
          {techs.slice(0, 4).map((t) => (
            <Pill key={t} on={tech === t} onClick={() => setTech(tech === t ? 'all' : t)}>{t}</Pill>
          ))}
          <span className="mx-1 h-4 w-px bg-black/10" />
          <Pill on={format === 'VIDEO'} onClick={() => setFormat(format === 'VIDEO' ? 'all' : 'VIDEO')}>Video</Pill>
          <Pill on={format === 'IMAGE'} onClick={() => setFormat(format === 'IMAGE' ? 'all' : 'IMAGE')}>Static</Pill>
          <span className="mx-1 h-4 w-px bg-black/10" />
          <Pill on={activeOnly} onClick={() => setActiveOnly(!activeOnly)}>● Active ads</Pill>
        </div>
      </div>

      {error && <p className="mt-8 text-center text-[13px] text-[#B4532A]">Couldn’t reach the API: {error}</p>}

      {/* Masonry gallery */}
      <div className="mt-14 columns-1 gap-5 sm:columns-2 lg:columns-3 xl:columns-4 [&>*]:mb-5">
        {feed.map((item) =>
          item.kind === 'store' ? (
            <button
              key={item.s.id}
              type="button"
              onClick={() => setDrawer(item.s)}
              className="group block w-full break-inside-avoid rounded-[20px] bg-white p-5 text-left ring-1 ring-black/[0.05] transition hover:-translate-y-0.5 hover:shadow-[0_18px_40px_-20px_rgba(17,17,19,0.25)]"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div
                    className="flex h-11 w-11 items-center justify-center rounded-[12px] font-serif text-[22px] text-[#111113]"
                    style={{ background: PALETTES[hash(item.s.id) % PALETTES.length][0] }}
                  >
                    {item.s.name[0]}
                  </div>
                  <div>
                    <div className="text-[15px] font-semibold tracking-[-0.01em] text-[#111113]">{item.s.name}</div>
                    <div className="text-[12px] text-[#8A857B]">{item.s.domain}</div>
                  </div>
                </div>
                <ArrowUpRight className="h-4 w-4 text-[#B5B0A6] transition group-hover:text-[#111113]" />
              </div>
              <div className="mt-5 flex items-end justify-between gap-4">
                <div>
                  <div className="text-[11px] uppercase tracking-[0.12em] text-[#8A857B]">Ad momentum · 90d</div>
                  <div className="mt-1 font-serif text-[30px] leading-none text-[#111113] tabular-nums">{item.s.active_ads_count ?? 0}<span className="ml-1 font-sans text-[12px] text-[#8A857B]">live ads</span></div>
                </div>
                <span className="rounded-full bg-[#F6F5F1] px-2.5 py-1 text-[11px] font-medium text-[#55524B]">{trafficBand(item.s)} traffic</span>
              </div>
              <div className="mt-3"><Spark values={trends[item.s.id] ?? []} /></div>
              <div className="mt-4 flex flex-wrap gap-1.5">
                {item.s.tech_stack.slice(0, 4).map((t) => (
                  <span key={t.name} className="rounded-full border border-black/[0.07] px-2 py-0.5 text-[11px] text-[#55524B]">{t.name}</span>
                ))}
                {item.s.tech_stack.length > 4 && <span className="px-1 py-0.5 text-[11px] text-[#A6A197]">+{item.s.tech_stack.length - 4}</span>}
              </div>
            </button>
          ) : (
            <button type="button" key={item.a.id} onClick={() => setAdDrawer(item.a)} className="group block w-full break-inside-avoid rounded-[20px] bg-white p-2 text-left ring-1 ring-black/[0.05] transition hover:-translate-y-0.5 hover:shadow-[0_18px_40px_-20px_rgba(17,17,19,0.25)]">
              <CreativeTile ad={item.a} />
              <div className="line-clamp-2 px-2.5 pt-3 text-[13px] font-medium leading-snug tracking-[-0.005em] text-[#111113]">{item.a.headline}</div>
              <div className="flex items-center justify-between px-2.5 pb-1.5 pt-2 text-[12px]">
                <span className="text-[#55524B]">{item.a.days_running} days running</span>
                <span className={`rounded-full px-2 py-0.5 text-[11px] font-medium capitalize ${item.a.winner_tier === 'gold' || item.a.winner_tier === 'evergreen' ? 'bg-[#111113] text-[#F6F5F1]' : 'bg-[#F6F5F1] text-[#55524B]'}`}>{item.a.winner_tier}</span>
              </div>
            </button>
          )
        )}
      </div>

      {/* Slide-over drawer */}
      <div className={`fixed inset-0 z-50 transition ${drawer || adDrawer ? 'pointer-events-auto' : 'pointer-events-none'}`}>
        <div onClick={() => { setDrawer(null); setAdDrawer(null); }} className={`absolute inset-0 bg-[#111113]/20 backdrop-blur-[2px] transition-opacity ${drawer || adDrawer ? 'opacity-100' : 'opacity-0'}`} />
        <aside className={`absolute right-3 top-3 bottom-3 w-[440px] max-w-[calc(100%-24px)] overflow-y-auto rounded-[24px] bg-white p-7 shadow-[0_30px_80px_-20px_rgba(17,17,19,0.35)] transition-transform duration-300 ease-[cubic-bezier(.2,.8,.2,1)] ${drawer || adDrawer ? 'translate-x-0' : 'translate-x-[110%]'}`}>
          {adDrawer && (
            <>
              <div className="mb-4 flex justify-end">
                <button type="button" onClick={() => setAdDrawer(null)} aria-label="Close" className="rounded-full p-2 text-[#8A857B] hover:bg-[#F6F5F1]"><X className="h-4 w-4" /></button>
              </div>
              <CreativeDrawerBody ad={adDrawer} creative={pack.creatives[creativeKey(adDrawer.thumb_url) ?? ''] ?? null} brand={pack.brands[adDrawer.competitor_id] ?? null} onOpenStore={(id) => { setAdDrawer(null); onOpenStore(id); }} />
            </>
          )}
          {drawer && (
            <>
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">{drawer.category}</div>
                  <h2 className="mt-2 font-serif text-[36px] leading-none text-[#111113]">{drawer.name}</h2>
                  <a href={drawer.store_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-[13px] text-[#6E6A61] underline-offset-2 hover:underline">{drawer.domain}</a>
                </div>
                <button type="button" onClick={() => setDrawer(null)} aria-label="Close" className="rounded-full p-2 text-[#8A857B] hover:bg-[#F6F5F1]"><X className="h-4 w-4" /></button>
              </div>
              <div className="mt-6 rounded-2xl bg-[#F6F5F1] p-4"><Spark values={trends[drawer.id] ?? []} h={56} /></div>
              <dl className="mt-6 grid grid-cols-2 gap-px overflow-hidden rounded-2xl bg-black/[0.06] text-[13px]">
                {[
                  ...(pack.brands[drawer.id]
                    ? [
                        ['Revenue / mo', money(pack.brands[drawer.id].monthly_revenue)],
                        ['Traffic / mo', compact(pack.brands[drawer.id].monthly_visits)],
                        ['Est. ad spend / mo', money(pack.brands[drawer.id].est_monthly_ad_spend)],
                        ['Blended MER', pack.brands[drawer.id].blended_mer.toFixed(2) + '×'],
                        ['AOV', '$' + pack.brands[drawer.id].aov],
                        ['Conversion', pack.brands[drawer.id].conversion_rate.toFixed(2) + '%'],
                      ]
                    : []),
                  ['Live ads', drawer.active_ads_count ?? 0],
                  ['Winners', drawer.winner_ads_count ?? 0],
                  ['Products', drawer.product_count],
                  ['Median price', '$' + drawer.median_price.toFixed(0)],
                  ['On sale', drawer.on_sale_count],
                  ['Changes · 30d', drawer.events_30d],
                ].map(([k, v]) => (
                  <div key={String(k)} className="bg-white p-4">
                    <dt className="text-[#8A857B]">{k}</dt>
                    <dd className="mt-1 font-serif text-[24px] leading-none text-[#111113] tabular-nums">{v}</dd>
                  </div>
                ))}
              </dl>
              {ads.some((a) => a.competitor_id === drawer.id) && (
                <div className="mt-6">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Creatives</div>
                  <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
                    {ads.filter((a) => a.competitor_id === drawer.id).map((a) => (
                      <button key={a.id} type="button" onClick={() => { setDrawer(null); setAdDrawer(a); }} className="h-28 w-20 shrink-0 overflow-hidden rounded-xl bg-[#EFEDE6] ring-1 ring-black/[0.06] transition hover:ring-black/30">
                        {a.thumb_url && <img src={a.thumb_url} alt={a.headline} className="h-full w-full object-cover object-top" />}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {drawer.last_event_title && (
                <div className="mt-6">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Latest move · {formatRelativeDate(drawer.last_change_at)}</div>
                  <p className="mt-2 text-[14px] leading-relaxed text-[#2A2925]">{drawer.last_event_title}</p>
                </div>
              )}
              <div className="mt-6">
                <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Tech stack</div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {drawer.tech_stack.map((t) => (
                    <span key={t.name} className="rounded-full border border-black/[0.08] px-2.5 py-1 text-[12px] text-[#2A2925]">{t.name}</span>
                  ))}
                </div>
              </div>
              <button type="button" onClick={() => onOpenStore(drawer.id)} className="mt-8 w-full rounded-full bg-[#111113] py-3 text-[14px] font-medium text-[#F6F5F1] transition hover:bg-black">
                Open full profile
              </button>
            </>
          )}
        </aside>
      </div>
    </div>
  );
};
