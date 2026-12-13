import React, { useEffect, useState } from 'react';
import { ArrowUpRight, Moon, Radar, Sun } from 'lucide-react';
import { api } from './api';
import { AdGalleryPage } from './pages/AdGalleryPage';
import { AlertsPage } from './pages/AlertsPage';
import { DiscoverPage } from './pages/DiscoverPage';
import { ChangeFeedPage } from './pages/ChangeFeedPage';
import { PricePromoPage } from './pages/PricePromoPage';
import { SettingsPage } from './pages/SettingsPage';
import { StoreDetailPage } from './pages/StoreDetailPage';
import { SwipeBoardsPage } from './pages/SwipeBoardsPage';
import { TechLeaderboardPage } from './pages/TechLeaderboardPage';
import { WatchlistPage } from './pages/WatchlistPage';
import type { AppMode } from './types';

type RouteKey = 'discover' | 'watchlist' | 'ads' | 'boards' | 'changes' | 'pricing' | 'tech' | 'alerts' | 'settings';

const NAV_ITEMS: Array<{ key: RouteKey; label: string }> = [
  { key: 'discover', label: 'Discover' },
  { key: 'watchlist', label: 'Watchlist' },
  { key: 'ads', label: 'Ads' },
  { key: 'boards', label: 'Boards' },
  { key: 'changes', label: 'Changes' },
  { key: 'pricing', label: 'Pricing' },
  { key: 'tech', label: 'Tech' },
  { key: 'alerts', label: 'Alerts' },
];

export const App: React.FC = () => {
  const [route, setRoute] = useState<RouteKey>('discover');
  const [selectedStoreId, setSelectedStoreId] = useState<string | null>(null);
  const [mode, setMode] = useState<AppMode>('demo');
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem('oss_theme_v3') === 'dark';
    } catch {
      return false;
    }
  });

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
      localStorage.setItem('oss_theme_v3', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('oss_theme_v3', 'light');
    }
  }, [darkMode]);

  const navigate = (key: RouteKey) => {
    setRoute(key);
    setSelectedStoreId(null);
  };

  const openStore = (id: string) => {
    setSelectedStoreId(id);
    setRoute('watchlist');
  };

  return (
    <div className="min-h-screen bg-[#f8f9fb] text-[#111827] dark:bg-[#0d0f14] dark:text-zinc-100">
      <header className="sticky top-0 z-40 border-b border-[#e4e7ec] bg-white/90 backdrop-blur-md dark:border-zinc-800 dark:bg-[#0d0f14]/90">
        <div className="mx-auto flex h-16 max-w-[1360px] items-center justify-between gap-6 px-6 lg:px-8">
          {/* Sharp Deep-Ink Brand Badge with Warm Amber Accent */}
          <button type="button" onClick={() => navigate('discover')} className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#111827] text-[#f59e0b] shadow-[0_1px_2px_rgba(16,24,40,0.12)] ring-1 ring-black/10 dark:bg-[#181c24] dark:ring-white/10">
              <Radar className="h-4 w-4 stroke-[2.2]" />
            </span>
            <div className="flex flex-col items-start leading-none">
              <span className="font-serif text-[21px] tracking-[-0.01em] text-[#111827] dark:text-white">
                Store Spy
              </span>
              <span className="mt-0.5 text-[9.5px] font-mono font-medium uppercase tracking-[0.14em] text-[#d97706]">
                Intel Terminal
              </span>
            </div>
          </button>

          {/* Architectural Navigation Pills */}
          <nav className="hidden items-center gap-1 md:flex">
            {NAV_ITEMS.map(({ key, label }) => {
              const active = route === key && !selectedStoreId;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => navigate(key)}
                  className={`rounded-full px-3.5 py-1.5 text-[13px] transition ${
                    active
                      ? 'bg-[#fef3c7] font-semibold text-[#b45309] ring-1 ring-[#f59e0b]/30 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-500/30'
                      : 'font-medium text-[#4b5563] hover:bg-[#f3f4f6] hover:text-[#111827] dark:text-zinc-400 dark:hover:bg-white/5 dark:hover:text-white'
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </nav>

          {/* Right Controls */}
          <div className="flex items-center gap-2">
            {mode === 'demo' && (
              <span className="hidden items-center gap-1.5 rounded-full border border-[#e4e7ec] bg-[#f8f9fb] px-2.5 py-1 text-[11.5px] font-medium text-[#4b5563] lg:inline-flex dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-400">
                <span className="h-1.5 w-1.5 rounded-full bg-[#d97706]" /> Sample data
              </span>
            )}
            <button
              type="button"
              onClick={() => navigate('settings')}
              className="rounded-lg bg-[#111827] px-3.5 py-2 text-[12.5px] font-medium text-white shadow-[0_1px_2px_rgba(16,24,40,0.08)] transition hover:bg-[#1f2937] dark:bg-[#d97706] dark:text-white dark:hover:bg-[#b45309]"
            >
              {mode === 'demo' ? 'Connect' : 'Settings'}
            </button>
            <button
              type="button"
              onClick={() => setDarkMode(!darkMode)}
              aria-label={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
              title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-[#e4e7ec] bg-white text-[#4b5563] shadow-[0_1px_2px_rgba(16,24,40,0.05)] transition hover:border-[#d97706]/50 hover:text-[#111827] dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:border-amber-500/40 dark:hover:text-amber-300"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Mobile Nav Strip */}
        <div className="flex gap-1 overflow-x-auto border-t border-[#e4e7ec] px-6 py-2 md:hidden dark:border-zinc-800">
          {NAV_ITEMS.map(({ key, label }) => {
            const active = route === key && !selectedStoreId;
            return (
              <button
                key={key}
                type="button"
                onClick={() => navigate(key)}
                className={`whitespace-nowrap rounded-full px-3 py-1 text-[12.5px] transition ${
                  active
                    ? 'bg-[#fef3c7] font-semibold text-[#b45309] ring-1 ring-[#f59e0b]/30 dark:bg-amber-500/15 dark:text-amber-300'
                    : 'text-[#4b5563] dark:text-zinc-400'
                }`}
              >
                {label}
              </button>
            );
          })}
        </div>
      </header>

      <main className={`mx-auto w-full max-w-[1360px] px-6 pb-24 lg:px-8 ${route === 'discover' && !selectedStoreId ? '' : 'pt-8'}`}>
        {selectedStoreId ? (
          <StoreDetailPage
            competitorId={selectedStoreId}
            onBack={() => setSelectedStoreId(null)}
            onDeleted={() => {
              setSelectedStoreId(null);
              void refreshHealth();
            }}
          />
        ) : route === 'discover' ? (
          <DiscoverPage onOpenStore={openStore} />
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

      <footer className="border-t border-[#e4e7ec] bg-white/60 dark:border-zinc-800 dark:bg-[#0d0f14]">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-center justify-between gap-3 px-6 py-5 text-[12px] text-[#6b7280] lg:px-8 dark:text-zinc-400">
          <span>Open Store Spy · Competitive Intelligence Terminal · $0/mo · MIT</span>
          <a
            href="https://ai-commerce-community.up.railway.app"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 font-medium text-[#b45309] hover:text-[#d97706] dark:text-amber-400"
          >
            AI Commerce Community <ArrowUpRight className="h-3.5 w-3.5" />
          </a>
        </div>
      </footer>
    </div>
  );
};
