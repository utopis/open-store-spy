import React, { useEffect, useState } from 'react';
import {
  Activity,
  ArrowUpRight,
  Bell,
  Bookmark,
  Cpu,
  Eye,
  Flame,
  Menu,
  Moon,
  Percent,
  Settings,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import { api } from './api';
import { AdGalleryPage } from './pages/AdGalleryPage';
import { AlertsPage } from './pages/AlertsPage';
import { ChangeFeedPage } from './pages/ChangeFeedPage';
import { PricePromoPage } from './pages/PricePromoPage';
import { SettingsPage } from './pages/SettingsPage';
import { StoreDetailPage } from './pages/StoreDetailPage';
import { SwipeBoardsPage } from './pages/SwipeBoardsPage';
import { TechLeaderboardPage } from './pages/TechLeaderboardPage';
import { WatchlistPage } from './pages/WatchlistPage';
import type { AppMode } from './types';

type RouteKey = 'watchlist' | 'ads' | 'boards' | 'changes' | 'pricing' | 'tech' | 'alerts' | 'settings';

const NAV_ITEMS: Array<{
  key: RouteKey;
  label: string;
  Icon: React.ComponentType<{ className?: string }>;
}> = [
  { key: 'watchlist', label: 'Watchlist', Icon: Eye },
  { key: 'ads', label: 'Ad Gallery', Icon: Flame },
  { key: 'boards', label: 'Swipe Boards', Icon: Bookmark },
  { key: 'changes', label: 'Change Feed', Icon: Activity },
  { key: 'pricing', label: 'Price & Promo', Icon: Percent },
  { key: 'tech', label: 'Tech Leaderboard', Icon: Cpu },
  { key: 'alerts', label: 'Alerts & Digest', Icon: Bell },
  { key: 'settings', label: 'Settings & Connect', Icon: Settings },
];

export const App: React.FC = () => {
  const [route, setRoute] = useState<RouteKey>('watchlist');
  const [selectedStoreId, setSelectedStoreId] = useState<string | null>(null);
  const [mode, setMode] = useState<AppMode>('demo');
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    const saved =
      localStorage.getItem('oss_theme') ??
      localStorage.getItem('ot_theme') ??
      localStorage.getItem('ft_theme');
    return saved ? saved === 'dark' : true;
  });
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const refreshHealth = async () => {
    try {
      const h = await api.getHealth();
      setMode(h.mode);
    } catch {
      // ignore transient boot fetch error
    }
  };

  useEffect(() => {
    void refreshHealth();
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add('dark');
      localStorage.setItem('oss_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('oss_theme', 'light');
    }
  }, [darkMode]);

  const navigate = (key: RouteKey) => {
    setRoute(key);
    setSelectedStoreId(null);
    setMobileMenuOpen(false);
  };

  const openStore = (id: string) => {
    setSelectedStoreId(id);
    setRoute('watchlist');
  };

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900 dark:bg-transparent dark:text-zinc-100">
      {/* Mobile Sidebar Backdrop */}
      {mobileMenuOpen && (
        <div
          onClick={() => setMobileMenuOpen(false)}
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-[1px] lg:hidden"
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform border-r border-slate-200 dark:border-white/[0.07] bg-white dark:bg-[#0a0b12]/80 dark:backdrop-blur-xl transition-transform lg:static lg:translate-x-0 flex flex-col justify-between ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div>
          {/* AI Commerce Brand Wordmark */}
          <div className="border-b border-slate-200 dark:border-white/[0.07] px-4 py-4">
            <div className="flex items-center justify-between">
              <button onClick={() => navigate('watchlist')} className="text-left min-w-0">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600 text-white font-bold text-xs shadow-lg shadow-violet-500/25 ring-1 ring-white/15">
                    AI
                  </div>
                  <div className="min-w-0">
                    <span className="block text-[11px] font-bold tracking-[0.14em] uppercase text-slate-900 dark:text-white leading-none">
                      AI COMMERCE
                    </span>
                    <span className="block text-xs font-medium text-slate-500 dark:text-zinc-400 mt-1 truncate">
                      Open Store Spy
                    </span>
                  </div>
                </div>
              </button>
              <button
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="lg:hidden rounded p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-white/[0.06]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center rounded-md bg-emerald-500/10 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400 ring-1 ring-emerald-500/25">
                $0/MO OPEN SOURCE
              </span>
              {mode === 'demo' && (
                <span className="inline-flex items-center rounded-md bg-amber-500/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-amber-600 dark:text-amber-400 ring-1 ring-amber-500/30">
                  DEMO DATA
                </span>
              )}
            </div>
          </div>

          {/* Nav Links */}
          <nav className="space-y-1 p-3">
            {NAV_ITEMS.map(({ key, label, Icon }) => {
              const active = route === key && !selectedStoreId;
              return (
                <button
                  key={key}
                  onClick={() => navigate(key)}
                  className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-all ${
                    active
                      ? 'bg-gradient-to-r from-violet-500/20 to-indigo-500/10 text-violet-700 dark:text-violet-300 ring-1 ring-violet-500/30 shadow-sm'
                      : 'text-slate-600 dark:text-zinc-400 hover:bg-slate-100 dark:hover:bg-white/[0.04] hover:text-slate-900 dark:hover:text-zinc-100'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Sidebar Footer: Mode + Theme Toggle + AI Commerce Community CTA */}
        <div className="border-t border-slate-200 dark:border-white/[0.07] p-4 space-y-3">
          <div className="flex items-center justify-between rounded-lg border border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-950 px-3 py-2">
            <div className="flex items-center gap-2">
              <span
                className={`h-2 w-2 rounded-full ${
                  mode === 'live' ? 'bg-emerald-500 animate-pulse' : 'bg-amber-400'
                }`}
              />
              <span className="text-[11px] font-semibold uppercase tracking-wider">
                {mode === 'live' ? 'Live Mode' : 'Demo Data'}
              </span>
            </div>
            <button
              onClick={() => setDarkMode(!darkMode)}
              aria-label={darkMode ? 'Switch to light mode' : 'Switch to obsidian dark mode'}
              title={darkMode ? 'Switch to light mode' : 'Switch to obsidian dark mode'}
              className="rounded-md p-1 text-slate-500 dark:text-zinc-400 hover:bg-slate-200 dark:hover:bg-obsidian-800"
            >
              {darkMode ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            </button>
          </div>

          <a
            href="https://ai-commerce-community.up.railway.app"
            target="_blank"
            rel="noopener noreferrer"
            className="group block rounded-xl border border-accent/30 bg-accent/10 p-3 transition hover:border-accent/60 hover:bg-accent/15"
          >
            <div className="flex items-center justify-between gap-1.5">
              <span className="text-[11px] font-semibold text-accent">AI Commerce Community</span>
              <ArrowUpRight className="h-3.5 w-3.5 text-accent transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
            </div>
            <p className="mt-1 text-[10px] leading-relaxed text-slate-600 dark:text-zinc-400">
              Turn competitor insights into winning AI ads &amp; landing pages at scale.
            </p>
          </a>

          <p className="text-[10px] text-slate-400 dark:text-zinc-500 leading-relaxed">
            Open Store Spy · Free Trendtrack alternative · $0/mo · MIT
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Mobile Bar / Demo Data Banner */}
        <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-white/[0.07] bg-white/90 dark:bg-[#06070c]/80 backdrop-blur-xl px-4 lg:px-7 py-2.5 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden rounded-lg border border-slate-200 dark:border-obsidian-800 p-1.5 shrink-0"
            >
              <Menu className="h-4 w-4" />
            </button>

            {mode === 'demo' ? (
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-bold tracking-wide text-amber-500">
                  <Sparkles className="h-3 w-3" /> DEMO DATA
                </span>
                <span className="hidden sm:inline text-xs text-slate-500 dark:text-zinc-400">
                  Viewing 90 days of seeded DTC jewelry & beauty competitors.
                </span>
                <button
                  onClick={() => navigate('settings')}
                  className="text-xs font-medium text-accent hover:underline"
                >
                  Connect live tools →
                </button>
              </div>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-500">
                LIVE MODE · Daily Scheduler Active
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setDarkMode(!darkMode)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-obsidian-800 bg-slate-50 dark:bg-obsidian-900 px-2.5 py-1.5 text-xs font-medium text-slate-600 dark:text-zinc-300 hover:border-accent"
            >
              {darkMode ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
              <span className="hidden sm:inline">{darkMode ? 'Light' : 'Obsidian'}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-7 max-w-7xl w-full mx-auto">
          {selectedStoreId ? (
            <StoreDetailPage
              competitorId={selectedStoreId}
              onBack={() => setSelectedStoreId(null)}
              onDeleted={() => {
                setSelectedStoreId(null);
                void refreshHealth();
              }}
            />
          ) : route === 'watchlist' ? (
            <WatchlistPage onSelectStore={openStore} onModeRefresh={() => void refreshHealth()} />
          ) : route === 'ads' ? (
            <AdGalleryPage onSelectStore={openStore} />
          ) : route === 'boards' ? (
            <SwipeBoardsPage onSelectStore={openStore} />
          ) : route === 'changes' ? (
            <ChangeFeedPage onSelectStore={openStore} />
          ) : route === 'pricing' ? (
            <PricePromoPage />
          ) : route === 'tech' ? (
            <TechLeaderboardPage />
          ) : route === 'alerts' ? (
            <AlertsPage onGoToSettings={() => navigate('settings')} />
          ) : (
            <SettingsPage onModeRefresh={() => void refreshHealth()} />
          )}
        </main>
      </div>
    </div>
  );
};
