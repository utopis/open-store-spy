import React from 'react';
import {
  Cpu,
  FileDiff,
  Flame,
  Mail,
  Megaphone,
  PackageMinus,
  PackagePlus,
  Percent,
  Tag,
  TrendingUp,
} from 'lucide-react';

const EVENT_CONFIG: Record<
  string,
  { label: string; colorClass: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  product_launched: {
    label: 'Launch',
    colorClass: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
    Icon: PackagePlus,
  },
  product_removed: {
    label: 'Removed',
    colorClass: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
    Icon: PackageMinus,
  },
  sale_started: {
    label: 'Sale Started',
    colorClass: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
    Icon: Percent,
  },
  sale_ended: {
    label: 'Sale Ended',
    colorClass: 'bg-slate-500/15 text-slate-600 dark:text-zinc-400 border-slate-500/30',
    Icon: Tag,
  },
  price_change: {
    label: 'Price Change',
    colorClass: 'bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30',
    Icon: TrendingUp,
  },
  app_installed: {
    label: 'App Installed',
    colorClass: 'bg-violet-500/15 text-violet-600 dark:text-violet-400 border-violet-500/30',
    Icon: Cpu,
  },
  app_removed: {
    label: 'App Removed',
    colorClass: 'bg-orange-500/15 text-orange-600 dark:text-orange-400 border-orange-500/30',
    Icon: Cpu,
  },
  page_changed: {
    label: 'Page Diff',
    colorClass: 'bg-fuchsia-500/15 text-fuchsia-600 dark:text-fuchsia-400 border-fuchsia-500/30',
    Icon: FileDiff,
  },
  email_received: {
    label: 'Promo Email',
    colorClass: 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 border-indigo-500/30',
    Icon: Mail,
  },
  ad_launched: {
    label: 'Meta Ad Launched',
    colorClass: 'bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border-cyan-500/30',
    Icon: Megaphone,
  },
  ad_surge: {
    label: 'Meta Ad Surge',
    colorClass: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
    Icon: Flame,
  },
};

export const EVENT_TYPE_OPTIONS = [
  { value: 'all', label: 'All Events' },
  { value: 'product_launched', label: 'Product Launched' },
  { value: 'product_removed', label: 'Product Removed' },
  { value: 'sale_started', label: 'Sale Started' },
  { value: 'sale_ended', label: 'Sale Ended' },
  { value: 'price_change', label: 'Price Change' },
  { value: 'app_installed', label: 'App Installed' },
  { value: 'app_removed', label: 'App Removed' },
  { value: 'page_changed', label: 'Page Diff' },
  { value: 'email_received', label: 'Promo Email' },
  { value: 'ad_surge', label: 'Meta Ad Surge' },
  { value: 'ad_launched', label: 'Meta Ad Launched' },
];

export const EventBadge: React.FC<{ type: string }> = ({ type }) => {
  const cfg = EVENT_CONFIG[type] ?? {
    label: type.replace(/_/g, ' '),
    colorClass: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30',
    Icon: Tag,
  };
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap ${cfg.colorClass}`}
    >
      <Icon className="h-3 w-3" />
      {cfg.label}
    </span>
  );
};
