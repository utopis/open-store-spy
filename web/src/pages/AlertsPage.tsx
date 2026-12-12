import React, { useEffect, useState } from 'react';
import { Bell, Check, Copy, Loader2, Mail, Plus, RefreshCw, Trash2, Webhook } from 'lucide-react';
import { api, formatRelativeDate } from '../api';
import { EventBadge } from '../components/EventBadge';
import type { AlertRule, ChangeEvent } from '../types';

interface AlertsPageProps {
  onGoToSettings: () => void;
}

export const AlertsPage: React.FC<AlertsPageProps> = ({ onGoToSettings }) => {
  const [rules, setRules] = useState<AlertRule[]>([]);
  const [channels, setChannels] = useState({ slack: false, email: false, webhook: false });
  const [webhookUrl, setWebhookUrl] = useState('');
  const [digestTotal, setDigestTotal] = useState(0);
  const [digestHighlights, setDigestHighlights] = useState<ChangeEvent[]>([]);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [polling, setPolling] = useState(false);

  // New rule form
  const [name, setName] = useState('');
  const [channel, setChannel] = useState('slack');
  const [selectedTypes, setSelectedTypes] = useState<string[]>(['product_launched', 'sale_started']);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getAlerts();
      setRules(res.rules);
      setChannels(res.channels_configured);
      setWebhookUrl(res.inbound_webhook_url);
      setDigestTotal(res.digest_preview.total_events);
      setDigestHighlights(res.digest_preview.highlights);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load alert rules');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggleType = (t: string) => {
    setSelectedTypes((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]));
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setNotice('');
    if (!name.trim()) {
      setError('Please enter a rule name.');
      return;
    }
    if (selectedTypes.length === 0) {
      setError('Select at least one trigger event type.');
      return;
    }
    setSubmitting(true);
    try {
      await api.createAlertRule({
        name: name.trim(),
        event_types: selectedTypes,
        channel,
        enabled: true,
      });
      setName('');
      setNotice('Alert rule created.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create alert rule');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggle = async (rule: AlertRule) => {
    setError('');
    try {
      await api.updateAlertRule(rule.id, { enabled: !rule.enabled });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update alert rule');
    }
  };

  const handleDelete = async (id: string) => {
    setError('');
    try {
      await api.deleteAlertRule(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete alert rule');
    }
  };

  const handlePollMailpit = async () => {
    setPolling(true);
    setError('');
    setNotice('');
    try {
      const res = await api.pollMailpit();
      setNotice(res.message);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to poll Mailpit inbox');
    } finally {
      setPolling(false);
    }
  };

  const copyWebhook = async () => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(webhookUrl);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Alerts & Weekly Digest</h1>
          <p className="text-xs text-slate-500 dark:text-zinc-400">
            Route competitor launches, flash sales, and tech changes to Slack, Email (Resend), or custom webhooks.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handlePollMailpit}
            disabled={polling}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:border-accent disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${polling ? 'animate-spin' : ''}`} />
            Poll Mailpit Inbox
          </button>
          <button
            onClick={onGoToSettings}
            className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-white dark:bg-obsidian-900 px-3 py-1.5 text-xs font-medium hover:border-accent"
          >
            Configure Webhook &amp; Email Keys →
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-500">
          {error}
        </div>
      )}

      {notice && (
        <div className="flex items-center justify-between rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-600 dark:text-emerald-400">
          <span>{notice}</span>
          <button onClick={() => setNotice('')} className="ml-4 opacity-70 hover:opacity-100">
            Dismiss
          </button>
        </div>
      )}

      {/* Channel Status Strip */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {[
          { label: 'Slack Incoming Webhook', ok: channels.slack, env: 'SLACK_WEBHOOK_URL' },
          { label: 'Email & Digest (Resend)', ok: channels.email, env: 'RESEND_API_KEY' },
          { label: 'Generic JSON Webhook', ok: channels.webhook, env: 'ALERT_WEBHOOK_URL' },
        ].map((ch) => (
          <div
            key={ch.label}
            className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 flex items-center justify-between"
          >
            <div>
              <p className="text-xs font-semibold">{ch.label}</p>
              <p className="font-mono text-[11px] text-slate-400 mt-0.5">{ch.env}</p>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                ch.ok
                  ? 'bg-emerald-500/15 text-emerald-500'
                  : 'bg-slate-200/70 dark:bg-obsidian-800 text-slate-500 dark:text-zinc-400'
              }`}
            >
              {ch.ok ? 'Connected' : 'Not Configured'}
            </span>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        {/* Alert Rules + Creator */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <h2 className="text-sm font-semibold mb-3 flex items-center gap-1.5">
              <Bell className="h-4 w-4 text-accent" /> Active Alert Rules
            </h2>
            <div className="space-y-2.5">
              {loading && rules.length === 0 ? (
                <div className="flex items-center justify-center py-8 text-xs text-slate-500">
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading alert rules...
                </div>
              ) : rules.length === 0 ? (
                <p className="text-xs text-slate-500 dark:text-zinc-400 py-4 text-center">
                  No alert rules configured yet. Create your first rule below.
                </p>
              ) : (
                rules.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-100 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 p-3"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold">{r.name}</span>
                        <span className="rounded bg-accent/15 px-1.5 py-0.5 font-mono text-[10px] uppercase text-accent">
                          {r.channel}
                        </span>
                      </div>
                      <p className="mt-1 font-mono text-[11px] text-slate-500 dark:text-zinc-400">
                        Triggers: {r.event_types}
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleToggle(r)}
                        className={`rounded-full px-3 py-1 text-[11px] font-medium transition ${
                          r.enabled
                            ? 'bg-emerald-500/15 text-emerald-500'
                            : 'bg-slate-200 dark:bg-obsidian-800 text-slate-500 dark:text-zinc-400'
                        }`}
                      >
                        {r.enabled ? 'Enabled' : 'Paused'}
                      </button>
                      <button
                        onClick={() => handleDelete(r.id)}
                        aria-label={`Delete alert rule ${r.name}`}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-500/10 hover:text-rose-500"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <form
            onSubmit={handleCreate}
            className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4 space-y-3"
          >
            <h3 className="text-sm font-semibold">Create New Alert Rule</h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <input
                type="text"
                required
                placeholder="Rule name (e.g. Hero SKU Price Drops)"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-xs outline-none focus:border-accent"
              />
              <select
                value={channel}
                onChange={(e) => setChannel(e.target.value)}
                className="rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-3 py-2 text-xs outline-none focus:border-accent"
              >
                <option value="slack">Slack Webhook</option>
                <option value="email">Resend Email</option>
                <option value="webhook">Generic JSON Webhook</option>
              </select>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[
                'product_launched',
                'sale_started',
                'price_change',
                'app_installed',
                'page_changed',
                'email_received',
              ].map((t) => (
                <button
                  type="button"
                  key={t}
                  onClick={() => toggleType(t)}
                  className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                    selectedTypes.includes(t)
                      ? 'border-accent bg-accent/15 text-accent'
                      : 'border-slate-200 dark:border-obsidian-700 text-slate-500 dark:text-zinc-400'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-3.5 py-2 text-xs font-semibold text-white hover:bg-accent-hover disabled:opacity-60"
            >
              {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
              Add Alert Rule
            </button>
          </form>
        </div>

        {/* Inbound Webhook + Weekly Digest Preview */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <h3 className="text-sm font-semibold flex items-center gap-1.5 mb-1">
              <Webhook className="h-4 w-4 text-accent" /> changedetection.io Inbound Hook
            </h3>
            <p className="text-[11px] text-slate-500 dark:text-zinc-400 mb-2.5">
              Point external changedetection.io watches here to stream DOM/visual diffs directly into your timeline.
            </p>
            <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-700 bg-slate-50 dark:bg-obsidian-950 px-2.5 py-2">
              <code className="flex-1 truncate font-mono text-[11px] text-emerald-500">
                POST {webhookUrl}
              </code>
              <button
                type="button"
                onClick={() => void copyWebhook()}
                aria-label="Copy webhook URL"
                className="text-slate-400 hover:text-accent"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
              </button>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-obsidian-800 bg-white dark:bg-obsidian-900 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold flex items-center gap-1.5">
                <Mail className="h-4 w-4 text-accent" /> 7-Day Digest Preview
              </h3>
              <span className="rounded-full bg-accent/15 px-2 py-0.5 text-[10px] font-semibold text-accent">
                {digestTotal} moves
              </span>
            </div>
            <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
              {digestHighlights.length === 0 ? (
                <p className="text-xs text-slate-500 dark:text-zinc-400 py-4 text-center">
                  No changes recorded in the last 7 days.
                </p>
              ) : (
                digestHighlights.slice(0, 6).map((h, i) => (
                  <div
                    key={`${h.competitor_domain}-${i}`}
                    className="rounded-lg border border-slate-100 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950/60 p-2.5"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <EventBadge type={h.event_type} />
                      <span className="text-[10px] text-slate-400">{formatRelativeDate(h.occurred_at)}</span>
                    </div>
                    <p className="text-xs font-medium">{h.title}</p>
                    <p className="text-[11px] text-slate-500 dark:text-zinc-400">{h.competitor_name}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
