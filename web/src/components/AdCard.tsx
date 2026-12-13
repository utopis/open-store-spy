import React, { useState } from 'react';
import {
  Bookmark,
  BookmarkCheck,
  Check,
  ExternalLink,
  Film,
  Image as ImageIcon,
  Layers,
  Plus,
  Trash2,
} from 'lucide-react';
import { api, formatDateShort } from '../api';
import type { MetaAdItem, SwipeBoard } from '../types';

export const TIER_CONFIG: Record<string, { label: string; cls: string }> = {
  evergreen: {
    label: 'Evergreen 90d+',
    cls: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-400',
  },
  gold: {
    label: 'Gold 60d+',
    cls: 'border-amber-500/40 bg-amber-500/15 text-amber-400',
  },
  winner: {
    label: 'Winner 30d+',
    cls: 'border-stone-500/40 bg-stone-500/15 text-stone-400',
  },
  testing: {
    label: 'Testing 8–29d',
    cls: 'border-sky-500/35 bg-sky-500/15 text-sky-400',
  },
  new: {
    label: 'New <8d',
    cls: 'border-zinc-500/35 bg-zinc-500/15 text-zinc-400',
  },
};

interface AdCardProps {
  ad: MetaAdItem;
  boards: SwipeBoard[];
  onBoardChanged: () => void;
  onSelectStore?: (competitorId: string) => void;
  removeFromBoardId?: string;
}

export const AdCard: React.FC<AdCardProps> = ({
  ad,
  boards,
  onBoardChanged,
  onSelectStore,
  removeFromBoardId,
}) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [savingBoardId, setSavingBoardId] = useState<string | null>(null);
  const [note, setNote] = useState(ad.note ?? '');

  const tierCfg = TIER_CONFIG[ad.winner_tier] ?? TIER_CONFIG.new;
  const savedBoards = ad.board_ids ?? [];
  const isSaved = savedBoards.length > 0;

  const FormatIcon =
    ad.display_format === 'VIDEO' ? Film : ad.display_format === 'CAROUSEL' ? Layers : ImageIcon;

  const toggleBoard = async (boardId: string) => {
    setSavingBoardId(boardId);
    try {
      if (savedBoards.includes(boardId)) {
        await api.removeAdFromBoard(boardId, ad.id);
      } else {
        await api.saveAdToBoard(boardId, ad.id, note);
      }
      onBoardChanged();
    } finally {
      setSavingBoardId(null);
    }
  };

  const handleRemoveFromCurrentBoard = async () => {
    if (!removeFromBoardId) return;
    setSavingBoardId(removeFromBoardId);
    try {
      await api.removeAdFromBoard(removeFromBoardId, ad.id);
      onBoardChanged();
    } finally {
      setSavingBoardId(null);
    }
  };

  return (
    <div className="group flex flex-col overflow-hidden rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 transition hover:border-accent/50">
      {/* Creative Preview */}
      <div className="relative aspect-[4/5] w-full overflow-hidden bg-obsidian-950 border-b border-slate-200 dark:border-obsidian-800">
        {ad.thumb_url ? (
          <img
            src={ad.thumb_url}
            alt={ad.headline || ad.competitor_name || 'Meta Ad creative'}
            className="h-full w-full object-cover object-top transition duration-300 group-hover:scale-[1.02]"
            loading="lazy"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-xs text-zinc-500">
            No preview image
          </div>
        )}

        {/* Top badges */}
        <div className="absolute left-2.5 top-2.5 flex flex-wrap items-center gap-1.5">
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold backdrop-blur-sm ${tierCfg.cls}`}
          >
            {tierCfg.label}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-black/70 px-2 py-0.5 text-[10px] font-medium text-zinc-200 backdrop-blur-sm">
            <FormatIcon className="h-2.5 w-2.5" />
            {ad.display_format}
          </span>
        </div>

        {/* Status pill */}
        <div className="absolute right-2.5 top-2.5">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold backdrop-blur-sm ${
              ad.is_active
                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                : 'bg-zinc-800/80 text-zinc-400 border border-zinc-700'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${ad.is_active ? 'bg-emerald-400' : 'bg-zinc-500'}`}
            />
            {ad.is_active ? `${ad.days_running}d active` : `Stopped (${ad.days_running}d)`}
          </span>
        </div>
      </div>

      {/* Content */}
      <div className="flex flex-1 flex-col p-3.5 space-y-2.5">
        <div className="flex items-center justify-between gap-2 text-[11px] text-slate-500 dark:text-zinc-400">
          {onSelectStore ? (
            <button
              onClick={() => onSelectStore(ad.competitor_id)}
              className="font-semibold text-slate-800 dark:text-zinc-200 hover:text-accent truncate"
            >
              {ad.competitor_name || ad.page_name}
            </button>
          ) : (
            <span className="font-semibold text-slate-800 dark:text-zinc-200 truncate">
              {ad.competitor_name || ad.page_name}
            </span>
          )}
          <span className="shrink-0">Started {formatDateShort(ad.start_date)}</span>
        </div>

        <h3 className="text-xs font-semibold text-slate-900 dark:text-white line-clamp-2 leading-snug">
          {ad.headline || 'Untitled Meta Ad'}
        </h3>

        <p className="text-[11px] text-slate-600 dark:text-zinc-400 line-clamp-3 leading-relaxed flex-1">
          {ad.body || 'No primary text captured.'}
        </p>

        {ad.note && (
          <div className="rounded-lg border border-accent/25 bg-accent/10 px-2.5 py-1.5 text-[11px] text-slate-700 dark:text-zinc-300">
            <span className="font-semibold text-accent">Note:</span> {ad.note}
          </div>
        )}

        {/* Footer actions */}
        <div className="flex items-center justify-between gap-2 border-t border-slate-100 dark:border-obsidian-800 pt-2.5">
          <div className="flex items-center gap-1.5 min-w-0">
            {ad.cta_text && (
              <span className="rounded-md border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:text-zinc-300 truncate">
                {ad.cta_text}
              </span>
            )}
            {ad.landing_url && (
              <a
                href={ad.landing_url}
                target="_blank"
                rel="noopener noreferrer"
                title={ad.landing_url}
                className="inline-flex items-center gap-0.5 text-[10px] text-slate-500 dark:text-zinc-400 hover:text-accent shrink-0"
              >
                LP <ExternalLink className="h-2.5 w-2.5" />
              </a>
            )}
          </div>

          <div className="relative flex items-center gap-1.5">
            {removeFromBoardId ? (
              <button
                onClick={() => void handleRemoveFromCurrentBoard()}
                disabled={savingBoardId === removeFromBoardId}
                className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[11px] font-medium text-rose-400 hover:bg-rose-500/20"
              >
                <Trash2 className="h-3 w-3" />
                Remove
              </button>
            ) : (
              <button
                onClick={() => setMenuOpen((v) => !v)}
                className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
                  isSaved
                    ? 'border-accent/40 bg-accent/15 text-accent'
                    : 'border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 text-slate-600 dark:text-zinc-300 hover:border-accent'
                }`}
              >
                {isSaved ? <BookmarkCheck className="h-3 w-3" /> : <Bookmark className="h-3 w-3" />}
                {isSaved ? `Saved (${savedBoards.length})` : 'Save'}
              </button>
            )}

            {menuOpen && !removeFromBoardId && (
              <div className="absolute bottom-full right-0 z-30 mb-1.5 w-64 rounded-xl border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 p-2.5 shadow-xl space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold">Save to Swipe Board</span>
                  <button
                    onClick={() => setMenuOpen(false)}
                    className="text-[10px] text-slate-400 hover:text-zinc-200"
                  >
                    Close
                  </button>
                </div>
                <input
                  type="text"
                  placeholder="Optional swipe note..."
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="w-full rounded-md border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2 py-1 text-[11px] outline-none focus:border-accent"
                />
                <div className="max-h-36 overflow-y-auto space-y-1">
                  {boards.length === 0 ? (
                    <p className="text-[11px] text-slate-400 py-1">Create a board in Swipe Boards first.</p>
                  ) : (
                    boards.map((b) => {
                      const active = savedBoards.includes(b.id);
                      return (
                        <button
                          key={b.id}
                          disabled={savingBoardId === b.id}
                          onClick={() => void toggleBoard(b.id)}
                          className={`flex w-full items-center justify-between rounded-md px-2 py-1.5 text-left text-[11px] transition ${
                            active
                              ? 'bg-accent/15 text-accent font-medium'
                              : 'hover:bg-slate-100 dark:hover:bg-obsidian-800 text-slate-700 dark:text-zinc-300'
                          }`}
                        >
                          <span className="truncate">{b.name}</span>
                          {active ? <Check className="h-3 w-3 shrink-0" /> : <Plus className="h-3 w-3 shrink-0 opacity-60" />}
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
