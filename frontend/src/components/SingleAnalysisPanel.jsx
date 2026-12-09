import React, { useMemo, useState } from 'react';
import {
  Copy,
  Download,
  FileText,
  Link2,
  Play,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
  UserCheck,
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { computeLiveTextMetrics } from '../utils/textPreview';

const INITIAL_FORM = {
  text: '',
  source: 'WhatsApp',
  category: 'General Conversation',
  senderId: '',
  displayName: '',
  accountType: 'Individual',
  verifiedStatus: 'Unverified',
  contactStatus: 'Unknown',
  recipientId: '',
  communicationType: 'Individual',
  visibility: 'Private',
  audience: 'Direct User',
  contextType: 'General',
  useCurrentTimestamp: true,
  messageDate: new Date().toISOString().slice(0, 10),
  messageTime: new Date().toTimeString().slice(0, 5),
  timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
  urlsRaw: '',
  languagePref: 'Automatic Detection',
  analysisMode: 'Full Threat Intelligence Analysis',
  confidenceThreshold: 50,
  sensitivity: 'Medium',
  enableUrlAnalysis: true,
  enableTanglishNorm: true,
  enableDirectThreatOverride: true,
  enableExplainability: true,
  additionalContext: '',
  storeContent: false,
};

export default function SingleAnalysisPanel({ apiBaseUrl, onAnalysisComplete, isLight }) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [result, setResult] = useState(null);
  const [urlOnlyResult, setUrlOnlyResult] = useState(null);
  const [evidenceMeta, setEvidenceMeta] = useState(null);

  const liveMetrics = useMemo(() => computeLiveTextMetrics(form.text), [form.text]);

  const cardCls = isLight
    ? 'bg-white/95 border-slate-200 shadow-sm text-slate-900'
    : 'bg-[#081023]/90 border-slate-800/90 text-slate-100';
  const subBoxCls = isLight
    ? 'bg-slate-50/90 border-slate-200 text-slate-800'
    : 'bg-[#030712]/55 border-slate-800/80 text-slate-100';
  const inputCls = isLight
    ? 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-white border-slate-300 text-slate-900 focus:border-sky-500 outline-none'
    : 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-[#030712] border-slate-800 text-slate-100 focus:border-cyan-500 outline-none';
  const accentText = isLight ? 'text-sky-700' : 'text-[#00E5FF]';
  const labelText = isLight ? 'text-slate-600' : 'text-slate-400';
  const purpleText = isLight ? 'text-indigo-700' : 'text-purple-300';
  const axisStroke = isLight ? '#475569' : '#94a3b8';

  const tokenTierCls = (tier) => {
    if (isLight) {
      return {
        green: 'bg-emerald-50 text-emerald-800 border-emerald-300',
        yellow: 'bg-yellow-50 text-yellow-800 border-yellow-300',
        orange: 'bg-amber-100 text-amber-900 border-amber-400 font-semibold',
        red: 'bg-red-100 text-red-800 border-red-400 font-bold',
      }[tier] || 'bg-emerald-50 text-emerald-800 border-emerald-300';
    }
    return {
      green: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
      yellow: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/40',
      orange: 'bg-amber-500/20 text-amber-300 border-amber-500/50 font-semibold',
      red: 'bg-red-500/25 text-red-300 border-red-500/60 font-bold',
    }[tier] || 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40';
  };

  const handleEvidenceFile = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      setErrorMsg('Evidence file exceeds 2 MB limit.');
      return;
    }
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['txt', 'csv', 'json'].includes(ext)) {
      setErrorMsg('Only TXT, CSV, and JSON files are supported.');
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      const content = String(ev.target?.result || '');
      setEvidenceMeta({ name: file.name, sizeKb: (file.size / 1024).toFixed(1), ext });
      setForm((prev) => ({
        ...prev,
        additionalContext: prev.additionalContext
          ? `${prev.additionalContext}\n[Attachment ${file.name}]: ${content.slice(0, 600)}`
          : `[Attachment ${file.name}]: ${content.slice(0, 600)}`,
      }));
      setErrorMsg('');
    };
    reader.readAsText(file);
  };

  const runAnalysis = async (modeOverride = null) => {
    if (!form.text.trim()) {
      setErrorMsg('Please enter message content to analyze.');
      return;
    }
    setErrorMsg('');
    setLoading(true);
    try {
      const urls = form.urlsRaw
        .split(/[\n,;\s]+/)
        .map((u) => u.trim())
        .filter(Boolean);
      const res = await fetch(`${apiBaseUrl}/api/v3/full-analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: form.text,
          source: form.source,
          category: form.category,
          senderInfo: {
            senderId: form.senderId,
            displayName: form.displayName,
            accountType: form.accountType,
            verifiedStatus: form.verifiedStatus,
            contactStatus: form.contactStatus,
          },
          recipientInfo: {
            recipientId: form.recipientId,
            communicationType: form.communicationType,
            visibility: form.visibility,
            audience: form.audience,
            contextType: form.contextType,
          },
          messageDate: form.useCurrentTimestamp ? new Date().toISOString().slice(0, 10) : form.messageDate,
          messageTime: form.useCurrentTimestamp ? new Date().toTimeString().slice(0, 5) : form.messageTime,
          timezone: form.timezone,
          urls,
          languagePref: form.languagePref,
          analysisMode: modeOverride || form.analysisMode,
          confidenceThreshold: Number(form.confidenceThreshold),
          sensitivity: form.sensitivity,
          enableUrlAnalysis: form.enableUrlAnalysis,
          enableTanglishNorm: form.enableTanglishNorm,
          enableDirectThreatOverride: form.enableDirectThreatOverride,
          enableExplainability: form.enableExplainability,
          additionalContext: form.additionalContext,
          storeContent: form.storeContent,
        }),
      });
      if (!res.ok) throw new Error(`API returned ${res.status}`);
      const data = await res.json();
      setResult(data);
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch (err) {
      setErrorMsg(`Analysis failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const runUrlOnly = async () => {
    const urls = Array.from(
      new Set([
        ...form.urlsRaw.split(/[\n,;\s]+/).map((u) => u.trim()).filter(Boolean),
        ...liveMetrics.detectedUrls,
      ])
    );
    if (urls.length === 0) {
      setErrorMsg('No URLs found in the URL field or message text.');
      return;
    }
    setErrorMsg('');
    setLoading(true);
    try {
      const res = await fetch(`${apiBaseUrl}/api/v3/analyze-urls`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ urls }),
      });
      if (!res.ok) throw new Error(`URL check failed (${res.status})`);
      setUrlOnlyResult(await res.json());
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const exportReport = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `threat_assessment_${result.assessmentId || 'report'}.json`;
    a.click();
  };

  const sevBadge = (sev) => {
    if (isLight) {
      return sev === 'HIGH' || sev === 'CRITICAL'
        ? 'bg-red-100 text-red-700 border-red-300'
        : sev === 'MEDIUM'
        ? 'bg-amber-100 text-amber-800 border-amber-300'
        : sev === 'LOW'
        ? 'bg-yellow-100 text-yellow-800 border-yellow-300'
        : 'bg-emerald-100 text-emerald-700 border-emerald-300';
    }
    return sev === 'HIGH' || sev === 'CRITICAL'
      ? 'bg-red-500/20 text-red-400 border-red-500/50'
      : sev === 'MEDIUM'
      ? 'bg-amber-500/20 text-amber-400 border-amber-500/50'
      : sev === 'LOW'
      ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50'
      : 'bg-emerald-500/20 text-emerald-400 border-emerald-500/50';
  };

  return (
    <div className="space-y-6">
      <div className={`rounded-2xl p-5 border ${cardCls}`}>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <Sparkles className={`w-4 h-4 ${accentText}`} />
            <h2 className={`font-orbitron text-sm font-bold uppercase tracking-wider ${accentText}`}>
              AI-Powered Threat Analysis
            </h2>
          </div>
          <span className={`text-[11px] font-mono ${labelText}`}>
            12-Field Contextual, Multilingual &amp; URL Inspection Form
          </span>
        </div>

        {errorMsg && (
          <div className={`mb-4 p-3 rounded-xl border text-xs font-mono ${isLight ? 'bg-red-50 border-red-300 text-red-700' : 'bg-red-500/15 border-red-500/40 text-red-300'}`}>
            {errorMsg}
          </div>
        )}

        {/* Field 1: Message Content */}
        <div className="mb-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
            <label className={`text-xs font-mono font-semibold ${accentText}`}>1. Message Content *</label>
            <div className="flex items-center gap-2 text-[11px] font-mono">
              <button
                type="button"
                onClick={() => navigator.clipboard?.writeText(form.text)}
                className={`flex items-center gap-1 px-2 py-0.5 rounded border ${isLight ? 'border-slate-300 bg-white text-slate-700 hover:border-sky-500' : 'border-slate-700 text-slate-300 hover:border-cyan-400'}`}
              >
                <Copy className="w-3 h-3" /> Copy
              </button>
              <button
                type="button"
                onClick={() => setForm((p) => ({ ...p, text: '' }))}
                className={`flex items-center gap-1 px-2 py-0.5 rounded border ${isLight ? 'border-slate-300 bg-white text-slate-700 hover:border-red-500' : 'border-slate-700 text-slate-300 hover:border-red-400'}`}
              >
                <Trash2 className="w-3 h-3" /> Clear
              </button>
            </div>
          </div>
          <textarea
            rows={4}
            value={form.text}
            onChange={(e) => setForm({ ...form, text: e.target.value })}
            placeholder="Enter the message you want to analyze. Example: You better send your password now or your account will be blocked."
            className={`${inputCls} text-sm p-3`}
          />
          <div className="mt-2 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2 text-[10px] font-mono">
            <div className={`px-2 py-1 rounded border ${subBoxCls}`}>Chars: {liveMetrics.charCount}</div>
            <div className={`px-2 py-1 rounded border ${subBoxCls}`}>Words: {liveMetrics.wordCount}</div>
            <div className={`px-2 py-1 rounded border ${subBoxCls} ${accentText} font-semibold`}>Lang: {liveMetrics.detectedLanguage}</div>
            <div className={`px-2 py-1 rounded border ${subBoxCls}`}>Repeat tokens: {liveMetrics.repeatedTokens.length}</div>
            <div className={`px-2 py-1 rounded border ${subBoxCls}`}>Leetspeak: {liveMetrics.leetTokens.length}</div>
            <div className={`px-2 py-1 rounded border ${subBoxCls} truncate`} title={liveMetrics.normalizedPreview}>
              Norm: {liveMetrics.normalizedPreview || '—'}
            </div>
          </div>
        </div>

        {/* Fields 2, 3, 8, 9 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
          <div>
            <label className={`block text-[11px] font-mono mb-1 ${labelText}`}>2. Message Source</label>
            <select value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} className={inputCls}>
              {['WhatsApp', 'Instagram', 'Facebook', 'X (Twitter)', 'Telegram', 'Discord', 'YouTube', 'Email', 'SMS', 'Other'].map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={`block text-[11px] font-mono mb-1 ${labelText}`}>3. Message Category</label>
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className={inputCls}>
              {['General Conversation', 'Personal Communication', 'Financial Communication', 'Account Verification', 'Promotional Message', 'Unknown Sender', 'Threatening Message', 'Suspicious Communication'].map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={`block text-[11px] font-mono mb-1 ${labelText}`}>8. Language Preference</label>
            <select value={form.languagePref} onChange={(e) => setForm({ ...form, languagePref: e.target.value })} className={inputCls}>
              {['Automatic Detection', 'English', 'Tamil', 'Tanglish', 'English + Tamil', 'Other'].map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>
          <div>
            <label className={`block text-[11px] font-mono mb-1 ${labelText}`}>9. Analysis Mode</label>
            <select value={form.analysisMode} onChange={(e) => setForm({ ...form, analysisMode: e.target.value })} className={inputCls}>
              {['Standard NLP Analysis', 'Hybrid ML Analysis', 'Transformer-Based Analysis', 'Full Threat Intelligence Analysis'].map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Fields 4, 5, 6 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-4">
          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <div className={`text-[11px] font-mono font-semibold ${purpleText}`}>4. Sender Information</div>
            <div className="grid grid-cols-2 gap-2">
              <input placeholder="Sender ID / @user" value={form.senderId} onChange={(e) => setForm({ ...form, senderId: e.target.value })} className={inputCls} />
              <input placeholder="Display Name" value={form.displayName} onChange={(e) => setForm({ ...form, displayName: e.target.value })} className={inputCls} />
              <select value={form.accountType} onChange={(e) => setForm({ ...form, accountType: e.target.value })} className={inputCls}>
                <option>Individual</option><option>Business / Brand</option><option>Automated / Bot</option>
              </select>
              <select value={form.verifiedStatus} onChange={(e) => setForm({ ...form, verifiedStatus: e.target.value })} className={inputCls}>
                <option>Unverified</option><option>Verified</option>
              </select>
              <select value={form.contactStatus} onChange={(e) => setForm({ ...form, contactStatus: e.target.value })} className={inputCls}>
                <option>Unknown</option><option>Known</option>
              </select>
              <div className={`text-[10px] font-mono flex items-center ${labelText}`}>Rep: No external feed</div>
            </div>
          </div>

          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <div className={`text-[11px] font-mono font-semibold ${purpleText}`}>5. Recipient Information</div>
            <div className="grid grid-cols-2 gap-2">
              <input placeholder="Recipient ID (optional)" value={form.recipientId} onChange={(e) => setForm({ ...form, recipientId: e.target.value })} className={inputCls} />
              <select value={form.communicationType} onChange={(e) => setForm({ ...form, communicationType: e.target.value })} className={inputCls}>
                <option>Individual</option><option>Group</option>
              </select>
              <select value={form.visibility} onChange={(e) => setForm({ ...form, visibility: e.target.value })} className={inputCls}>
                <option>Private</option><option>Public</option>
              </select>
              <select value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })} className={inputCls}>
                <option>Direct User</option><option>Community Channel</option><option>Customer Group</option>
              </select>
            </div>
            <input placeholder="Communication context..." value={form.contextType} onChange={(e) => setForm({ ...form, contextType: e.target.value })} className={inputCls} />
          </div>

          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <div className="flex items-center justify-between">
              <span className={`text-[11px] font-mono font-semibold ${purpleText}`}>6. Message Timestamp</span>
              <label className="flex items-center gap-1 text-[10px] font-mono">
                <input type="checkbox" checked={form.useCurrentTimestamp} onChange={(e) => setForm({ ...form, useCurrentTimestamp: e.target.checked })} /> Auto Now
              </label>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input type="date" disabled={form.useCurrentTimestamp} value={form.messageDate} onChange={(e) => setForm({ ...form, messageDate: e.target.value })} className={inputCls} />
              <input type="time" disabled={form.useCurrentTimestamp} value={form.messageTime} onChange={(e) => setForm({ ...form, messageTime: e.target.value })} className={inputCls} />
            </div>
            <input placeholder="Timezone" value={form.timezone} onChange={(e) => setForm({ ...form, timezone: e.target.value })} className={inputCls} />
          </div>
        </div>

        {/* Fields 7, 10, 11, 12 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <label className={`block text-[11px] font-mono font-semibold ${isLight ? 'text-amber-700' : 'text-amber-300'}`}>
              7. URL Analysis (Multiple URLs separated by space/comma/newline; auto-detected: {liveMetrics.detectedUrls.length})
            </label>
            <textarea
              rows={2}
              value={form.urlsRaw}
              onChange={(e) => setForm({ ...form, urlsRaw: e.target.value })}
              placeholder="e.g., http://bit.ly/verify-now http://192.168.1.1/login"
              className={inputCls}
            />
            <label className={`block text-[11px] font-mono font-semibold pt-1 ${labelText}`}>11. Additional Context</label>
            <textarea
              rows={2}
              value={form.additionalContext}
              onChange={(e) => setForm({ ...form, additionalContext: e.target.value })}
              placeholder="Provide additional context about the conversation, previous messages, communication purpose, or suspicious activities."
              className={inputCls}
            />
          </div>

          <div className={`p-3 rounded-xl border space-y-2.5 ${subBoxCls}`}>
            <div className={`text-[11px] font-mono font-semibold ${accentText}`}>10. Detection Configuration &amp; 12. Evidence Attachment</div>
            <div className="flex items-center justify-between gap-3 text-xs font-mono">
              <span>Confidence Threshold: {form.confidenceThreshold}%</span>
              <input
                type="range"
                min={0}
                max={100}
                value={form.confidenceThreshold}
                onChange={(e) => setForm({ ...form, confidenceThreshold: Number(e.target.value) })}
                className="w-40 accent-sky-600"
              />
            </div>
            <div className="flex items-center justify-between gap-2 text-xs font-mono">
              <span>Sensitivity:</span>
              <div className="flex gap-1.5">
                {['Low', 'Medium', 'High'].map((lvl) => (
                  <button
                    key={lvl}
                    type="button"
                    onClick={() => setForm({ ...form, sensitivity: lvl })}
                    className={`px-2.5 py-0.5 rounded border text-[11px] ${
                      form.sensitivity === lvl
                        ? isLight ? 'bg-sky-100 border-sky-500 text-sky-800 font-semibold' : 'bg-cyan-500/20 border-cyan-400 text-[#00E5FF]'
                        : isLight ? 'border-slate-300 text-slate-600 bg-white' : 'border-slate-700 text-slate-400'
                    }`}
                  >
                    {lvl}
                  </button>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-[11px] font-mono">
              <label className="flex items-center gap-1.5"><input type="checkbox" checked={form.enableUrlAnalysis} onChange={(e) => setForm({ ...form, enableUrlAnalysis: e.target.checked })} /> URL Analysis</label>
              <label className="flex items-center gap-1.5"><input type="checkbox" checked={form.enableTanglishNorm} onChange={(e) => setForm({ ...form, enableTanglishNorm: e.target.checked })} /> Tanglish Norm.</label>
              <label className="flex items-center gap-1.5"><input type="checkbox" checked={form.enableDirectThreatOverride} onChange={(e) => setForm({ ...form, enableDirectThreatOverride: e.target.checked })} /> Threat Override</label>
              <label className="flex items-center gap-1.5"><input type="checkbox" checked={form.enableExplainability} onChange={(e) => setForm({ ...form, enableExplainability: e.target.checked })} /> Explainability (XAI)</label>
            </div>
            <div className={`pt-1 flex flex-wrap items-center justify-between gap-2 border-t ${isLight ? 'border-slate-200' : 'border-slate-800/80'}`}>
              <input type="file" accept=".txt,.csv,.json" onChange={handleEvidenceFile} className={`text-[11px] font-mono ${labelText}`} />
              {evidenceMeta && <span className={`text-[10px] font-mono ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>{evidenceMeta.name} ({evidenceMeta.sizeKb} KB)</span>}
            </div>
          </div>
        </div>

        {/* 5 Action Buttons */}
        <div className="flex flex-wrap gap-2.5">
          <button
            type="button"
            disabled={loading}
            onClick={() => runAnalysis('Standard NLP Analysis')}
            className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-orbitron text-xs font-bold flex items-center gap-1.5"
          >
            <Play className="w-3.5 h-3.5" /> Analyze Message
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={runUrlOnly}
            className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-orbitron text-xs font-bold flex items-center gap-1.5"
          >
            <Link2 className="w-3.5 h-3.5" /> Analyze URLs
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => runAnalysis('Full Threat Intelligence Analysis')}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-purple-600 text-white font-orbitron text-xs font-extrabold flex items-center gap-1.5 shadow-md"
          >
            <ShieldAlert className="w-3.5 h-3.5" /> {loading ? 'Executing...' : 'Run Full Threat Assessment'}
          </button>
          <button
            type="button"
            onClick={() => { setForm(INITIAL_FORM); setResult(null); setUrlOnlyResult(null); setEvidenceMeta(null); setErrorMsg(''); }}
            className={`px-3.5 py-2 rounded-xl border text-xs font-mono flex items-center gap-1.5 ${isLight ? 'border-slate-300 text-slate-700 hover:bg-slate-100' : 'border-slate-700 hover:border-slate-500'}`}
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset Form
          </button>
          <button
            type="button"
            disabled={!result}
            onClick={exportReport}
            className={`px-3.5 py-2 rounded-xl border disabled:opacity-40 text-xs font-mono flex items-center gap-1.5 ${isLight ? 'border-emerald-300 text-emerald-700 bg-emerald-50' : 'border-emerald-500/40 text-emerald-400'}`}
          >
            <Download className="w-3.5 h-3.5" /> Export Analysis Report
          </button>
        </div>
      </div>

      {urlOnlyResult && (
        <div className={`rounded-2xl p-4 border ${cardCls}`}>
          <h3 className={`font-orbitron text-xs font-bold uppercase mb-2 ${isLight ? 'text-amber-700' : 'text-amber-400'}`}>Standalone URL Inspection ({urlOnlyResult.count} URLs)</h3>
          <div className="space-y-2 text-xs font-mono">
            {urlOnlyResult.urls.map((u, i) => (
              <div key={i} className={`p-2.5 rounded-lg border flex flex-wrap justify-between gap-2 ${subBoxCls}`}>
                <span>{u.originalUrl} ({u.domain})</span>
                <span className={`px-2 py-0.5 rounded border ${sevBadge(u.riskClassification)}`}>{u.riskClassification} ({u.riskScore})</span>
                <div className={`w-full text-[11px] ${labelText}`}>{u.httpsStatus} • {u.reason}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {result && (
        <div className="space-y-5">
          <div className={`rounded-2xl p-5 border ${cardCls}`}>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h3 className={`font-orbitron text-xs font-bold uppercase ${accentText}`}>A. Overall Detection Result</h3>
              <span className={`px-3 py-1 rounded-full text-xs font-mono font-bold border ${sevBadge(result.overall.threatSeverity)}`}>
                {result.overall.threatSeverity} • {result.overall.predictedClassification}
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
              <div className={`p-3 rounded-xl border ${subBoxCls}`}>
                <div className={`${labelText} text-[10px]`}>OVERALL RISK SCORE</div>
                <div className={`text-lg font-orbitron font-bold ${accentText}`}>{result.overall.overallRiskScore}/100</div>
              </div>
              <div className={`p-3 rounded-xl border ${subBoxCls}`}>
                <div className={`${labelText} text-[10px]`}>CONFIDENCE SCORE</div>
                <div className="text-lg font-orbitron font-bold">{(result.overall.confidenceScore * 100).toFixed(1)}%</div>
              </div>
              <div className={`p-3 rounded-xl border ${subBoxCls}`}>
                <div className={`${labelText} text-[10px]`}>THREAT PROBABILITY</div>
                <div className={`text-lg font-orbitron font-bold ${isLight ? 'text-amber-600' : 'text-amber-400'}`}>{(result.overall.threatProbability * 100).toFixed(1)}%</div>
              </div>
              <div className={`p-3 rounded-xl border ${subBoxCls}`}>
                <div className={`${labelText} text-[10px]`}>DURATION &amp; MODEL</div>
                <div className={`text-sm font-bold ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>{result.overall.processingDurationMs} ms</div>
                <div className={`text-[10px] truncate ${labelText}`} title={result.overall.modelUsed}>{result.overall.modelUsed}</div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className={`rounded-2xl p-5 border ${cardCls}`}>
              <h3 className={`font-orbitron text-xs font-bold uppercase mb-3 ${purpleText}`}>B. Threat Classification Details</h3>
              {result.classificationDetails?.length > 0 ? (
                <div className="space-y-2.5 max-h-72 overflow-y-auto">
                  {result.classificationDetails.map((c, idx) => (
                    <div key={idx} className={`p-3 rounded-xl border text-xs ${subBoxCls}`}>
                      <div className="flex justify-between font-mono font-bold">
                        <span className={accentText}>{c.category}</span>
                        <span>{c.status} • Contrib {c.riskContribution} • {(c.confidence * 100).toFixed(0)}%</span>
                      </div>
                      <p className={`text-[11px] mt-1 ${labelText}`}>{c.explanation}</p>
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {c.matchingIndicators.map((m, mi) => (
                          <span key={mi} className={`px-1.5 py-0.5 rounded border text-[10px] font-mono ${isLight ? 'bg-sky-50 text-sky-700 border-sky-200' : 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30'}`}>{m}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className={`text-xs font-mono flex items-center gap-2 ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}><ShieldCheck className="w-4 h-4" /> No elevated threat categories identified.</div>
              )}
            </div>

            <div className={`rounded-2xl p-5 border ${cardCls}`}>
              <h3 className={`font-orbitron text-xs font-bold uppercase mb-3 flex items-center gap-2 ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>
                <UserCheck className="w-4 h-4" /> F. Recommended Moderator Action (Human-Controlled)
              </h3>
              <div className="space-y-2.5 text-xs">
                <div className={`p-3 rounded-xl border font-mono font-bold ${isLight ? 'border-sky-300 bg-sky-50 text-sky-800' : 'border-cyan-500/30 bg-cyan-500/10 text-[#00E5FF]'}`}>
                  {result.moderationRecommendation.suggestedAction}
                </div>
                <p><strong>Reason:</strong> <span className={labelText}>{result.moderationRecommendation.reason}</span></p>
                <p><strong>Severity Justification:</strong> <span className={labelText}>{result.moderationRecommendation.severityJustification}</span></p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {result.moderationRecommendation.supportingEvidence?.map((ev, i) => (
                    <span key={i} className={`px-2 py-0.5 rounded border text-[10px] font-mono ${isLight ? 'bg-red-50 text-red-700 border-red-200' : 'bg-red-500/15 text-red-300 border-red-500/30'}`}>{ev}</span>
                  ))}
                </div>
                <div className={`pt-2 border-t text-[11px] font-mono ${isLight ? 'border-slate-200 text-amber-700' : 'border-slate-800 text-amber-300'}`}>
                  Human Review Required: {result.moderationRecommendation.humanReviewRequired ? 'YES (Pending Moderator Queue)' : 'Optional'} • Auto-Block: DISABLED
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className={`rounded-2xl p-5 border ${cardCls}`}>
              <h3 className={`font-orbitron text-xs font-bold uppercase mb-2 ${accentText}`}>
                C. NLP Explainability (4-Tier Token Highlighting &amp; TF-IDF Features)
              </h3>
              <p className={`text-[11px] font-mono mb-3 ${labelText}`}>{result.explainability.decisionSummary}</p>
              <div className={`flex flex-wrap gap-1.5 p-3 rounded-xl border mb-3 ${subBoxCls}`}>
                {result.explainability.tokens?.map((t, i) => (
                  <span key={i} title={`Attribution weight: ${t.weight}`} className={`px-2 py-0.5 rounded border text-xs font-mono ${tokenTierCls(t.tier)}`}>
                    {t.token} <span className="opacity-70 text-[10px]">({t.weight > 0 ? `+${t.weight}` : t.weight})</span>
                  </span>
                ))}
              </div>
              <div className="flex flex-wrap gap-3 text-[10px] font-mono mb-3">
                <span className="text-emerald-600 dark:text-emerald-400">■ Green: Normal</span>
                <span className="text-yellow-600 dark:text-yellow-400">■ Yellow: Potentially Suspicious</span>
                <span className="text-amber-600 dark:text-amber-400">■ Orange: Medium-Risk</span>
                <span className="text-red-600 dark:text-red-400">■ Red: High-Risk</span>
              </div>
              {result.explainability.tfidfTopFeatures?.length > 0 && (
                <div className="h-44">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={result.explainability.tfidfTopFeatures.slice(0, 7)} layout="vertical">
                      <XAxis type="number" stroke={axisStroke} fontSize={9} />
                      <YAxis type="category" dataKey="feature" stroke={axisStroke} fontSize={9} width={110} />
                      <Tooltip />
                      <Bar dataKey="weight" name="TF-IDF Weight">
                        {result.explainability.tfidfTopFeatures.slice(0, 7).map((entry, idx) => (
                          <Cell key={idx} fill={entry.weight >= 0 ? '#ef4444' : '#10b981'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className={`rounded-2xl p-5 border ${cardCls}`}>
              <h3 className={`font-orbitron text-xs font-bold uppercase mb-3 ${purpleText}`}>D. Language &amp; Normalization Analysis</h3>
              <div className="grid grid-cols-2 gap-2 text-xs font-mono mb-3">
                <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>
                  <div className={`text-[10px] ${labelText}`}>DETECTED LANGUAGE</div>
                  <div className={`${accentText} font-bold`}>{result.languageAnalysis.detectedLanguage}</div>
                </div>
                <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>
                  <div className={`text-[10px] ${labelText}`}>LANG CONFIDENCE / MIX</div>
                  <div>{(result.languageAnalysis.languageConfidence * 100).toFixed(1)}% / {result.languageAnalysis.codeMixingPct}% mixed</div>
                </div>
                <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>
                  <div className={`text-[10px] ${labelText}`}>WORD SPLIT (EN / TA)</div>
                  <div>{result.languageAnalysis.englishWordPct}% EN • {result.languageAnalysis.tanglishOrTamilPct}% TA</div>
                </div>
                <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>
                  <div className={`text-[10px] ${labelText}`}>TANGLISH IDENTIFIED</div>
                  <div>{result.languageAnalysis.tanglishIdentified ? 'Yes' : 'No'}</div>
                </div>
              </div>
              <div className={`text-xs font-mono p-3 rounded-lg border mb-2 ${subBoxCls}`}>
                <div className={`text-[10px] mb-1 ${labelText}`}>NORMALIZED MESSAGE</div>
                <div>{result.languageAnalysis.normalizedMessage}</div>
              </div>
              <div className={`text-[11px] font-mono ${labelText}`}>
                Detected Slang / Abbreviations: {result.languageAnalysis.detectedSlangAndAbbrev?.join(', ') || 'None'}
              </div>
            </div>
          </div>

          <div className={`rounded-2xl p-5 border ${cardCls}`}>
            <h3 className={`font-orbitron text-xs font-bold uppercase mb-3 ${isLight ? 'text-amber-700' : 'text-amber-400'}`}>E. URL Security Analysis</h3>
            {result.urlSecurity?.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-xs font-mono text-left border-collapse">
                  <thead>
                    <tr className={`border-b ${isLight ? 'border-slate-200 text-slate-600' : 'border-slate-800 text-slate-400'}`}>
                      <th className="py-2 pr-3">URL</th>
                      <th className="py-2 pr-3">Domain / Structure</th>
                      <th className="py-2 pr-3">HTTPS Status</th>
                      <th className="py-2 pr-3">Risk</th>
                      <th className="py-2 pr-3">Reputation &amp; Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.urlSecurity.map((u, idx) => (
                      <tr key={idx} className={`border-b ${isLight ? 'border-slate-200' : 'border-slate-800/60'}`}>
                        <td className={`py-2 pr-3 break-all ${accentText}`}>{u.originalUrl}</td>
                        <td className="py-2 pr-3">{u.domain}<div className={`text-[10px] ${labelText}`}>{u.structure}</div></td>
                        <td className="py-2 pr-3">{u.httpsStatus}</td>
                        <td className="py-2 pr-3">
                          <span className={`px-2 py-0.5 rounded border ${sevBadge(u.riskClassification)}`}>
                            {u.riskClassification} ({u.riskScore})
                          </span>
                        </td>
                        <td className="py-2 pr-3">{u.reason}<div className={`text-[10px] ${labelText}`}>{u.domainReputation}</div></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className={`text-xs font-mono flex items-center gap-2 ${labelText}`}>
                <FileText className="w-4 h-4" /> No URLs present in message or URL input field.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
