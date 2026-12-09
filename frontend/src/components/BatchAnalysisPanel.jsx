import React, { useEffect, useMemo, useState } from 'react';
import { Database, Download, FileSpreadsheet, Filter, Play, Search, Upload } from 'lucide-react';
import { inspectDatasetQuality, parseUploadedDataset } from '../utils/textPreview';

export default function BatchAnalysisPanel({ apiBaseUrl, isLight }) {
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [fileMeta, setFileMeta] = useState(null);
  const [columns, setColumns] = useState(['text']);
  const [rawRows, setRawRows] = useState([]);
  const [textCol, setTextCol] = useState('text');
  const [idCol] = useState('id');
  const [langPref, setLangPref] = useState('Automatic Detection');
  const [modelMode, setModelMode] = useState('Hybrid ML Analysis');
  const [confThreshold, setConfThreshold] = useState(50);
  const [sevFilterConfig, setSevFilterConfig] = useState('All Tiers');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [batchOutput, setBatchOutput] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');

  const cardCls = isLight
    ? 'bg-white/95 border-slate-200 shadow-sm text-slate-900'
    : 'bg-[#081023]/90 border-slate-800/90 text-slate-100';
  const subBoxCls = isLight
    ? 'bg-slate-50/90 border-slate-200 text-slate-800'
    : 'bg-[#030712]/55 border-slate-800/80 text-slate-100';
  const inputCls = isLight
    ? 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-white border-slate-300 text-slate-900'
    : 'w-full border rounded-lg px-2.5 py-1.5 text-xs bg-[#030712] border-slate-800 text-slate-100';
  const accentText = isLight ? 'text-sky-700' : 'text-[#00E5FF]';
  const labelText = isLight ? 'text-slate-600' : 'text-slate-400';

  useEffect(() => {
    fetch(`${apiBaseUrl}/api/v3/datasets/preview`)
      .then((r) => (r.ok ? r.json() : { datasets: [] }))
      .then((d) => setDatasets(d.datasets || []))
      .catch(() => {});
  }, [apiBaseUrl]);

  const qualityReport = useMemo(() => inspectDatasetQuality(rawRows, textCol), [rawRows, textCol]);

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
      setErrorMsg('File exceeds 2 MB validation limit.');
      return;
    }
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!['csv', 'txt', 'json'].includes(ext)) {
      setErrorMsg('Supported formats: CSV, TXT, JSON.');
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      try {
        const parsed = parseUploadedDataset(file.name, String(ev.target?.result || ''));
        setFileMeta({ fileName: file.name, fileSizeKb: (file.size / 1024).toFixed(1) });
        setColumns(parsed.columns.length ? parsed.columns : ['text']);
        setRawRows(parsed.rows || []);
        const detectedText = parsed.columns.find((c) => c.toLowerCase().includes('text') || c.toLowerCase().includes('message')) || parsed.columns[0] || 'text';
        setTextCol(detectedText);
        setSelectedDatasetId('');
        setBatchOutput(null);
        setErrorMsg('');
      } catch (err) {
        setErrorMsg(`Failed to parse file: ${err.message}`);
      }
    };
    reader.readAsText(file);
  };

  const handleSelectBuiltin = (id) => {
    setSelectedDatasetId(id);
    const ds = datasets.find((d) => d.id === id);
    if (!ds) return;
    setFileMeta({ fileName: ds.id, fileSizeKb: 'Built-in Split' });
    setColumns(ds.columns || ['text']);
    setRawRows(ds.sample || []);
    setTextCol(ds.columns.includes('text') ? 'text' : ds.columns[0] || 'text');
    setBatchOutput(null);
    setErrorMsg('');
  };

  const runBatch = async () => {
    if (rawRows.length === 0) {
      setErrorMsg('Upload a CSV/TXT/JSON file or select a built-in dataset first.');
      return;
    }
    setErrorMsg('');
    setLoading(true);
    try {
      const payloadRows = rawRows.slice(0, 200).map((r, i) => ({
        id: String(r[idCol] ?? i + 1),
        text: String(r[textCol] ?? ''),
      }));
      const res = await fetch(`${apiBaseUrl}/api/v3/batch-analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          records: payloadRows,
          languagePref: langPref,
          analysisMode: modelMode,
          confidenceThreshold: Number(confThreshold),
          sensitivity: sevFilterConfig === 'High Priority Only' ? 'High' : 'Medium',
        }),
      });
      if (!res.ok) throw new Error(`Batch endpoint returned ${res.status}`);
      setBatchOutput(await res.json());
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const filteredResults = useMemo(() => {
    const items = batchOutput?.results || [];
    return items.filter((item) => {
      const matchSev = severityFilter === 'ALL' || item.severity === severityFilter;
      const q = searchQuery.trim().toLowerCase();
      const matchSearch = !q || item.textPreview.toLowerCase().includes(q) || item.language.toLowerCase().includes(q);
      return matchSev && matchSearch;
    });
  }, [batchOutput, severityFilter, searchQuery]);

  const exportCsv = () => {
    if (!filteredResults.length) return;
    const hdr = 'rowId,language,severity,riskScore,confidence,urlRisk,textPreview\n';
    const body = filteredResults
      .map((r) => `"${r.rowId}","${r.language}","${r.severity}",${r.riskScore},${r.confidence},"${r.urlRisk}","${r.textPreview.replace(/"/g, '""')}"`)
      .join('\n');
    const blob = new Blob([hdr + body], { type: 'text/csv' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'batch_threat_results.csv';
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className={`rounded-2xl p-5 border ${cardCls}`}>
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className={`w-4 h-4 ${accentText}`} />
            <h2 className={`font-orbitron text-sm font-bold uppercase tracking-wider ${accentText}`}>Batch Message Analysis</h2>
          </div>
          <span className={`text-[11px] font-mono ${labelText}`}>CSV / TXT / JSON upload or built-in splits (up to 200 rows/run)</span>
        </div>

        {errorMsg && <div className={`mb-3 p-2.5 rounded-lg border text-xs font-mono ${isLight ? 'bg-red-50 border-red-300 text-red-700' : 'bg-red-500/15 border-red-500/40 text-red-300'}`}>{errorMsg}</div>}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-4">
          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <label className={`text-[11px] font-mono font-semibold flex items-center gap-1.5 ${accentText}`}>
              <Upload className="w-3.5 h-3.5" /> 1. Upload CSV / TXT / JSON (&le; 2 MB)
            </label>
            <input type="file" accept=".csv,.txt,.json" onChange={handleFileUpload} className={`text-xs font-mono w-full ${labelText}`} />
            <label className={`text-[11px] font-mono font-semibold flex items-center gap-1.5 pt-2 ${isLight ? 'text-indigo-700' : 'text-purple-300'}`}>
              <Database className="w-3.5 h-3.5" /> Or Select Existing Split Sample
            </label>
            <select value={selectedDatasetId} onChange={(e) => handleSelectBuiltin(e.target.value)} className={inputCls}>
              <option value="">-- Choose dataset split --</option>
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>{d.name} ({d.rows} rows)</option>
              ))}
            </select>
          </div>

          <div className={`p-3 rounded-xl border space-y-2 ${subBoxCls}`}>
            <div className={`text-[11px] font-mono font-semibold ${isLight ? 'text-indigo-700' : 'text-purple-300'}`}>2. Column Mapping &amp; Model Options</div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <span className={`text-[10px] font-mono ${labelText}`}>Text Column</span>
                <select value={textCol} onChange={(e) => setTextCol(e.target.value)} className={inputCls}>
                  {columns.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div>
                <span className={`text-[10px] font-mono ${labelText}`}>Language Hint</span>
                <select value={langPref} onChange={(e) => setLangPref(e.target.value)} className={inputCls}>
                  <option>Automatic Detection</option><option>English</option><option>Tanglish</option><option>Tamil</option>
                </select>
              </div>
              <div>
                <span className={`text-[10px] font-mono ${labelText}`}>Model Selection</span>
                <select value={modelMode} onChange={(e) => setModelMode(e.target.value)} className={inputCls}>
                  <option>Hybrid ML Analysis</option><option>Standard NLP Analysis</option><option>Full Threat Intelligence Analysis</option>
                </select>
              </div>
              <div>
                <span className={`text-[10px] font-mono ${labelText}`}>Severity Focus</span>
                <select value={sevFilterConfig} onChange={(e) => setSevFilterConfig(e.target.value)} className={inputCls}>
                  <option>All Tiers</option><option>High Priority Only</option>
                </select>
              </div>
            </div>
            <div className="flex items-center justify-between text-[11px] font-mono">
              <span>Threshold: {confThreshold}%</span>
              <input type="range" min={0} max={100} value={confThreshold} onChange={(e) => setConfThreshold(Number(e.target.value))} className="w-32 accent-sky-600" />
            </div>
          </div>

          <div className={`p-3 rounded-xl border space-y-1.5 text-xs font-mono ${subBoxCls}`}>
            <div className={`text-[11px] font-semibold ${isLight ? 'text-amber-700' : 'text-amber-300'}`}>3. Pre-Processing Inspection</div>
            <div>File: <span className={`${accentText} font-semibold`}>{fileMeta?.fileName || 'None selected'}</span> ({fileMeta?.fileSizeKb || 0} KB)</div>
            <div>Total Records Loaded: <b>{qualityReport.totalRecords}</b></div>
            <div className="truncate">Detected Columns: {columns.join(', ')}</div>
            <div className="grid grid-cols-3 gap-1 pt-1 text-[10px]">
              <div className={`p-1.5 rounded border ${cardCls}`}>Missing: {qualityReport.missingValues}</div>
              <div className={`p-1.5 rounded border ${cardCls}`}>Dupes: {qualityReport.duplicateRecords}</div>
              <div className={`p-1.5 rounded border ${cardCls}`}>Invalid: {qualityReport.invalidEntries}</div>
            </div>
          </div>
        </div>

        <button
          onClick={runBatch}
          disabled={loading || rawRows.length === 0}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-purple-600 text-white font-orbitron text-xs font-extrabold disabled:opacity-40 flex items-center gap-2 shadow-md"
        >
          <Play className="w-4 h-4" /> {loading ? 'Running Batch Classification...' : 'Execute Batch Analysis'}
        </button>
      </div>

      {batchOutput && (
        <div className={`rounded-2xl p-5 border ${cardCls} space-y-4`}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className={`font-orbitron text-xs font-bold uppercase ${accentText}`}>Batch Post-Processing Summary</h3>
            <button onClick={exportCsv} className={`px-3 py-1.5 rounded-lg border text-xs font-mono flex items-center gap-1.5 ${isLight ? 'border-emerald-300 bg-emerald-50 text-emerald-700' : 'border-emerald-500/40 text-emerald-400'}`}>
              <Download className="w-3.5 h-3.5" /> Export Filtered CSV
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 text-xs font-mono">
            <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>Processed: <b>{batchOutput.summary.totalProcessed}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-emerald-700' : 'text-emerald-400'}`}>OK: <b>{batchOutput.summary.successful}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-red-700' : 'text-red-400'}`}>Failed: <b>{batchOutput.summary.failed}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-emerald-700' : 'text-emerald-300'}`}>Safe: <b>{batchOutput.summary.safeCount}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-yellow-700' : 'text-yellow-300'}`}>Low: <b>{batchOutput.summary.lowCount}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-amber-700' : 'text-amber-400'}`}>Med: <b>{batchOutput.summary.mediumCount}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls} ${isLight ? 'text-red-700' : 'text-red-400'}`}>High: <b>{batchOutput.summary.highCount}</b></div>
            <div className={`p-2.5 rounded-lg border ${subBoxCls}`}>Avg Conf: <b>{(batchOutput.summary.averageConfidence * 100).toFixed(1)}%</b> ({batchOutput.summary.processingDurationMs} ms)</div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-1.5 flex-1 min-w-[200px]">
              <Search className={`w-4 h-4 ${labelText}`} />
              <input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search batch predictions..." className={inputCls} />
            </div>
            <div className="flex items-center gap-1.5 text-xs font-mono">
              <Filter className={`w-3.5 h-3.5 ${labelText}`} />
              {['ALL', 'NONE', 'LOW', 'MEDIUM', 'HIGH'].map((s) => (
                <button
                  key={s}
                  onClick={() => setSeverityFilter(s)}
                  className={`px-2 py-1 rounded border ${
                    severityFilter === s
                      ? isLight ? 'border-sky-500 text-sky-700 bg-sky-50 font-semibold' : 'border-cyan-400 text-[#00E5FF] bg-cyan-500/10'
                      : isLight ? 'border-slate-300 text-slate-600 bg-white' : 'border-slate-700 text-slate-400'
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto max-h-96">
            <table className="w-full text-xs font-mono text-left border-collapse">
              <thead>
                <tr className={`border-b ${isLight ? 'border-slate-200 text-slate-600' : 'border-slate-800 text-slate-400'}`}>
                  <th className="py-2 pr-2">ID</th>
                  <th className="py-2 pr-2">Language</th>
                  <th className="py-2 pr-2">Severity</th>
                  <th className="py-2 pr-2">Risk</th>
                  <th className="py-2 pr-2">Conf</th>
                  <th className="py-2 pr-2">URL</th>
                  <th className="py-2 pr-2">Message Preview (PII Redacted)</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((r, i) => (
                  <tr key={i} className={`border-b ${isLight ? 'border-slate-200 hover:bg-slate-50' : 'border-slate-800/60 hover:bg-slate-900/50'}`}>
                    <td className="py-2 pr-2">{r.rowId}</td>
                    <td className={`py-2 pr-2 ${accentText}`}>{r.language}</td>
                    <td className="py-2 pr-2">{r.severity}</td>
                    <td className="py-2 pr-2">{r.riskScore}</td>
                    <td className="py-2 pr-2">{(r.confidence * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-2">{r.urlRisk}</td>
                    <td className="py-2 pr-2">{r.textPreview}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
