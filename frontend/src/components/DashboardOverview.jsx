import React, { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Clock,
  Cpu,
  Globe,
  HelpCircle,
  Link2,
  MessageSquare,
  Radar as RadarIcon,
  Shield,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

const KPI_ICON_MAP = {
  total_analyzed: MessageSquare,
  total_threats: ShieldAlert,
  safe_messages: ShieldCheck,
  low_severity: AlertTriangle,
  medium_severity: AlertTriangle,
  high_severity: ShieldAlert,
  avg_score: Activity,
  detection_accuracy: Cpu,
  avg_latency: Clock,
  suspicious_urls: Link2,
  code_mixed: Globe,
  threat_rate: TrendingUp,
};

const SEV_COLORS = {
  NONE: '#10b981',
  LOW: '#eab308',
  MEDIUM: '#f59e0b',
  HIGH: '#ef4444',
};

const LANG_COLORS_DARK = ['#00E5FF', '#8b5cf6', '#10b981', '#0ea5e9', '#f59e0b'];
const LANG_COLORS_LIGHT = ['#0284c7', '#7c3aed', '#059669', '#2563eb', '#d97706'];

export default function DashboardOverview({
  analytics,
  currentThreatResult,
  timeframeDays,
  onTimeframeChange,
  customRange,
  onCustomRangeChange,
  onApplyCustomRange,
  isLight,
}) {
  const [selectedVector, setSelectedVector] = useState(null);
  const [trendGranularity, setTrendGranularity] = useState('daily');
  const [langChartMode, setLangChartMode] = useState('bar');
  const [showExtendedCharts, setShowExtendedCharts] = useState(true);
  const [chartLangFilter, setChartLangFilter] = useState('ALL');

  const cardCls = isLight
    ? 'bg-white/95 border-slate-200 shadow-sm text-slate-900'
    : 'bg-[#081023]/90 border-slate-800/90 text-slate-100';
  const subBoxCls = isLight
    ? 'bg-slate-50/90 border-slate-200/90 text-slate-800'
    : 'bg-[#030712]/55 border-slate-800/80 text-slate-100';
  const gridStroke = isLight ? '#cbd5e1' : '#1e293b';
  const axisStroke = isLight ? '#475569' : '#94a3b8';
  const accentText = isLight ? 'text-sky-700' : 'text-[#00E5FF]';
  const subHeadingText = isLight ? 'text-indigo-700' : 'text-cyan-300';
  const mutedText = isLight ? 'text-slate-500' : 'text-slate-400';
  const langPalette = isLight ? LANG_COLORS_LIGHT : LANG_COLORS_DARK;

  const tooltipStyle = {
    backgroundColor: isLight ? '#ffffff' : '#050b18',
    borderColor: isLight ? '#cbd5e1' : '#1e293b',
    color: isLight ? '#0f172a' : '#f8fafc',
    fontSize: '11px',
    borderRadius: '8px',
  };

  const kpis = analytics?.kpis || [];

  const vectors10 = useMemo(() => {
    if (currentThreatResult?.threatVectors?.length === 10) {
      return currentThreatResult.threatVectors;
    }
    const baseNames = [
      'Credential Theft', 'Urgency Manipulation', 'Financial Fraud', 'Phishing Patterns',
      'Malicious URL Indicators', 'Code-Mixed Language Density', 'Direct Threat Indicators',
      'Harassment and Abuse', 'Identity Impersonation', 'Personal Information Exposure',
    ];
    return baseNames.map((name) => ({
      category: name,
      score: 0,
      riskClassification: 'SAFE',
      indicatorCount: 0,
      exampleIndicators: [],
      explanation: 'Run a Single Message Analysis to inspect real-time 10-vector threat attribution.',
      confidence: 0,
    }));
  }, [currentThreatResult]);

  const activeVector = selectedVector || vectors10[0];

  const langStats = useMemo(() => {
    const raw = analytics?.languageStats || [];
    if (chartLangFilter === 'ALL') return raw;
    return raw.filter((l) => l.language === chartLangFilter);
  }, [analytics, chartLangFilter]);

  const severityBreakdown = analytics?.severityBreakdown || [];

  const trendSeries = useMemo(() => {
    if (trendGranularity === 'hourly') {
      return (analytics?.hourlyTrends || []).map((h) => ({ label: h.hour, ...h }));
    }
    const daily = analytics?.dailyTrends || [];
    if (trendGranularity === 'daily') {
      return daily.map((d) => ({ label: d.date, ...d }));
    }
    const grouped = {};
    daily.forEach((d) => {
      const dt = new Date(d.date);
      let bucket = d.date;
      if (trendGranularity === 'weekly') {
        const start = new Date(dt);
        start.setDate(dt.getDate() - dt.getDay());
        bucket = start.toISOString().slice(0, 10);
      } else if (trendGranularity === 'monthly') {
        bucket = d.date.slice(0, 7);
      }
      if (!grouped[bucket]) {
        grouped[bucket] = { label: bucket, total: 0, NONE: 0, LOW: 0, MEDIUM: 0, HIGH: 0, urls: 0, riskSum: 0 };
      }
      grouped[bucket].total += d.total;
      grouped[bucket].NONE += d.NONE;
      grouped[bucket].LOW += d.LOW;
      grouped[bucket].MEDIUM += d.MEDIUM;
      grouped[bucket].HIGH += d.HIGH;
      grouped[bucket].urls += d.urls;
      grouped[bucket].riskSum += d.riskSum;
    });
    return Object.values(grouped)
      .sort((a, b) => a.label.localeCompare(b.label))
      .map((g) => ({ ...g, avgRisk: Number((g.riskSum / Math.max(1, g.total)).toFixed(1)) }));
  }, [analytics, trendGranularity]);

  const modelPerfBars = useMemo(() => {
    const tv1 = analytics?.modelBenchmarks?.test_sets?.test_v1 || {};
    const order = [
      ['RichTFIDF_LogReg', 'LogReg'],
      ['RichTFIDF_CalibratedLinearSVC', 'Linear SVM'],
      ['RichTFIDF_SGD', 'SGD LogLoss'],
      ['BiLSTM_V2', 'BiLSTM'],
      ['DistilBERT_V2', 'DistilBERT'],
      ['Phase5_OptStack_Final', 'Hybrid Stack'],
    ];
    return order
      .filter(([k]) => tv1[k])
      .map(([k, lbl]) => ({
        model: lbl,
        accuracy: Number((tv1[k].accuracy * 100).toFixed(2)),
        macroF1: Number((tv1[k].f1_macro * 100).toFixed(2)),
        binaryAcc: Number((tv1[k].binary_collapsed_acc * 100).toFixed(2)),
      }));
  }, [analytics]);

  const cmMatrix = analytics?.modelBenchmarks?.test_sets?.test_v1?.Phase5_OptStack_Final?.confusion_matrix || [];
  const totalTp = cmMatrix.reduce((acc, row, idx) => acc + (row[idx] || 0), 0);
  const totalN = cmMatrix.reduce((acc, row) => acc + row.reduce((a, b) => a + b, 0), 0);
  const fpFnCompare = [
    { name: 'Correct (Diag TP)', value: totalTp },
    { name: 'Misclassified (FP/FN)', value: Math.max(0, totalN - totalTp) },
  ];

  const urlChartData = [
    { name: 'Suspicious URLs', count: analytics?.kpis?.find((k) => k.key === 'suspicious_urls')?.value || 0 },
    { name: 'High-Risk Scanned', count: analytics?.kpis?.find((k) => k.key === 'high_severity')?.value || 0 },
    { name: 'Safe Scans', count: analytics?.kpis?.find((k) => k.key === 'safe_messages')?.value || 0 },
  ];

  const emptyStateNotice = (msg) => (
    <div className={`h-52 flex flex-col items-center justify-center text-center px-4 text-xs border border-dashed rounded-xl ${isLight ? 'border-slate-300 text-slate-500 bg-white/60' : 'border-slate-700/70 text-slate-400'}`}>
      <Activity className="w-6 h-6 text-sky-500/70 mb-2" />
      <span>{msg}</span>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* SECTION A: THREAT INTELLIGENCE OVERVIEW (12 KPI CARDS) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className={`font-orbitron text-sm font-bold uppercase tracking-wider ${accentText}`}>
            A. Threat Intelligence Overview
          </h2>
          <p className={`text-xs ${mutedText}`}>
            Live SQLite/MySQL scan metrics &amp; frozen Phase 5 model telemetry (zero fabricated values)
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {[1, 7, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => onTimeframeChange(d)}
              className={`px-2.5 py-1 rounded-lg font-mono border transition-colors ${
                timeframeDays === d
                  ? isLight
                    ? 'bg-sky-100 text-sky-800 border-sky-400 font-semibold'
                    : 'bg-cyan-500/20 text-[#00E5FF] border-cyan-500/50'
                  : isLight
                  ? 'bg-white border-slate-300 text-slate-600 hover:bg-slate-50'
                  : 'bg-slate-900 border-slate-800 text-slate-400'
              }`}
            >
              {d === 1 ? '24h' : `${d}d`}
            </button>
          ))}
          <input
            type="date"
            value={customRange.start}
            onChange={(e) => onCustomRangeChange({ ...customRange, start: e.target.value })}
            className={`px-2 py-1 rounded-lg border text-[11px] font-mono ${isLight ? 'bg-white border-slate-300 text-slate-800' : 'bg-[#030712] border-slate-800 text-slate-200'}`}
          />
          <input
            type="date"
            value={customRange.end}
            onChange={(e) => onCustomRangeChange({ ...customRange, end: e.target.value })}
            className={`px-2 py-1 rounded-lg border text-[11px] font-mono ${isLight ? 'bg-white border-slate-300 text-slate-800' : 'bg-[#030712] border-slate-800 text-slate-200'}`}
          />
          <button
            onClick={onApplyCustomRange}
            className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] font-mono"
          >
            Apply Range
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {kpis.map((kpi) => {
          const Icon = KPI_ICON_MAP[kpi.key] || Shield;
          return (
            <div
              key={kpi.key}
              className={`rounded-2xl p-4 border relative group transition-all ${
                isLight ? 'hover:border-sky-400 hover:shadow-md' : 'hover:border-cyan-500/40'
              } ${cardCls}`}
            >
              <div className="flex items-start justify-between gap-2">
                <span className={`text-[11px] font-mono uppercase tracking-wide ${mutedText}`}>{kpi.title}</span>
                <div className="flex items-center gap-1.5">
                  <span title={kpi.tooltip} className={`cursor-help ${isLight ? 'text-slate-400 hover:text-sky-600' : 'text-slate-500 hover:text-[#00E5FF]'}`}>
                    <HelpCircle className="w-3.5 h-3.5" />
                  </span>
                  <div className={`p-1.5 rounded-lg border ${isLight ? 'bg-sky-50 border-sky-200' : 'bg-cyan-500/10 border-cyan-500/30'}`}>
                    <Icon className={`w-3.5 h-3.5 ${accentText}`} />
                  </div>
                </div>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <div className="font-orbitron text-xl font-extrabold">
                  {kpi.value}
                  <span className={`text-xs font-mono ${mutedText}`}>{kpi.unit}</span>
                </div>
                {kpi.deltaPct !== null && kpi.deltaPct !== undefined ? (
                  <span
                    className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                      kpi.deltaPct >= 0
                        ? isLight ? 'bg-emerald-100 text-emerald-700' : 'bg-emerald-500/15 text-emerald-400'
                        : isLight ? 'bg-amber-100 text-amber-700' : 'bg-amber-500/15 text-amber-400'
                    }`}
                  >
                    {kpi.deltaPct >= 0 ? '+' : ''}{kpi.deltaPct}% vs prior
                  </span>
                ) : (
                  <span className={`text-[10px] font-mono ${mutedText}`}>Live window</span>
                )}
              </div>
              <p className={`mt-1.5 text-[11px] ${mutedText}`}>{kpi.desc}</p>
            </div>
          );
        })}
      </div>

      {/* SECTION B: EXPANDED 10-VECTOR NLP THREAT RADAR + CLICKABLE INSPECTOR */}
      <div className={`rounded-2xl p-5 border ${cardCls}`}>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <RadarIcon className={`w-4 h-4 ${isLight ? 'text-indigo-600' : 'text-[#8b5cf6]'}`} />
            <h3 className="font-orbitron text-xs font-bold uppercase tracking-wider">
              B. 10-Vector NLP Threat Radar (Click any vector row to inspect details)
            </h3>
          </div>
          <span className={`text-[11px] font-mono ${accentText}`}>
            {currentThreatResult ? `Showing active scan #${currentThreatResult.assessmentId}` : 'Run analysis to populate live vectors'}
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-center">
          <div className="lg:col-span-6 h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="72%" data={vectors10}>
                <PolarGrid stroke={gridStroke} />
                <PolarAngleAxis dataKey="category" tick={{ fill: axisStroke, fontSize: 9 }} />
                <PolarRadiusAxis domain={[0, 100]} tick={{ fill: axisStroke, fontSize: 9 }} />
                <Radar
                  name="Threat Vector Score"
                  dataKey="score"
                  stroke={isLight ? '#0284c7' : '#00E5FF'}
                  fill={isLight ? '#0284c7' : '#00E5FF'}
                  fillOpacity={isLight ? 0.25 : 0.35}
                />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
              </RadarChart>
            </ResponsiveContainer>
          </div>

          <div className="lg:col-span-6 space-y-2">
            <div className="grid grid-cols-2 gap-1.5 max-h-56 overflow-y-auto pr-1">
              {vectors10.map((vec) => {
                const isActive = activeVector?.category === vec.category;
                const badgeCls =
                  vec.riskClassification === 'HIGH'
                    ? isLight ? 'text-red-700 bg-red-100 border-red-300' : 'text-red-400 bg-red-500/15 border-red-500/40'
                    : vec.riskClassification === 'MEDIUM'
                    ? isLight ? 'text-amber-700 bg-amber-100 border-amber-300' : 'text-amber-400 bg-amber-500/15 border-amber-500/40'
                    : vec.riskClassification === 'LOW'
                    ? isLight ? 'text-yellow-700 bg-yellow-100 border-yellow-300' : 'text-yellow-400 bg-yellow-500/15 border-yellow-500/40'
                    : isLight ? 'text-emerald-700 bg-emerald-100 border-emerald-300' : 'text-emerald-400 bg-emerald-500/15 border-emerald-500/40';
                return (
                  <button
                    key={vec.category}
                    onClick={() => setSelectedVector(vec)}
                    className={`p-2 rounded-xl border text-left transition-all ${
                      isActive
                        ? isLight ? 'border-sky-500 bg-sky-50' : 'border-cyan-400 bg-cyan-500/10'
                        : isLight
                        ? 'border-slate-200 bg-slate-50/70 hover:bg-slate-100'
                        : 'border-slate-800 hover:bg-slate-900'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="text-[11px] font-semibold truncate">{vec.category}</span>
                      <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded border ${badgeCls}`}>
                        {vec.score}
                      </span>
                    </div>
                    <div className={`text-[10px] font-mono mt-0.5 ${mutedText}`}>
                      {vec.indicatorCount} cues • Conf {(vec.confidence * 100).toFixed(0)}%
                    </div>
                  </button>
                );
              })}
            </div>

            {activeVector && (
              <div className={`p-3 rounded-xl border text-xs ${subBoxCls}`}>
                <div className="flex items-center justify-between font-mono mb-1">
                  <span className={`${accentText} font-bold`}>{activeVector.category}</span>
                  <span>
                    Score: {activeVector.score}/100 • {activeVector.riskClassification} • Conf: {(activeVector.confidence * 100).toFixed(1)}%
                  </span>
                </div>
                <p className={`text-[11px] ${mutedText}`}>{activeVector.explanation}</p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {activeVector.exampleIndicators?.length > 0 ? (
                    activeVector.exampleIndicators.map((ind, idx) => (
                      <span
                        key={idx}
                        className={`px-2 py-0.5 rounded border text-[10px] font-mono ${
                          isLight ? 'bg-indigo-50 text-indigo-700 border-indigo-200' : 'bg-purple-500/15 text-purple-300 border-purple-500/30'
                        }`}
                      >
                        {ind}
                      </span>
                    ))
                  ) : (
                    <span className={`text-[10px] font-mono ${mutedText}`}>No matching indicators flagged.</span>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* SECTION C & D: LANGUAGE DISTRIBUTION & THREAT SEVERITY BREAKDOWN */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className={`rounded-2xl p-5 border ${cardCls}`}>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h3 className="font-orbitron text-xs font-bold uppercase tracking-wider">C. Language Distribution Analytics</h3>
            <div className="flex items-center gap-1.5">
              {['bar', 'doughnut', 'stacked'].map((m) => (
                <button
                  key={m}
                  onClick={() => setLangChartMode(m)}
                  className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase border ${
                    langChartMode === m
                      ? isLight ? 'border-sky-500 text-sky-700 bg-sky-50 font-semibold' : 'border-cyan-400 text-[#00E5FF] bg-cyan-500/10'
                      : isLight ? 'border-slate-300 text-slate-600' : 'border-slate-700 text-slate-400'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          {analytics?.totalDbEvents > 0 ? (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                {langChartMode === 'doughnut' ? (
                  <PieChart>
                    <Pie data={langStats.filter((x) => x.count > 0)} dataKey="count" nameKey="language" innerRadius={48} outerRadius={78} paddingAngle={3}>
                      {langStats.map((_, i) => (
                        <Cell key={i} fill={langPalette[i % langPalette.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                  </PieChart>
                ) : langChartMode === 'stacked' ? (
                  <BarChart data={langStats}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="language" stroke={axisStroke} fontSize={9} />
                    <YAxis stroke={axisStroke} fontSize={10} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                    <Bar dataKey="NONE" stackId="s" fill={SEV_COLORS.NONE} />
                    <Bar dataKey="LOW" stackId="s" fill={SEV_COLORS.LOW} />
                    <Bar dataKey="MEDIUM" stackId="s" fill={SEV_COLORS.MEDIUM} />
                    <Bar dataKey="HIGH" stackId="s" fill={SEV_COLORS.HIGH} />
                  </BarChart>
                ) : (
                  <BarChart data={langStats}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="language" stroke={axisStroke} fontSize={9} />
                    <YAxis stroke={axisStroke} fontSize={10} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                    <Bar dataKey="count" name="Messages" radius={[4, 4, 0, 0]}>
                      {langStats.map((_, i) => (
                        <Cell key={i} fill={langPalette[i % langPalette.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                )}
              </ResponsiveContainer>
            </div>
          ) : (
            emptyStateNotice('No scan messages logged in database yet. Run a single or batch analysis to view language breakdowns.')
          )}
        </div>

        <div className={`rounded-2xl p-5 border ${cardCls}`}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-orbitron text-xs font-bold uppercase tracking-wider">D. Threat Severity Breakdown</h3>
            <span className={`text-[10px] font-mono ${mutedText}`}>NONE / LOW / MEDIUM / HIGH</span>
          </div>

          {analytics?.totalDbEvents > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 items-center">
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={severityBreakdown.filter((s) => s.count > 0)} dataKey="count" nameKey="severity" innerRadius={44} outerRadius={72} paddingAngle={4}>
                      {severityBreakdown.filter((s) => s.count > 0).map((s) => (
                        <Cell key={s.severity} fill={SEV_COLORS[s.severity] || '#64748b'} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2">
                {severityBreakdown.map((s) => (
                  <div key={s.severity} className={`p-2 rounded-lg border text-[11px] ${subBoxCls}`}>
                    <div className="flex justify-between font-mono font-bold">
                      <span style={{ color: SEV_COLORS[s.severity] }}>{s.severity}</span>
                      <span>
                        {s.count} ({s.pct}%)
                      </span>
                    </div>
                    <div className={`text-[10px] mt-0.5 truncate ${mutedText}`}>
                      Conf: {(s.avgConfidence * 100).toFixed(1)}% • Top: {s.topCategory}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            emptyStateNotice('No severity events available in active date window.')
          )}
        </div>
      </div>

      {/* SECTION E: THREAT RISK TREND ANALYSIS */}
      <div className={`rounded-2xl p-5 border ${cardCls}`}>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-red-500" />
            <h3 className="font-orbitron text-xs font-bold uppercase tracking-wider">E. Threat Risk Trend Analysis</h3>
          </div>
          <div className="flex items-center gap-1.5">
            {['hourly', 'daily', 'weekly', 'monthly'].map((g) => (
              <button
                key={g}
                onClick={() => setTrendGranularity(g)}
                className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase border ${
                  trendGranularity === g
                    ? isLight ? 'border-sky-500 text-sky-700 bg-sky-50 font-semibold' : 'border-cyan-400 text-[#00E5FF] bg-cyan-500/10'
                    : isLight ? 'border-slate-300 text-slate-600' : 'border-slate-700 text-slate-400'
                }`}
              >
                {g}
              </button>
            ))}
          </div>
        </div>

        {trendSeries.length > 0 ? (
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendSeries}>
                <defs>
                  <linearGradient id="riskTrendGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.7} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
                  </linearGradient>
                  <linearGradient id="highTrendGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={isLight ? '#0284c7' : '#00E5FF'} stopOpacity={0.45} />
                    <stop offset="95%" stopColor={isLight ? '#0284c7' : '#00E5FF'} stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="label" stroke={axisStroke} fontSize={10} />
                <YAxis stroke={axisStroke} fontSize={10} />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: '10px' }} />
                <Area type="monotone" dataKey="avgRisk" name="Avg Risk Score" stroke="#ef4444" fill="url(#riskTrendGrad)" />
                <Area type="monotone" dataKey="HIGH" name="High-Risk Count" stroke={isLight ? '#0284c7' : '#00E5FF'} fill="url(#highTrendGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          emptyStateNotice('No timestamped historical trend points recorded in selected date window.')
        )}
      </div>

      {/* SECTION 5: COLLAPSIBLE 12-CHART ANALYTICS SUITE (CHARTS 5-12) */}
      <div className={`rounded-2xl p-5 border ${cardCls}`}>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <button
            onClick={() => setShowExtendedCharts(!showExtendedCharts)}
            className="flex items-center gap-2 font-orbitron text-xs font-bold uppercase tracking-wider text-left"
          >
            <span>Extended Security Visualizations (Charts 5–12)</span>
            {showExtendedCharts ? <ChevronUp className={`w-4 h-4 ${accentText}`} /> : <ChevronDown className={`w-4 h-4 ${accentText}`} />}
          </button>
          <select
            value={chartLangFilter}
            onChange={(e) => setChartLangFilter(e.target.value)}
            className={`px-2 py-1 rounded-lg border text-[11px] font-mono ${isLight ? 'bg-white border-slate-300 text-slate-800' : 'bg-[#030712] border-slate-800 text-slate-200'}`}
          >
            <option value="ALL">Filter: All Languages</option>
            <option value="English">English</option>
            <option value="Tanglish">Tanglish</option>
            <option value="Mixed (English+Tanglish)">Mixed (English+Tanglish)</option>
            <option value="Tamil">Tamil</option>
          </select>
        </div>

        {showExtendedCharts && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>5. Threat Category Distribution</h4>
              {analytics?.categoryDistribution?.length > 0 ? (
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.categoryDistribution} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                      <XAxis type="number" stroke={axisStroke} fontSize={10} />
                      <YAxis type="category" dataKey="category" stroke={axisStroke} fontSize={9} width={115} />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey="count" name="Matches" fill={isLight ? '#7c3aed' : '#8b5cf6'} radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                emptyStateNotice('No threat categories logged yet.')
              )}
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>6. Verified Model Comparison (test_v1 N=600)</h4>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={modelPerfBars}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="model" stroke={axisStroke} fontSize={9} />
                    <YAxis domain={[40, 90]} stroke={axisStroke} fontSize={10} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                    <Bar dataKey="accuracy" name="4-Class Acc %" fill={isLight ? '#0284c7' : '#00E5FF'} />
                    <Bar dataKey="macroF1" name="Macro-F1 %" fill={isLight ? '#7c3aed' : '#8b5cf6'} />
                    <Bar dataKey="binaryAcc" name="Binary Acc %" fill="#10b981" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>7. Confidence Score Distribution Histogram</h4>
              {analytics?.totalDbEvents > 0 ? (
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.confidenceHistogram}>
                      <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                      <XAxis dataKey="range" stroke={axisStroke} fontSize={10} />
                      <YAxis stroke={axisStroke} fontSize={10} />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey="count" name="Scan Count" fill={isLight ? '#0284c7' : '#0ea5e9'} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                emptyStateNotice('No confidence scores recorded yet.')
              )}
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>8. Language vs. Severity Matrix</h4>
              {analytics?.totalDbEvents > 0 ? (
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={langStats}>
                      <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                      <XAxis dataKey="language" stroke={axisStroke} fontSize={9} />
                      <YAxis stroke={axisStroke} fontSize={10} />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Legend wrapperStyle={{ fontSize: '10px' }} />
                      <Bar dataKey="NONE" stackId="ls" fill={SEV_COLORS.NONE} />
                      <Bar dataKey="LOW" stackId="ls" fill={SEV_COLORS.LOW} />
                      <Bar dataKey="MEDIUM" stackId="ls" fill={SEV_COLORS.MEDIUM} />
                      <Bar dataKey="HIGH" stackId="ls" fill={SEV_COLORS.HIGH} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                emptyStateNotice('Run scans to inspect Language vs Severity stacking.')
              )}
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>9. Suspicious URL vs. Threat Scans</h4>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={urlChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="name" stroke={axisStroke} fontSize={9} />
                    <YAxis stroke={axisStroke} fontSize={10} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="count" name="Events" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>10. Threat Detection Heatmap (Language × Severity)</h4>
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] font-mono border-collapse">
                  <thead>
                    <tr className={`border-b ${isLight ? 'text-slate-600 border-slate-200' : 'text-slate-400 border-slate-800'}`}>
                      <th className="text-left py-1.5 pr-2">Language</th>
                      <th className="text-center px-2">NONE</th>
                      <th className="text-center px-2">LOW</th>
                      <th className="text-center px-2">MEDIUM</th>
                      <th className="text-center px-2">HIGH</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(analytics?.languageSeverityHeatmap || []).map((row) => {
                      const cellBg = (val, hex) => ({
                        backgroundColor: val > 0 ? `${hex}28` : 'transparent',
                        color: val > 0 ? (isLight ? '#0f172a' : '#ffffff') : (isLight ? '#94a3b8' : '#64748b'),
                        fontWeight: val > 0 ? 700 : 400,
                      });
                      return (
                        <tr key={row.language} className={`border-b ${isLight ? 'border-slate-200' : 'border-slate-800/60'}`}>
                          <td className="py-1.5 pr-2 truncate max-w-[130px]">{row.language}</td>
                          <td className="text-center p-1 rounded" style={cellBg(row.NONE, SEV_COLORS.NONE)}>{row.NONE}</td>
                          <td className="text-center p-1 rounded" style={cellBg(row.LOW, SEV_COLORS.LOW)}>{row.LOW}</td>
                          <td className="text-center p-1 rounded" style={cellBg(row.MEDIUM, SEV_COLORS.MEDIUM)}>{row.MEDIUM}</td>
                          <td className="text-center p-1 rounded" style={cellBg(row.HIGH, SEV_COLORS.HIGH)}>{row.HIGH}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>11. Period Volume &amp; Threat Comparison</h4>
              {trendSeries.length > 0 ? (
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={trendSeries}>
                      <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                      <XAxis dataKey="label" stroke={axisStroke} fontSize={9} />
                      <YAxis stroke={axisStroke} fontSize={10} />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Legend wrapperStyle={{ fontSize: '10px' }} />
                      <Bar dataKey="total" name="Total Scans" fill={isLight ? '#0284c7' : '#00E5FF'} />
                      <Bar dataKey="HIGH" name="High Threats" fill="#ef4444" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                emptyStateNotice('No multi-bucket scan records available yet.')
              )}
            </div>

            <div className={`p-3.5 rounded-xl border ${subBoxCls}`}>
              <h4 className={`text-[11px] font-mono font-semibold mb-2 ${subHeadingText}`}>
                12. Test Split Error Analysis (test_v1 N=600)
              </h4>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={fpFnCompare} dataKey="value" nameKey="name" innerRadius={42} outerRadius={72} paddingAngle={3}>
                      <Cell fill="#10b981" />
                      <Cell fill="#f59e0b" />
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
