import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Database,
  ExternalLink,
  HelpCircle,
  KeyRound,
  Loader2,
  RotateCcw,
  Save,
} from 'lucide-react';
import { api } from '../api';
import type { SettingsResponse } from '../types';

interface SettingsPageProps {
  onModeRefresh: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({ onModeRefresh }) => {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [notice, setNotice] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [openHelp, setOpenHelp] = useState<string | null>(null);

  const load = async () => {
    setLoadError('');
    try {
      const res = await api.getSettings();
      setSettings(res);
      const initial: Record<string, string> = {
        APP_MODE: res.app_mode,
        SCAN_CRON_HOUR: String(res.scan_cron_hour),
      };
      for (const integ of res.integrations) {
        for (const k of integ.keys) {
          initial[k.env] = k.masked_value;
        }
      }
      setDrafts(initial);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load settings');
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setNotice(null);
    try {
      const res = await api.saveSettings(drafts);
      setNotice({
        type: 'success',
        text: res.updated_keys.length
          ? `Saved ${res.updated_keys.length} setting(s) to local .env file.`
          : 'No new unmasked values changed.',
      });
      await load();
      onModeRefresh();
    } catch (err) {
      setNotice({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to save settings',
      });
    } finally {
      setSaving(false);
    }
  };

  const handleResetDemo = async () => {
    setResetting(true);
    setNotice(null);
    try {
      await api.resetDemo();
      setNotice({
        type: 'success',
        text: 'Reset database to clean deterministic 90-day DTC demo dataset.',
      });
      onModeRefresh();
    } catch (err) {
      setNotice({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to reset demo data',
      });
    } finally {
      setResetting(false);
    }
  };

  if (loadError && !settings) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-center space-y-3">
        <p className="text-xs text-rose-500">{loadError}</p>
        <button
          onClick={() => void load()}
          className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!settings) {
    return (
      <div className="flex items-center justify-center py-20 text-xs text-slate-500">
        <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading integrations...
      </div>
    );
  }

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Settings & Connect</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Configure optional external services and alert keys. Saved locally to <code className="font-mono">.env</code> and masked on read.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleResetDemo}
            disabled={resetting}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:hover:bg-obsidian-800"
          >
            <RotateCcw className={`h-3.5 w-3.5 ${resetting ? 'animate-spin' : ''}`} />
            Reset Demo Data
          </button>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-1.5 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
          >
            {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Save to .env
          </button>
        </div>
      </div>

      {notice && (
        <div
          className={`flex items-center justify-between rounded-lg border px-4 py-2.5 text-xs ${
            notice.type === 'error'
              ? 'border-rose-500/30 bg-rose-500/10 text-rose-500'
              : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
          }`}
        >
          <span>{notice.text}</span>
          <button type="button" onClick={() => setNotice(null)} className="ml-4 opacity-70 hover:opacity-100">
            Dismiss
          </button>
        </div>
      )}

      {/* Runtime Mode & Storage Summary */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <label className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-zinc-400 block mb-1.5">
            Runtime Mode
          </label>
          <select
            value={drafts.APP_MODE ?? 'auto'}
            onChange={(e) => setDrafts((d) => ({ ...d, APP_MODE: e.target.value }))}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-xs outline-none focus:border-accent"
          >
            <option value="auto">Auto (Demo until live stores/keys set)</option>
            <option value="demo">Demo Mode (Seeded 90d Dataset)</option>
            <option value="live">Live Mode (Enables Daily APScheduler)</option>
          </select>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <label className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-zinc-400 block mb-1.5">
            Daily Live Scan Hour (UTC)
          </label>
          <input
            type="number"
            min={0}
            max={23}
            value={drafts.SCAN_CRON_HOUR ?? '3'}
            onChange={(e) => setDrafts((d) => ({ ...d, SCAN_CRON_HOUR: e.target.value }))}
            className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-xs outline-none focus:border-accent"
          />
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-zinc-400 flex items-center gap-1 mb-1.5">
            <Database className="h-3.5 w-3.5" /> Embedded Store
          </span>
          <p className="font-mono text-xs text-slate-700 dark:text-zinc-200 truncate">
            {settings.database_path}
          </p>
          <p className="text-[11px] text-slate-400 mt-1">DuckDB · SQL views in ./models/*.sql</p>
        </div>
      </div>

      {/* Integrations Grid */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {settings.integrations.map((integ) => (
          <div
            key={integ.id}
            className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 flex flex-col justify-between"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-sm font-semibold">{integ.name}</h2>
                    <span className="rounded bg-slate-100 dark:bg-obsidian-800 px-2 py-0.5 text-[10px] text-slate-500 dark:text-zinc-400">
                      {integ.category}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500 dark:text-zinc-400">{integ.description}</p>
                </div>

                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium shrink-0 ${
                    integ.configured
                      ? 'bg-emerald-500/15 text-emerald-500'
                      : 'bg-slate-100 dark:bg-obsidian-800 text-slate-500 dark:text-zinc-400'
                  }`}
                >
                  {integ.configured && <CheckCircle2 className="h-3 w-3" />}
                  {integ.configured ? 'Configured' : 'Optional'}
                </span>
              </div>

              <div className="mt-3.5 space-y-2.5">
                {integ.keys.map((k) => (
                  <div key={k.env}>
                    <div className="flex items-center justify-between mb-1">
                      <label className="text-[11px] font-medium text-slate-600 dark:text-zinc-300 flex items-center gap-1">
                        {k.secret && <KeyRound className="h-3 w-3 text-slate-400" />}
                        {k.label}
                      </label>
                      <span className="font-mono text-[10px] text-slate-400">{k.env}</span>
                    </div>
                    <input
                      type="text"
                      placeholder={k.placeholder}
                      value={drafts[k.env] ?? ''}
                      onChange={(e) => setDrafts((d) => ({ ...d, [k.env]: e.target.value }))}
                      className="w-full rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-1.5 font-mono text-xs outline-none focus:border-accent"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div className="mt-4 border-t border-slate-100 dark:border-obsidian-800 pt-3">
              <div className="flex items-center justify-between">
                <button
                  type="button"
                  onClick={() => setOpenHelp(openHelp === integ.id ? null : integ.id)}
                  className="inline-flex items-center gap-1 text-[11px] font-medium text-accent hover:underline"
                >
                  <HelpCircle className="h-3.5 w-3.5" />
                  {openHelp === integ.id ? 'Hide setup guide' : 'How to get this key'}
                </button>
                <a
                  href={integ.docs_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-zinc-200"
                >
                  Docs <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              {openHelp === integ.id && (
                <p className="mt-2 rounded-lg bg-slate-50 dark:bg-obsidian-950 p-2.5 text-[11px] leading-relaxed text-slate-600 dark:text-zinc-400">
                  {integ.how_to_get}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>
    </form>
  );
};
