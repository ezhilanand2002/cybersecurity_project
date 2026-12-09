import React from 'react';
import {
  LayoutDashboard,
  MessageSquareWarning,
  Layers,
  Radar,
  Languages,
  ShieldAlert,
  Link2,
  Cpu,
  UserCheck,
  History,
  FileSpreadsheet,
  Settings,
  ShieldCheck,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'single-analysis', label: 'Single Message Analysis', icon: MessageSquareWarning },
  { id: 'batch-analysis', label: 'Batch Analysis', icon: Layers },
  { id: 'threat-intel', label: 'Threat Intelligence', icon: Radar },
  { id: 'language-analytics', label: 'Language Analytics', icon: Languages },
  { id: 'severity-analytics', label: 'Severity Analytics', icon: ShieldAlert },
  { id: 'url-security', label: 'URL Security', icon: Link2 },
  { id: 'model-performance', label: 'Model Performance', icon: Cpu },
  { id: 'moderator-console', label: 'Moderator Console', icon: UserCheck },
  { id: 'scan-history', label: 'Scan History', icon: History },
  { id: 'reports', label: 'Reports', icon: FileSpreadsheet },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export default function SidebarNav({ activeSection, onSelect, collapsed, onToggleCollapse, isLight, alertCount = 0 }) {
  return (
    <aside
      className={`sticky top-0 h-screen z-20 flex flex-col border-r transition-all duration-200 ${
        collapsed ? 'w-[72px]' : 'w-64'
      } ${
        isLight
          ? 'bg-white/95 border-slate-200 text-slate-800'
          : 'bg-[#050b18]/95 border-slate-800/90 text-slate-200 backdrop-blur-md'
      }`}
    >
      {/* Brand header */}
      <div className={`flex items-center justify-between px-4 py-4 border-b ${isLight ? 'border-slate-200' : 'border-slate-800/80'}`}>
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="p-2 rounded-lg bg-cyan-500/15 border border-cyan-500/40 shrink-0">
            <ShieldCheck className="w-5 h-5 text-[#00E5FF]" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="font-orbitron text-xs font-extrabold tracking-wider text-[#00E5FF]">CYBERGUARD SOC</div>
              <div className="text-[10px] font-mono text-slate-400">NLP Threat Intel v3.0</div>
            </div>
          )}
        </div>
        <button
          onClick={onToggleCollapse}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className={`p-1.5 rounded-lg border transition-colors ${
            isLight ? 'border-slate-200 hover:bg-slate-100 text-slate-600' : 'border-slate-800 hover:bg-slate-800 text-slate-400'
          }`}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeSection === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelect(item.id)}
              title={collapsed ? item.label : undefined}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-medium transition-all ${
                active
                  ? isLight
                    ? 'bg-cyan-50 text-cyan-700 border border-cyan-300 shadow-sm'
                    : 'bg-cyan-500/15 text-[#00E5FF] border border-cyan-500/40 shadow-[0_0_15px_rgba(0,229,255,0.12)]'
                  : isLight
                  ? 'text-slate-600 hover:bg-slate-100 border border-transparent'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900/70 border border-transparent'
              }`}
            >
              <span className="flex items-center gap-2.5 truncate">
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-[#00E5FF]' : ''}`} />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </span>
              {!collapsed && item.id === 'moderator-console' && alertCount > 0 && (
                <span className="px-1.5 py-0.5 text-[10px] font-mono rounded-full bg-red-500/20 text-red-400 border border-red-500/40">
                  {alertCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {!collapsed && (
        <div className={`px-4 py-3 border-t text-[10px] font-mono ${isLight ? 'border-slate-200 text-slate-500' : 'border-slate-800/80 text-slate-500'}`}>
          <div>Phase 5 Stack • FastAPI + React</div>
          <div className="text-emerald-400 mt-0.5">Human-Controlled Moderation</div>
        </div>
      )}
    </aside>
  );
}
