import React from 'react';
import { ArrowUpRight, Play } from 'lucide-react';
import { compact, money } from '../demoPack';
import type { PackBrand, PackCreative } from '../demoPack';
import type { MetaAdItem } from '../types';

interface Props {
  ad: MetaAdItem;
  creative: PackCreative | null;
  brand: PackBrand | null;
  onOpenStore: (id: string) => void;
}

export const CreativeDrawerBody: React.FC<Props> = ({ ad, creative, brand, onOpenStore }) => {
  const m = creative?.metrics;
  const stats: Array<[string, string]> = m
    ? [
        ['Spend · 30d', money(m.spend_30d)],
        ['ROAS', m.roas.toFixed(2) + '×'],
        ['CPA', '$' + m.cpa.toFixed(2)],
        ['Hook rate · 3s', m.hook_rate_3s.toFixed(1) + '%'],
        ['Hold rate · 15s', m.hold_rate_15s.toFixed(1) + '%'],
        ['CTR', m.ctr.toFixed(2) + '%'],
        ['Impressions', compact(m.impressions)],
        ['Days running', String(ad.days_running)],
      ]
    : [['Days running', String(ad.days_running)]];
  return (
    <div>
      <div className="relative overflow-hidden rounded-[18px] bg-[#EFEDE6]">
        {ad.thumb_url && <img src={ad.thumb_url} alt={ad.headline} className="max-h-[420px] w-full object-cover object-top" />}
        {ad.display_format === 'VIDEO' && (
          <span className="absolute right-3 top-3 inline-flex h-8 w-8 items-center justify-center rounded-full bg-white/80 backdrop-blur">
            <Play className="h-3.5 w-3.5 fill-current" />
          </span>
        )}
        {creative?.duration_s ? (
          <span className="absolute bottom-3 right-3 rounded-full bg-black/60 px-2 py-0.5 text-[11px] font-medium text-white backdrop-blur tabular-nums">
            0:{String(Math.round(creative.duration_s)).padStart(2, '0')}
          </span>
        ) : null}
      </div>
      <div className="mt-5 flex items-center justify-between text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">
        <span>{ad.competitor_name ?? ad.page_name}</span>
        <span>{creative?.format ?? ad.display_format}</span>
      </div>
      <h2 className="mt-2 font-serif text-[27px] leading-[1.08] tracking-[-0.01em] text-[#111113]">{ad.headline}</h2>
      {ad.body && <p className="mt-3 line-clamp-3 text-[13.5px] leading-relaxed text-[#55524B]">{ad.body}</p>}

      <dl className="mt-6 grid grid-cols-2 gap-px overflow-hidden rounded-2xl bg-black/[0.06] text-[13px]">
        {stats.map(([k, v]) => (
          <div key={k} className="bg-white p-3.5">
            <dt className="text-[#8A857B]">{k}</dt>
            <dd className="mt-1 font-serif text-[22px] leading-none tabular-nums text-[#111113]">{v}</dd>
          </div>
        ))}
      </dl>

      {creative && (
        <>
          <div className="mt-6 flex flex-wrap gap-1.5">
            {creative.tags.slice(0, 6).map((t) => (
              <span key={t} className="rounded-full border border-black/[0.08] px-2.5 py-1 text-[12px] text-[#2A2925]">{t}</span>
            ))}
          </div>
          {creative.hook_spoken && (
            <div className="mt-6">
              <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">The hook</div>
              <p className="mt-2 font-serif text-[19px] leading-snug text-[#111113]">“{creative.hook_spoken}”</p>
              {creative.hook_visual && <p className="mt-2 text-[13px] leading-relaxed text-[#6E6A61]">{creative.hook_visual}</p>}
            </div>
          )}
          {creative.hook_mechanic && (
            <div className="mt-5">
              <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Why it stops the scroll</div>
              <p className="mt-2 text-[13.5px] leading-relaxed text-[#2A2925]">{creative.hook_mechanic}</p>
            </div>
          )}
          {creative.structure.length > 0 && (
            <div className="mt-5">
              <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Structure</div>
              <ol className="mt-2 space-y-2">
                {creative.structure.slice(0, 5).map((s) => (
                  <li key={s.t} className="flex gap-3 text-[13px] leading-relaxed text-[#2A2925]">
                    <span className="w-12 shrink-0 text-[#8A857B] tabular-nums">{s.t}</span>
                    <span>{s.beat}</span>
                  </li>
                ))}
              </ol>
            </div>
          )}
          {creative.transcript && (
            <div className="mt-5">
              <div className="text-[11px] uppercase tracking-[0.14em] text-[#8A857B]">Transcript</div>
              <p className="mt-2 text-[13px] leading-relaxed text-[#55524B]">{creative.transcript.slice(0, 420)}{creative.transcript.length > 420 ? '…' : ''}</p>
            </div>
          )}
        </>
      )}
      {brand && (
        <p className="mt-5 text-[12px] text-[#8A857B]">
          {brand.name} · {money(brand.monthly_revenue)}/mo revenue · {brand.blended_mer.toFixed(2)} blended MER
        </p>
      )}
      <button type="button" onClick={() => onOpenStore(ad.competitor_id)} className="mt-6 inline-flex w-full items-center justify-center gap-1.5 rounded-full bg-[#111113] py-3 text-[14px] font-medium text-[#F6F5F1] transition hover:bg-black">
        Open store profile <ArrowUpRight className="h-4 w-4" />
      </button>
    </div>
  );
};
