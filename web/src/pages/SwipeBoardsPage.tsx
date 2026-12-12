import React, { useEffect, useState } from 'react';
import { Bookmark, FolderPlus, Loader2, Trash2 } from 'lucide-react';
import { api } from '../api';
import { AdCard } from '../components/AdCard';
import type { SwipeBoard } from '../types';

interface SwipeBoardsPageProps {
  onSelectStore: (id: string) => void;
}

export const SwipeBoardsPage: React.FC<SwipeBoardsPageProps> = ({ onSelectStore }) => {
  const [boards, setBoards] = useState<SwipeBoard[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  const loadBoards = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getBoards();
      setBoards(res.items);
      if (res.items.length > 0 && (!selectedId || !res.items.some((b) => b.id === selectedId))) {
        setSelectedId(res.items[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load swipe boards');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadBoards();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    setError('');
    try {
      const res = await api.createBoard({ name: newName.trim(), description: newDesc.trim() });
      setNewName('');
      setNewDesc('');
      await loadBoards();
      setSelectedId(res.item.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create board');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteBoard = async (boardId: string) => {
    try {
      await api.deleteBoard(boardId);
      if (selectedId === boardId) setSelectedId(null);
      await loadBoards();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete board');
    }
  };

  const activeBoard = boards.find((b) => b.id === selectedId) ?? boards[0] ?? null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Swipe Boards</h1>
        <p className="text-xs text-slate-500 dark:text-zinc-400">
          Organize winning competitor Meta ads, evergreen controls, and promo hooks into reusable swipe files for creative sprints.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-400">
          {error}
        </div>
      )}

      {/* Create New Board */}
      <form
        onSubmit={handleCreate}
        className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4"
      >
        <div className="flex-1 min-w-[200px]">
          <label className="mb-1 block text-[11px] font-medium text-slate-500 dark:text-zinc-400">
            New Swipe Board Name
          </label>
          <input
            type="text"
            required
            placeholder="e.g. Q2 UGC Hooks, Founder VSLs, BFCM Offers"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-1.5 text-xs outline-none focus:border-accent"
          />
        </div>
        <div className="flex-1 min-w-[220px]">
          <label className="mb-1 block text-[11px] font-medium text-slate-500 dark:text-zinc-400">
            Description (Optional)
          </label>
          <input
            type="text"
            placeholder="What creative pattern are you collecting?"
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-1.5 text-xs outline-none focus:border-accent"
          />
        </div>
        <button
          type="submit"
          disabled={creating}
          className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-2 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
        >
          {creating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FolderPlus className="h-3.5 w-3.5" />}
          Create Board
        </button>
      </form>

      {loading ? (
        <div className="flex items-center justify-center py-16 text-xs text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading swipe boards...
        </div>
      ) : boards.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 dark:border-obsidian-700 p-12 text-center text-xs text-slate-500">
          No swipe boards yet. Create your first board above to start saving winning ads.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          {/* Board Selector List */}
          <div className="space-y-2">
            {boards.map((b) => {
              const selected = activeBoard?.id === b.id;
              return (
                <div
                  key={b.id}
                  onClick={() => setSelectedId(b.id)}
                  className={`cursor-pointer rounded-xl border p-3.5 transition ${
                    selected
                      ? 'border-accent bg-accent/10'
                      : 'border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 hover:border-accent/40'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <Bookmark className={`h-3.5 w-3.5 shrink-0 ${selected ? 'text-accent' : 'text-zinc-400'}`} />
                      <span className="text-xs font-semibold truncate">{b.name}</span>
                    </div>
                    <span className="rounded-full bg-slate-100 dark:bg-obsidian-800 px-2 py-0.5 text-[10px] font-semibold">
                      {b.ad_count}
                    </span>
                  </div>
                  {b.description && (
                    <p className="mt-1.5 text-[11px] text-slate-500 dark:text-zinc-400 line-clamp-2">
                      {b.description}
                    </p>
                  )}
                </div>
              );
            })}
          </div>

          {/* Active Board Ads */}
          <div className="lg:col-span-3 space-y-4">
            {activeBoard && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 px-4 py-3">
                  <div>
                    <h2 className="text-sm font-semibold">{activeBoard.name}</h2>
                    {activeBoard.description && (
                      <p className="text-xs text-slate-500 dark:text-zinc-400 mt-0.5">{activeBoard.description}</p>
                    )}
                  </div>
                  <button
                    onClick={() => void handleDeleteBoard(activeBoard.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 text-xs font-medium text-rose-400 hover:bg-rose-500/20"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete Board
                  </button>
                </div>

                {activeBoard.ads.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-slate-300 dark:border-obsidian-700 p-10 text-center text-xs text-slate-500 dark:text-zinc-400">
                    No ads saved to this board yet. Click <strong>Save</strong> on any ad in the Meta Ad Gallery or Store Detail view.
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    {activeBoard.ads.map((ad) => (
                      <AdCard
                        key={`${activeBoard.id}-${ad.id}`}
                        ad={ad}
                        boards={boards}
                        onBoardChanged={() => void loadBoards()}
                        onSelectStore={onSelectStore}
                        removeFromBoardId={activeBoard.id}
                      />
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
