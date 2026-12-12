import React, { useState } from 'react';
import { Globe, Loader2, X } from 'lucide-react';
import { api } from '../api';

interface AddCompetitorModalProps {
  open: boolean;
  onClose: () => void;
  onAdded: () => void;
}

export const AddCompetitorModal: React.FC<AddCompetitorModalProps> = ({ open, onClose, onAdded }) => {
  const [url, setUrl] = useState('');
  const [name, setName] = useState('');
  const [category, setCategory] = useState('DTC Skincare & Beauty');
  const [metaPageId, setMetaPageId] = useState('');
  const [scanNow, setScanNow] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.addCompetitor({
        url,
        name: name || undefined,
        category,
        meta_page_id: metaPageId.trim() || undefined,
        scan_now: scanNow,
      });
      setUrl('');
      setName('');
      setMetaPageId('');
      onAdded();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add competitor');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-obsidian-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <Globe className="h-4 w-4 text-accent" />
            <h2 className="text-sm font-semibold">Add Competitor Store</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-obsidian-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-500">
              {error}
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-zinc-400">
              Store Domain or URL *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. brandstore.com or https://brandstore.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-sm outline-none focus:border-accent"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-zinc-400">
                Brand Name (Optional)
              </label>
              <input
                type="text"
                placeholder="Auto-detected"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-sm outline-none focus:border-accent"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-zinc-400">
                Category
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-sm outline-none focus:border-accent"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-600 dark:text-zinc-400">
              Meta Page ID (Optional — for Live Meta Ads)
            </label>
            <input
              type="text"
              placeholder="e.g. 104829103847101 (from Meta Ad Library URL)"
              value={metaPageId}
              onChange={(e) => setMetaPageId(e.target.value)}
              className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-sm outline-none focus:border-accent"
            />
          </div>

          <label className="flex items-start gap-2.5 rounded-lg border border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 p-3 cursor-pointer">
            <input
              type="checkbox"
              checked={scanNow}
              onChange={(e) => setScanNow(e.target.checked)}
              className="mt-0.5 rounded border-slate-300 text-accent focus:ring-accent"
            />
            <span className="text-xs text-slate-600 dark:text-zinc-400">
              <strong className="text-slate-800 dark:text-zinc-200 block">Run initial live scan now</strong>
              Scrapes public /products.json, detects tech stack, and captures homepage copy snapshot.
            </span>
          </label>

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 dark:border-obsidian-700 px-3.5 py-2 text-xs font-medium hover:bg-slate-100 dark:hover:bg-obsidian-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-2 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Add to Watchlist
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
