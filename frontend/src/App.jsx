import React, { useCallback, useEffect, useState } from 'react';
import { Database, Menu, Moon, RefreshCw, ShieldCheck, Sun } from 'lucide-react';
import AmbientBackground from './components/AmbientBackground';
import SidebarNav, { NAV_ITEMS } from './components/SidebarNav';
import DashboardOverview from './components/DashboardOverview';
import SingleAnalysisPanel from './components/SingleAnalysisPanel';
import BatchAnalysisPanel from './components/BatchAnalysisPanel';
import AnalyticsSections from './components/AnalyticsSections';

const getApiBaseUrl = () => {
  const host = typeof window !== 'undefined' && window.location.hostname ? window.location.hostname : 'localhost';
  return `http://${host}:8000`;
};

const API_BASE_URL = getApiBaseUrl();

export default function App() {
  const [theme, setTheme] = useState('dark');
  const [activeSection, setActiveSection] = useState('dashboard');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [dbStatus, setDbStatus] = useState('Checking...');
  const [apiError, setApiError] = useState('');
  const [loadingDash, setLoadingDash] = useState(false);

  const [timeframeDays, setTimeframeDays] = useState(30);
  const [customRange, setCustomRange] = useState({ start: '', end: '' });
  const [analytics, setAnalytics] = useState(null);
  const [currentThreatResult, setCurrentThreatResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [threatHistory, setThreatHistory] = useState([]);
  const [rules, setRules] = useState([]);
  const [lexiconCount, setLexiconCount] = useState(0);

  const isLight = theme === 'light';

  const fetchAnalytics = useCallback(async (daysVal = timeframeDays, rangeOverride = null) => {
    setLoadingDash(true);
    try {
      let url = `${API_BASE_URL}/api/v3/dashboard-analytics?days=${daysVal}`;
      if (rangeOverride?.start && rangeOverride?.end) {
        url += `&start_date=${encodeURIComponent(rangeOverride.start)}&end_date=${encodeURIComponent(rangeOverride.end)}`;
      }
      const res = await fetch(url);
      if (res.ok) {
        setAnalytics(await res.json());
        setApiError('');
      }
    } catch (err) {
      setApiError('Unable to reach backend analytics API.');
    } finally {
      setLoadingDash(false);
    }
  }, [timeframeDays]);

  const fetchAll = useCallback(async () => {
    try {
      const [hRes, tRes, rRes, lRes, hlRes] = await Promise.all([
        fetch(`${API_BASE_URL}/history?limit=100`).catch(() => null),
        fetch(`${API_BASE_URL}/api/v2/threat-history?limit=100`).catch(() => null),
        fetch(`${API_BASE_URL}/api/v2/rules`).catch(() => null),
        fetch(`${API_BASE_URL}/api/v2/lexicon`).catch(() => null),
        fetch(`${API_BASE_URL}/health`).catch(() => null),
      ]);
      if (hRes?.ok) setHistory(await hRes.json());
      if (tRes?.ok) setThreatHistory(await tRes.json());
      if (rRes?.ok) setRules(await rRes.json());
      if (lRes?.ok) {
        const ld = await lRes.json();
        setLexiconCount(ld.totalTerms || 0);
      }
      if (hlRes?.ok) {
        const hd = await hlRes.json();
        setDbStatus(hd.database === 'connected' ? 'Connected (SQLite/SQL)' : 'Offline');
      } else {
        setDbStatus('Offline');
      }
    } catch {
      setDbStatus('Offline');
    }
    fetchAnalytics();
  }, [fetchAnalytics]);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleTimeframeChange = (d) => {
    setTimeframeDays(d);
    setCustomRange({ start: '', end: '' });
    fetchAnalytics(d, null);
  };

  const handleApplyCustomRange = () => {
    if (customRange.start && customRange.end) {
      fetchAnalytics(timeframeDays, customRange);
    }
  };

  const handleSingleAnalysisComplete = (analysisObj) => {
    setCurrentThreatResult(analysisObj);
    fetchAll();
  };

  const currentNavLabel = NAV_ITEMS.find((i) => i.id === activeSection)?.label || 'Dashboard';
  const unreviewedCount = history.filter((h) => !h.moderator_action && h.is_bullying).length;

  return (
    <div
      data-soc-theme={isLight ? 'light' : 'dark'}
      className={`min-h-screen relative flex transition-colors duration-300 ${
        isLight ? 'bg-slate-50 text-slate-900' : 'bg-[#030712] text-slate-100'
      }`}
    >
      <AmbientBackground isLight={isLight} />

      {/* Desktop Left Sidebar Navigation */}
      <div className="hidden md:block shrink-0 z-20">
        <SidebarNav
          activeSection={activeSection}
          onSelect={(sec) => setActiveSection(sec)}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
          isLight={isLight}
          alertCount={unreviewedCount}
        />
      </div>

      {/* Mobile Drawer Overlay */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <div className="w-64 h-full">
            <SidebarNav
              activeSection={activeSection}
              onSelect={(sec) => { setActiveSection(sec); setMobileMenuOpen(false); }}
              collapsed={false}
              onToggleCollapse={() => setMobileMenuOpen(false)}
              isLight={isLight}
              alertCount={unreviewedCount}
            />
          </div>
          <div className="flex-1 bg-black/60" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      {/* Main Content Workspace */}
      <div className="flex-1 min-w-0 relative z-10 flex flex-col">
        {/* Top Bar */}
        <header
          className={`sticky top-0 z-20 px-4 sm:px-6 py-3.5 border-b flex flex-wrap items-center justify-between gap-3 backdrop-blur-md ${
            isLight ? 'bg-white/90 border-slate-200' : 'bg-[#050b18]/85 border-slate-800/90'
          }`}
        >
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden p-2 rounded-lg border border-slate-700 text-slate-300"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div>
              <h1 className="font-orbitron text-sm sm:text-base font-extrabold tracking-wide flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-[#00E5FF]" />
                <span>{currentNavLabel}</span>
              </h1>
              <p className="text-[11px] font-mono text-slate-400">
                Cyberbullying Detection &amp; Code-Mixed NLP Threat Intelligence Platform
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs font-mono">
            <div
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border ${
                isLight
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border-slate-800 bg-[#030712]/60 text-emerald-400'
              }`}
            >
              <Database className="w-3.5 h-3.5" />
              <span>{dbStatus}</span>
            </div>
            <button
              onClick={fetchAll}
              disabled={loadingDash}
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border ${
                isLight
                  ? 'border-sky-300 bg-sky-50 text-sky-700 hover:bg-sky-100'
                  : 'border-cyan-500/40 bg-cyan-500/10 text-[#00E5FF] hover:bg-cyan-500/20'
              }`}
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingDash ? 'animate-spin' : ''}`} /> Refresh
            </button>
            <button
              onClick={() => setTheme(isLight ? 'dark' : 'light')}
              className={`p-1.5 rounded-lg border ${
                isLight
                  ? 'border-slate-300 bg-white text-slate-700 hover:border-sky-500'
                  : 'border-slate-700 text-slate-300 hover:border-cyan-400'
              }`}
              title="Toggle theme"
            >
              {isLight ? <Moon className="w-4 h-4 text-indigo-600" /> : <Sun className="w-4 h-4 text-amber-400" />}
            </button>
          </div>
        </header>

        {/* Active View Body */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1600px] w-full mx-auto">
          {apiError && (
            <div className="mb-4 p-3 rounded-xl border border-red-500/40 bg-red-500/15 text-red-300 text-xs font-mono">
              {apiError}
            </div>
          )}

          {activeSection === 'dashboard' && (
            <DashboardOverview
              analytics={analytics}
              currentThreatResult={currentThreatResult}
              timeframeDays={timeframeDays}
              onTimeframeChange={handleTimeframeChange}
              customRange={customRange}
              onCustomRangeChange={setCustomRange}
              onApplyCustomRange={handleApplyCustomRange}
              isLight={isLight}
            />
          )}

          {activeSection === 'single-analysis' && (
            <SingleAnalysisPanel
              apiBaseUrl={API_BASE_URL}
              onAnalysisComplete={handleSingleAnalysisComplete}
              isLight={isLight}
            />
          )}

          {activeSection === 'batch-analysis' && (
            <BatchAnalysisPanel apiBaseUrl={API_BASE_URL} isLight={isLight} />
          )}

          {!['dashboard', 'single-analysis', 'batch-analysis'].includes(activeSection) && (
            <AnalyticsSections
              activeSection={activeSection}
              analytics={analytics}
              currentThreatResult={currentThreatResult}
              rules={rules}
              lexiconCount={lexiconCount}
              history={history}
              threatHistory={threatHistory}
              apiBaseUrl={API_BASE_URL}
              dbStatus={dbStatus}
              theme={theme}
              onToggleTheme={() => setTheme(isLight ? 'dark' : 'light')}
              onRefreshAll={fetchAll}
              onNavigate={setActiveSection}
              isLight={isLight}
            />
          )}
        </main>
      </div>
    </div>
  );
}
