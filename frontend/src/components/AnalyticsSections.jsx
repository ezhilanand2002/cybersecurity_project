import React, { useMemo, useState } from 'react';
import {
  Cpu,
  FileJson,
  FileSpreadsheet,
  FileText,
  History,
  Languages,
  Link2,
  PlusCircle,
  Radar as RadarIcon,
  Settings as SettingsIcon,
  ShieldAlert,
  UserCheck,
} from 'lucide-react';
import {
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

const SEV_COLORS = { NONE: '#10b981', LOW: '#eab308', MEDIUM: '#f59e0b', HIGH: '#ef4444' };
const LANG_COLORS_DARK = ['#00E5FF', '#8b5cf6', '#10b981', '#0ea5e9', '#f59e0b'];
const LANG_COLORS_LIGHT = ['#0284c7', '#7c3aed', '#059669', '#2563eb', '#d97706'];

export default function AnalyticsSections({
  activeSection,
  analytics,
  currentThreatResult,
  rules,
  lexiconCount,
  history,
  threatHistory,
  apiBaseUrl,
  dbStatus,
  theme,
  onToggleTheme,
  onRefreshAll,
  isLight,
}) {
  const [ruleName, setRuleName] = useState('');
  const [ruleLang, setRuleLang] = useState('All');
  const [ruleCat, setRuleCat] = useState('CREDENTIAL_THEFT');
  const [rulePattern, setRulePattern] = useState('');
  const [ruleSev, setRuleSev] = useState('HIGH');
  const [ruleScore, setRuleScore] = useState(80);
  const [ruleRec, setRuleRec] = useState('');

  const [urlsText, setUrlsText] = useState('');
  const [urlInspectOut, setUrlInspectOut] = useState(null);
  const [evalSplit, setEvalSplit] = useState('test_v1');
  const [modComment, setModComment] = useState('');
  const [modRelabel, setModRelabel] = useState('None');
  const [modSavingId, setModSavingId] = useState(null);
  const [histQuery, setHistQuery] = useState('');
  const [histSev, setHistSev] = useState('ALL');

  const cardCls = isLight
    ? 'bg-white/95 border-slate-200 shadow-sm text-slate-900'
    : 'bg-[#081023]/90 border-slate-800/90 text-slate-100';
  const subBoxCls = isLight
    ? 'bg-slate-50/90 border-slate-200 text-slate-800'
    : 'bg-[#030712]/60 border-slate-800/80 text-slate-100';
  const inputCls = isLight
    ? 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-white border-slate-300 text-slate-900'
    : 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-[#030712] border-slate-800 text-slate-100';
  const accentText = isLight ? 'text-sky-700' : 'text-[#00E5FF]';
  const mutedText = isLight ? 'text-slate-600' : 'text-slate-400';
  const purpleText = isLight ? 'text-indigo-700' : 'text-purple-300';
  const gridStroke = isLight ? '#cbd5e1' : '#1e293b';
  const axisStroke = isLight ? '#475569' : '#94a3b8';
  const langPalette = isLight ? LANG_COLORS_LIGHT : LANG_COLORS_DARK;

  const tooltipStyle = {
    backgroundColor: isLight ? '#ffffff' : '#050b18',
    borderColor: isLight ? '#cbd5e1' : '#1e293b',
    color: isLight ? '#0f172a' : '#f8fafc',
    fontSize: '11px',
  };

  const downloadFile = (filename, content, mime) => {
    const blob = new Blob([content], { type: mime });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
  };

  const handleCreateRule = async (e) => {
    e.preventDefault();
    if (!ruleName.trim() || !rulePattern.trim()) return;
    await fetch(`${apiBaseUrl}/api/v2/rules`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: ruleName,
        language: ruleLang,
        patternCondition: rulePattern,
        category: ruleCat,
        severity: ruleSev,
        riskScore: Number(ruleScore),
        recommendation: ruleRec,
        isActive: true,
      }),
    });
    setRuleName('');
    setRulePattern('');
    setRuleRec('');
    onRefreshAll();
  };

  const handleToggleRule = async (id, current) => {
    await fetch(`${apiBaseUrl}/api/v2/rules/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ isActive: !current }),
    });
    onRefreshAll();
  };

  const handleInspectUrls = async () => {
    const urls = urlsText.split(/[\n,;\s]+/).map((u) => u.trim()).filter(Boolean);
    if (!urls.length) return;
    const res = await fetch(`${apiBaseUrl}/api/v3/analyze-urls`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ urls }),
    });
    if (res.ok) setUrlInspectOut(await res.json());
  };

  const submitReview = async (recordId, action) => {
    setModSavingId(recordId);
    try {
      await fetch(`${apiBaseUrl}/api/v3/moderation-review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recordId,
          recordType: 'prediction',
          action,
          newLabel: action === 'overturned' ? modRelabel : null,
          comment: modComment,
          moderatorId: 'SOC-Analyst-01',
        }),
      });
      setModComment('');
      onRefreshAll();
    } finally {
      setModSavingId(null);
    }
  };

  const modelTableRows = useMemo(() => {
    const bm = analytics?.modelBenchmarks || {};
    if (evalSplit === 'val_v2') {
      const va = bm.validation_ablation || {};
      return Object.entries(va).map(([name, m]) => ({
        name,
        acc: (m.accuracy * 100).toFixed(2),
        f1: (m.f1_macro * 100).toFixed(2),
        prec: (m.precision_macro * 100).toFixed(2),
        rec: (m.recall_macro * 100).toFixed(2),
        bin: m.binary_collapsed_acc ? (m.binary_collapsed_acc * 100).toFixed(2) : '—',
        cm: m.confusion_matrix,
        perClass: m.per_class || [],
      }));
    }
    const ts = bm.test_sets?.[evalSplit] || {};
    return Object.entries(ts)
      .filter(([, v]) => v && typeof v === 'object' && v.accuracy !== undefined)
      .map(([name, m]) => ({
        name,
        acc: (m.accuracy * 100).toFixed(2),
        f1: (m.f1_macro * 100).toFixed(2),
        prec: (m.precision_macro * 100).toFixed(2),
        rec: (m.recall_macro * 100).toFixed(2),
        bin: m.binary_collapsed_acc ? (m.binary_collapsed_acc * 100).toFixed(2) : '—',
        cm: m.confusion_matrix,
        perClass: m.per_class || [],
      }));
  }, [analytics, evalSplit]);

  const finalModelDetail = modelTableRows.find((r) => r.name.includes('Final')) || modelTableRows[modelTableRows.length - 1];

  const computeClassBinaryConfusion = (cm, idx) => {
    if (!cm || cm.length !== 4) return { tp: 0, fp: 0, fn: 0, tn: 0 };
    const total = cm.reduce((a, row) => a + row.reduce((x, y) => x + y, 0), 0);
    const tp = cm[idx][idx];
    const fn = cm[idx].reduce((a, b) => a + b, 0) - tp;
    const fp = cm.reduce((a, row) => a + row[idx], 0) - tp;
    const tn = total - tp - fp - fn;
    return { tp, fp, fn, tn };
  };

  if (activeSection === 'threat-intel') {
    const vectors = currentThreatResult?.threatVectors || [];
    const alerts = analytics?.securityAlerts || [];
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className={`lg:col-span-5 rounded-2xl p-5 border ${cardCls}`}>
            <h2 className={`font-orbitron text-xs font-bold uppercase mb-3 flex items-center gap-2 ${accentText}`}>
              <RadarIcon className={`w-4 h-4 ${purpleText}`} /> Threat Intelligence Vector Profile
            </h2>
            {vectors.length > 0 ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={vectors}>
                    <PolarGrid stroke={gridStroke} />
                    <PolarAngleAxis dataKey="category" tick={{ fill: axisStroke, fontSize: 8.5 }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={{ fill: axisStroke, fontSize: 8 }} />
                    <Radar dataKey="score" stroke={isLight ? '#0284c7' : '#00E5FF'} fill={isLight ? '#7c3aed' : '#8b5cf6'} fillOpacity={0.35} />
                    <Tooltip contentStyle={tooltipStyle} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className={`text-xs font-mono py-10 text-center ${mutedText}`}>Run a Single Message Assessment to visualize live 10-vector radar telemetry.</p>
            )}
            <div className={`mt-3 text-xs font-mono ${mutedText}`}>
              Active Lexicon Terms Loaded: <b className={accentText}>{lexiconCount}</b>
            </div>
          </div>

          <div className={`lg:col-span-7 rounded-2xl p-5 border ${cardCls}`}>
            <h2 className={`font-orbitron text-xs font-bold uppercase mb-3 flex items-center gap-2 ${isLight ? 'text-red-700' : 'text-red-400'}`}>
              <ShieldAlert className="w-4 h-4" /> Security Alerts &amp; Pattern Stream ({alerts.length})
            </h2>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {alerts.length > 0 ? alerts.map((a) => (
                <div key={a.id} className={`p-3 rounded-xl border text-xs font-mono flex flex-wrap justify-between gap-2 ${subBoxCls}`}>
                  <div>
                    <span className={`px-2 py-0.5 rounded border mr-2 ${a.severity === 'HIGH' ? (isLight ? 'text-red-700 border-red-300 bg-red-100' : 'text-red-400 border-red-500/40 bg-red-500/15') : (isLight ? 'text-amber-700 border-amber-300 bg-amber-100' : 'text-amber-400 border-amber-500/40 bg-amber-500/15')}`}>
                      {a.severity} ({a.riskScore})
                    </span>
                    <span className={accentText}>{a.language}</span>
                    {a.suspiciousUrls > 0 && <span className={`ml-2 ${isLight ? 'text-amber-700' : 'text-amber-300'}`}>URLs: {a.suspiciousUrls}</span>}
                    <div className="mt-1">{a.preview}</div>
                  </div>
                </div>
              )) : (
                <p className={`text-xs font-mono ${mutedText}`}>Zero elevated security alerts in current DB window.</p>
              )}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <form onSubmit={handleCreateRule} className={`lg:col-span-5 rounded-2xl p-5 border space-y-3 ${cardCls}`}>
            <h3 className={`font-orbitron text-xs font-bold uppercase flex items-center gap-2 ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>
              <PlusCircle className="w-4 h-4" /> Add Dynamic Threat Rule
            </h3>
            <input required placeholder="Rule name" value={ruleName} onChange={(e) => setRuleName(e.target.value)} className={inputCls} />
            <div className="grid grid-cols-2 gap-2">
              <select value={ruleLang} onChange={(e) => setRuleLang(e.target.value)} className={inputCls}>
                <option value="All">All</option><option value="English">English</option><option value="Tanglish">Tanglish</option><option value="Mixed (English+Tanglish)">Mixed</option>
              </select>
              <select value={ruleCat} onChange={(e) => setRuleCat(e.target.value)} className={inputCls}>
                <option>CREDENTIAL_THEFT</option><option>PHISHING</option><option>FINANCIAL_FRAUD</option><option>URGENCY_MANIPULATION</option><option>SCAM</option>
              </select>
              <select value={ruleSev} onChange={(e) => setRuleSev(e.target.value)} className={inputCls}>
                <option>LOW</option><option>MEDIUM</option><option>HIGH</option><option>CRITICAL</option>
              </select>
              <input type="number" min={10} max={100} value={ruleScore} onChange={(e) => setRuleScore(e.target.value)} className={inputCls} />
            </div>
            <input required placeholder="Pattern e.g. OTP + (send/sollu)" value={rulePattern} onChange={(e) => setRulePattern(e.target.value)} className={inputCls} />
            <input placeholder="Recommendation text (optional)" value={ruleRec} onChange={(e) => setRuleRec(e.target.value)} className={inputCls} />
            <button type="submit" className="w-full py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-orbitron text-xs font-bold">
              Save Active Rule
            </button>
          </form>

          <div className={`lg:col-span-7 rounded-2xl p-5 border ${cardCls}`}>
            <h3 className="font-orbitron text-xs font-bold uppercase mb-3">Active Database Detection Rules ({rules.length})</h3>
            <div className="space-y-2 max-h-72 overflow-y-auto text-xs font-mono">
              {rules.map((r) => (
                <div key={r.id} className={`p-3 rounded-xl border flex items-center justify-between gap-3 ${subBoxCls}`}>
                  <div>
                    <div className={`font-bold ${accentText}`}>{r.name} <span className={mutedText}>({r.language} • {r.category})</span></div>
                    <div className={`text-[11px] ${mutedText}`}>Pattern: {r.patternCondition} • {r.severity} ({r.riskScore})</div>
                  </div>
                  <button
                    onClick={() => handleToggleRule(r.id, r.isActive)}
                    className={`px-2.5 py-1 rounded border text-[10px] ${
                      r.isActive
                        ? isLight ? 'border-emerald-300 text-emerald-700 bg-emerald-50 font-semibold' : 'border-emerald-500/40 text-emerald-400 bg-emerald-500/10'
                        : isLight ? 'border-slate-300 text-slate-500 bg-white' : 'border-slate-700 text-slate-500'
                    }`}
                  >
                    {r.isActive ? 'ACTIVE' : 'DISABLED'}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (activeSection === 'language-analytics') {
    const langStats = analytics?.languageStats || [];
    const mostFreq = [...langStats].sort((a, b) => b.count - a.count)[0];
    return (
      <div className="space-y-6">
        <div className={`rounded-2xl p-5 border ${cardCls}`}>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${accentText}`}>
              <Languages className="w-4 h-4" /> Multilingual NLP Analytics (English, Tamil, Tanglish &amp; Code-Mixed)
            </h2>
            <span className={`text-xs font-mono ${purpleText}`}>Most Frequent: {mostFreq?.count > 0 ? `${mostFreq.language} (${mostFreq.pct}%)` : 'No scans yet'}</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 mb-6">
            {langStats.map((l) => (
              <div key={l.language} className={`p-3 rounded-xl border text-xs font-mono space-y-1 ${subBoxCls}`}>
                <div className={`font-bold truncate ${accentText}`}>{l.language}</div>
                <div className="text-lg font-orbitron font-bold">{l.count} <span className={`text-[11px] ${mutedText}`}>({l.pct}%)</span></div>
                <div className={`text-[10px] ${mutedText}`}>Avg Conf: {(l.avgConfidence * 100).toFixed(1)}%</div>
                <div className={`text-[10px] ${isLight ? 'text-amber-700' : 'text-amber-400'}`}>Threat Rate: {l.threatRate}%</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className={`h-64 p-3 rounded-xl border ${subBoxCls}`}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={langStats}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                  <XAxis dataKey="language" stroke={axisStroke} fontSize={9} />
                  <YAxis stroke={axisStroke} fontSize={10} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend />
                  <Bar dataKey="NONE" stackId="a" fill={SEV_COLORS.NONE} />
                  <Bar dataKey="LOW" stackId="a" fill={SEV_COLORS.LOW} />
                  <Bar dataKey="MEDIUM" stackId="a" fill={SEV_COLORS.MEDIUM} />
                  <Bar dataKey="HIGH" stackId="a" fill={SEV_COLORS.HIGH} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className={`h-64 p-3 rounded-xl border ${subBoxCls}`}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={langStats.filter((x) => x.count > 0)} dataKey="count" nameKey="language" innerRadius={50} outerRadius={85}>
                    {langStats.map((_, i) => <Cell key={i} fill={langPalette[i % langPalette.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (activeSection === 'severity-analytics') {
    const cards = analytics?.severityBreakdown || [];
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cards.map((c) => (
            <div key={c.severity} className={`rounded-2xl p-5 border ${cardCls} space-y-2`}>
              <div className="flex items-center justify-between font-mono">
                <span className="font-orbitron font-bold text-sm" style={{ color: SEV_COLORS[c.severity] }}>{c.severity} SEVERITY</span>
                <span className="text-xs">{c.count} scans ({c.pct}%) • Avg Conf {(c.avgConfidence * 100).toFixed(1)}%</span>
              </div>
              <p className={`text-xs ${mutedText}`}>{c.description}</p>
              <div className="text-xs font-mono"><span className={mutedText}>Most Common Category:</span> <span className={accentText}>{c.topCategory}</span></div>
              <div className="text-xs font-mono"><span className={mutedText}>Recommended Human Action:</span> <span className={isLight ? 'text-emerald-700' : 'text-emerald-400'}>{c.recommendedAction}</span></div>
              <div className={`pt-1 text-[11px] font-mono ${mutedText}`}>
                Sample Anonymized Patterns:
                {c.examplePatterns?.length > 0 ? (
                  <ul className="list-disc pl-4 mt-1 space-y-0.5">
                    {c.examplePatterns.map((p, pi) => <li key={pi} className="truncate">{p}</li>)}
                  </ul>
                ) : (
                  <span className="ml-1">None logged in window.</span>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className={`rounded-2xl p-5 border ${cardCls} h-72`}>
            <h3 className="font-orbitron text-xs font-bold uppercase mb-2">Severity Doughnut Comparison</h3>
            <ResponsiveContainer width="100%" height="90%">
              <PieChart>
                <Pie data={cards.filter((c) => c.count > 0)} dataKey="count" nameKey="severity" innerRadius={48} outerRadius={80}>
                  {cards.filter((c) => c.count > 0).map((c) => <Cell key={c.severity} fill={SEV_COLORS[c.severity]} />)}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className={`rounded-2xl p-5 border ${cardCls} h-72`}>
            <h3 className="font-orbitron text-xs font-bold uppercase mb-2">Confidence Score Histogram</h3>
            <ResponsiveContainer width="100%" height="90%">
              <BarChart data={analytics?.confidenceHistogram || []}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="range" stroke={axisStroke} fontSize={10} />
                <YAxis stroke={axisStroke} fontSize={10} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="count" name="Messages" fill={isLight ? '#0284c7' : '#00E5FF'} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    );
  }

  if (activeSection === 'url-security') {
    const recentUrls = currentThreatResult?.urlSecurity || [];
    return (
      <div className="space-y-6">
        <div className={`rounded-2xl p-5 border ${cardCls} space-y-3`}>
          <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${isLight ? 'text-amber-700' : 'text-amber-400'}`}>
            <Link2 className="w-4 h-4" /> URL Security &amp; Phishing Structure Inspector
          </h2>
          <textarea
            rows={3}
            value={urlsText}
            onChange={(e) => setUrlsText(e.target.value)}
            placeholder="Paste one or multiple URLs (space or newline separated) e.g. http://192.168.1.1/login http://bit.ly/claim https://bank-update.tk"
            className={inputCls}
          />
          <button onClick={handleInspectUrls} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-orbitron text-xs font-bold">
            Inspect URLs Now
          </button>
        </div>

        {(urlInspectOut?.urls || recentUrls).length > 0 && (
          <div className={`rounded-2xl p-5 border ${cardCls} overflow-x-auto`}>
            <h3 className="font-orbitron text-xs font-bold uppercase mb-3">Inspected URL Telemetry</h3>
            <table className="w-full text-xs font-mono text-left border-collapse">
              <thead>
                <tr className={`border-b ${isLight ? 'border-slate-200 text-slate-600' : 'border-slate-800 text-slate-400'}`}>
                  <th className="py-2 pr-3">Original URL</th>
                  <th className="py-2 pr-3">Domain &amp; Structure</th>
                  <th className="py-2 pr-3">HTTPS Status</th>
                  <th className="py-2 pr-3">Flags</th>
                  <th className="py-2 pr-3">Risk</th>
                  <th className="py-2 pr-3">Reason &amp; Reputation</th>
                </tr>
              </thead>
              <tbody>
                {(urlInspectOut?.urls || recentUrls).map((u, i) => (
                  <tr key={i} className={`border-b ${isLight ? 'border-slate-200' : 'border-slate-800/60'}`}>
                    <td className={`py-2 pr-3 ${accentText}`}>{u.originalUrl}</td>
                    <td className="py-2 pr-3">{u.domain}<div className={`text-[10px] ${mutedText}`}>{u.structure}</div></td>
                    <td className="py-2 pr-3">{u.httpsStatus}</td>
                    <td className="py-2 pr-3">
                      {u.isIpBased && <span className={`mr-1 px-1.5 py-0.5 rounded ${isLight ? 'bg-red-100 text-red-700' : 'bg-red-500/20 text-red-300'}`}>IP</span>}
                      {u.isShortener && <span className={`mr-1 px-1.5 py-0.5 rounded ${isLight ? 'bg-amber-100 text-amber-800' : 'bg-amber-500/20 text-amber-300'}`}>SHORTENER</span>}
                      {u.isSuspiciousTld && <span className={`px-1.5 py-0.5 rounded ${isLight ? 'bg-purple-100 text-purple-700' : 'bg-purple-500/20 text-purple-300'}`}>TLD</span>}
                    </td>
                    <td className="py-2 pr-3 font-bold">{u.riskClassification} ({u.riskScore})</td>
                    <td className="py-2 pr-3">{u.reason}<div className={`text-[10px] ${mutedText}`}>{u.domainReputation}</div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    );
  }

  if (activeSection === 'model-performance') {
    const lat = analytics?.modelBenchmarks?.latency_cpu_100 || {};
    const liveMod = analytics?.liveModerationStats || {};
    const tierNames = ['None', 'Low', 'Medium', 'High'];
    return (
      <div className="space-y-6">
        <div className={`rounded-2xl p-5 border ${cardCls}`}>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <div>
              <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${accentText}`}>
                <Cpu className="w-4 h-4" /> ML Model Performance Monitoring
              </h2>
              <p className={`text-xs font-mono ${mutedText}`}>
                Strictly separates validation tuning, frozen held-out tests, and live moderator feedback (no fabricated numbers)
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5 text-xs font-mono">
              {[
                ['val_v2', 'Validation (N=1,000)'],
                ['test_v1', 'Frozen Test_v1 (N=600)'],
                ['test_tanglish', 'Tanglish Test (N=300)'],
              ].map(([id, lbl]) => (
                <button
                  key={id}
                  onClick={() => setEvalSplit(id)}
                  className={`px-3 py-1 rounded-lg border ${
                    evalSplit === id
                      ? isLight ? 'border-sky-500 text-sky-700 bg-sky-50 font-semibold' : 'border-cyan-400 text-[#00E5FF] bg-cyan-500/10'
                      : isLight ? 'border-slate-300 text-slate-600 bg-white' : 'border-slate-700 text-slate-400'
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto mb-5">
            <table className="w-full text-xs font-mono text-left border-collapse">
              <thead>
                <tr className={`border-b ${isLight ? 'border-slate-200 text-slate-600' : 'border-slate-800 text-slate-400'}`}>
                  <th className="py-2 pr-3">Model / Stage</th>
                  <th className="py-2 pr-3">Accuracy (%)</th>
                  <th className="py-2 pr-3">Macro Precision (%)</th>
                  <th className="py-2 pr-3">Macro Recall (%)</th>
                  <th className="py-2 pr-3">Macro F1 (%)</th>
                  <th className="py-2 pr-3">Binary Acc (%)</th>
                </tr>
              </thead>
              <tbody>
                {modelTableRows.map((r) => (
                  <tr
                    key={r.name}
                    className={`border-b ${
                      r.name.includes('Final')
                        ? isLight ? 'border-sky-200 bg-sky-50 font-bold text-sky-800' : 'border-slate-800/60 bg-cyan-500/10 font-bold text-[#00E5FF]'
                        : isLight ? 'border-slate-200' : 'border-slate-800/60'
                    }`}
                  >
                    <td className="py-2 pr-3">{r.name}</td>
                    <td className="py-2 pr-3">{r.acc}%</td>
                    <td className="py-2 pr-3">{r.prec}%</td>
                    <td className="py-2 pr-3">{r.rec}%</td>
                    <td className="py-2 pr-3">{r.f1}%</td>
                    <td className="py-2 pr-3">{r.bin}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {finalModelDetail?.cm && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className={`p-4 rounded-xl border ${subBoxCls}`}>
                <h4 className={`text-xs font-orbitron font-bold mb-3 ${purpleText}`}>4×4 Confusion Matrix ({finalModelDetail.name})</h4>
                <table className="w-full text-xs font-mono text-center border-collapse">
                  <thead>
                    <tr className={`border-b ${isLight ? 'border-slate-200 text-slate-600' : 'border-slate-800 text-slate-400'}`}>
                      <th className="py-1 text-left">True \ Pred</th>
                      {tierNames.map((t) => <th key={t}>{t}</th>)}
                      <th>TP / FP / FN / TN</th>
                    </tr>
                  </thead>
                  <tbody>
                    {finalModelDetail.cm.map((row, rIdx) => {
                      const b = computeClassBinaryConfusion(finalModelDetail.cm, rIdx);
                      return (
                        <tr key={rIdx} className={`border-b ${isLight ? 'border-slate-200' : 'border-slate-800/60'}`}>
                          <td className={`py-1.5 text-left font-bold ${accentText}`}>{tierNames[rIdx]}</td>
                          {row.map((val, cIdx) => (
                            <td key={cIdx} className={`py-1.5 ${rIdx === cIdx ? (isLight ? 'bg-emerald-100 text-emerald-800 font-bold' : 'bg-emerald-500/20 text-emerald-300 font-bold') : mutedText}`}>
                              {val}
                            </td>
                          ))}
                          <td className="py-1.5 text-[10px]">{b.tp} / {b.fp} / {b.fn} / {b.tn}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className={`p-4 rounded-xl border space-y-2 text-xs font-mono ${subBoxCls}`}>
                <h4 className={`text-xs font-orbitron font-bold mb-2 ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>CPU Inference Latency &amp; Live Moderation Stats</h4>
                <div>Total API Inference (excl. LIME): <b className={accentText}>{lat.total_api_excl_lime?.mean_ms ?? '—'} ms</b> (p95: {lat.total_api_excl_lime?.p95_ms ?? '—'} ms)</div>
                <div>Norm/Rules/17 Cues: {lat.prep_norm_rules?.mean_ms} ms • Sparse (4 models): {lat.rich_sparse_models?.mean_ms} ms</div>
                <div>BiLSTM: {lat.bilstm?.mean_ms} ms • DistilBERT (6L): {lat.distilbert?.mean_ms} ms • Meta+Post: {lat.meta_and_post?.mean_ms} ms</div>
                <div>LIME Explainability (150 pert.): <b className={isLight ? 'text-amber-700' : 'text-amber-400'}>{lat.lime_post_hoc_n20_samples150?.mean_ms} ms</b></div>
                <div className={`pt-2 border-t ${isLight ? 'border-slate-200' : 'border-slate-800'}`}>
                  Live Human Review Agreement: <b>{liveMod.reviewedCount || 0}</b> reviewed (Confirmed: {liveMod.confirmedCount || 0}, Overturned: {liveMod.overturnedCount || 0}
                  {liveMod.liveAgreementPct !== null && liveMod.liveAgreementPct !== undefined ? ` — ${liveMod.liveAgreementPct}%` : ' — awaiting moderator reviews'})
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  if (activeSection === 'moderator-console') {
    const queue = history || [];
    const logs = analytics?.moderationAuditLogs || [];
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className={`lg:col-span-7 rounded-2xl p-5 border ${cardCls} space-y-3`}>
            <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${accentText}`}>
              <UserCheck className="w-4 h-4" /> Human-Controlled Moderator Queue ({queue.length})
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input placeholder="Moderator rationale/comment..." value={modComment} onChange={(e) => setModComment(e.target.value)} className={inputCls} />
              <select value={modRelabel} onChange={(e) => setModRelabel(e.target.value)} className={inputCls}>
                <option value="None">Overturn Label: None</option>
                <option value="Low">Overturn Label: Low</option>
                <option value="Medium">Overturn Label: Medium</option>
                <option value="High">Overturn Label: High</option>
              </select>
            </div>
            <div className="space-y-2.5 max-h-[460px] overflow-y-auto">
              {queue.map((item) => (
                <div key={item.id} className={`p-3 rounded-xl border text-xs font-mono space-y-2 ${subBoxCls}`}>
                  <div className="flex flex-wrap justify-between gap-2">
                    <span className={`font-bold ${accentText}`}>#{item.id} • {item.severity || (item.is_bullying ? 'Bullying' : 'None')} (Conf {(item.confidence * 100).toFixed(1)}%)</span>
                    <span className={mutedText}>Status: {item.moderator_action || 'PENDING_REVIEW'}</span>
                  </div>
                  <p className="font-sans">"{item.input_text}"</p>
                  <div className="flex flex-wrap gap-1.5">
                    <button disabled={modSavingId === item.id} onClick={() => submitReview(item.id, 'confirmed')} className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-[11px]">Confirm</button>
                    <button disabled={modSavingId === item.id} onClick={() => submitReview(item.id, 'overturned')} className="px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-500 text-white text-[11px]">Overturn</button>
                    <button disabled={modSavingId === item.id} onClick={() => submitReview(item.id, 'escalated')} className="px-2.5 py-1 rounded bg-red-600 hover:bg-red-500 text-white text-[11px]">Escalate</button>
                    <button disabled={modSavingId === item.id} onClick={() => submitReview(item.id, 'dismissed')} className={`px-2.5 py-1 rounded border text-[11px] ${isLight ? 'border-slate-300 text-slate-700 bg-white' : 'border-slate-700 text-slate-300'}`}>Dismiss</button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className={`lg:col-span-5 rounded-2xl p-5 border ${cardCls}`}>
            <h3 className={`font-orbitron text-xs font-bold uppercase mb-3 ${purpleText}`}>Moderation Decision Audit Log ({logs.length})</h3>
            <div className="space-y-2 max-h-[520px] overflow-y-auto text-xs font-mono">
              {logs.length > 0 ? logs.map((l) => (
                <div key={l.id} className={`p-2.5 rounded-lg border ${subBoxCls}`}>
                  <div className="flex justify-between">
                    <span className={`font-bold ${accentText}`}>#{l.recordId} • {l.action.toUpperCase()}</span>
                    <span className={mutedText}>{l.moderatorId}</span>
                  </div>
                  <div className="text-[11px]">Prev: {l.previousLabel || '—'} {l.newLabel ? `-> ${l.newLabel}` : ''}</div>
                  {l.comment && <div className={`text-[11px] ${mutedText}`}>Note: {l.comment}</div>}
                </div>
              )) : (
                <p className={mutedText}>No moderator review decisions logged yet.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (activeSection === 'scan-history') {
    const filtered = (threatHistory || []).filter((t) => {
      const mSev = histSev === 'ALL' || t.severity === histSev;
      const q = histQuery.trim().toLowerCase();
      const mQ = !q || t.originalText?.toLowerCase().includes(q) || t.language?.toLowerCase().includes(q);
      return mSev && mQ;
    });
    return (
      <div className={`rounded-2xl p-5 border ${cardCls} space-y-4`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${accentText}`}>
            <History className="w-4 h-4" /> Scan History ({filtered.length})
          </h2>
          <div className="flex gap-2">
            <input value={histQuery} onChange={(e) => setHistQuery(e.target.value)} placeholder="Search scans..." className={`${inputCls} w-48`} />
            <select value={histSev} onChange={(e) => setHistSev(e.target.value)} className={`${inputCls} w-32`}>
              <option value="ALL">All Severity</option><option value="SAFE">SAFE</option><option value="LOW">LOW</option><option value="MEDIUM">MEDIUM</option><option value="HIGH">HIGH</option><option value="CRITICAL">CRITICAL</option>
            </select>
          </div>
        </div>
        <div className="space-y-2 max-h-[550px] overflow-y-auto text-xs font-mono">
          {filtered.map((item) => (
            <div key={item.id} className={`p-3 rounded-xl border ${subBoxCls}`}>
              <div className="flex justify-between">
                <span className={`font-bold ${accentText}`}>{item.severity} ({item.riskScore}/100) • {item.language}</span>
                <span className={mutedText}>{item.createdAt}</span>
              </div>
              <div className="font-sans mt-1">{item.originalText}</div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (activeSection === 'reports') {
    const exportFullJson = () => downloadFile('cyberguard_analytics_report.json', JSON.stringify(analytics || {}, null, 2), 'application/json');
    const exportCsv = () => {
      const hdr = 'id,severity,riskScore,language,categories\n';
      const rows = (threatHistory || []).map((t) => `${t.id},${t.severity},${t.riskScore},"${t.language}","${(t.classification || []).join(';')}"`).join('\n');
      downloadFile('cyberguard_threat_ledger.csv', hdr + rows, 'text/csv');
    };
    const exportMd = () => {
      const kpiText = (analytics?.kpis || []).map((k) => `- **${k.title}:** ${k.value}${k.unit}`).join('\n');
      downloadFile('cyberguard_executive_report.md', `# CyberGuard SOC Executive Threat Report\n\n## Live Metrics\n${kpiText}\n`, 'text/markdown');
    };
    return (
      <div className={`rounded-2xl p-6 border ${cardCls} space-y-5`}>
        <h2 className={`font-orbitron text-sm font-bold uppercase ${accentText}`}>Downloadable Threat Intelligence Reports</h2>
        <p className={`text-xs ${mutedText}`}>Generate auditable, real-data reports directly from live database telemetry and verified model benchmarks.</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button onClick={exportFullJson} className={`p-4 rounded-xl border text-left space-y-1 ${isLight ? 'border-sky-300 bg-sky-50 hover:bg-sky-100' : 'border-cyan-500/40 bg-cyan-500/10 hover:bg-cyan-500/20'}`}>
            <FileJson className={`w-5 h-5 ${accentText}`} />
            <div className="font-orbitron text-xs font-bold">Full Analytics JSON</div>
            <div className={`text-[11px] ${mutedText}`}>KPIs, language/severity stats &amp; model metrics.</div>
          </button>
          <button onClick={exportCsv} className={`p-4 rounded-xl border text-left space-y-1 ${isLight ? 'border-emerald-300 bg-emerald-50 hover:bg-emerald-100' : 'border-emerald-500/40 bg-emerald-500/10 hover:bg-emerald-500/20'}`}>
            <FileSpreadsheet className={`w-5 h-5 ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`} />
            <div className="font-orbitron text-xs font-bold">Threat Ledger CSV</div>
            <div className={`text-[11px] ${mutedText}`}>Timestamped scan risk scores &amp; categories.</div>
          </button>
          <button onClick={exportMd} className={`p-4 rounded-xl border text-left space-y-1 ${isLight ? 'border-indigo-300 bg-indigo-50 hover:bg-indigo-100' : 'border-purple-500/40 bg-purple-500/10 hover:bg-purple-500/20'}`}>
            <FileText className={`w-5 h-5 ${purpleText}`} />
            <div className="font-orbitron text-xs font-bold">Executive Markdown Brief</div>
            <div className={`text-[11px] ${mutedText}`}>Human-readable SOC summary brief.</div>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`rounded-2xl p-6 border ${cardCls} space-y-4`}>
      <h2 className={`font-orbitron text-sm font-bold uppercase flex items-center gap-2 ${accentText}`}>
        <SettingsIcon className="w-4 h-4" /> System Settings &amp; Privacy Governance
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
        <div className={`p-4 rounded-xl border space-y-2 ${subBoxCls}`}>
          <div className={`font-bold ${accentText}`}>Visual Theme</div>
          <p className={mutedText}>Current Theme: {theme.toUpperCase()} (Switch seamlessly between Dark Navy &amp; Light Frost SOC).</p>
          <button onClick={onToggleTheme} className={`px-3 py-1.5 rounded-lg border ${isLight ? 'border-sky-400 bg-sky-50 text-sky-700' : 'border-cyan-500/40 text-[#00E5FF]'}`}>
            Toggle Light / Dark Theme
          </button>
        </div>
        <div className={`p-4 rounded-xl border space-y-2 ${subBoxCls}`}>
          <div className={`font-bold ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>Backend &amp; PII Privacy Controls</div>
          <div>API Base: {apiBaseUrl}</div>
          <div>Database: {dbStatus}</div>
          <div className={mutedText}>PII emails, phone numbers, and card digits are masked before storing assessment previews unless explicit opt-in is enabled.</div>
        </div>
      </div>
    </div>
  );
}
