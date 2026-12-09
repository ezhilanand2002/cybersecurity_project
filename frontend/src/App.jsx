import React, { useState, useEffect } from 'react';
import AmbientBackground from './components/AmbientBackground';
import {
  ShieldAlert,
  ShieldCheck,
  Activity,
  Database,
  Cpu,
  Search,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Zap,
  Clock,
  Layers,
  ChevronDown,
  ChevronUp,
  BarChart3,
  Sparkles,
  Sun,
  Moon,
  Globe,
  PlusCircle,
  ToggleLeft,
  ToggleRight,
  Terminal,
  Lock,
  ArrowRight,
  Play,
  Check,
  Eye,
  TrendingUp,
  PieChart as PieIcon,
  Crosshair,
  Sliders,
  FileText
} from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Legend
} from 'recharts';

const getApiBaseUrl = () => {
  const host = typeof window !== 'undefined' && window.location.hostname ? window.location.hostname : 'localhost';
  return `http://${host}:8000`;
};

const API_BASE_URL = getApiBaseUrl();

// Custom Cyber Shield Logo Component
function CyberShieldLogo({ className = "w-10 h-10" }) {
  return (
    <svg className={className} viewBox="0 0 100 120" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="shieldOuterGrad" x1="50" y1="0" x2="50" y2="120" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#00E5FF" />
          <stop offset="50%" stopColor="#0284c7" />
          <stop offset="100%" stopColor="#0369a1" />
        </linearGradient>
        <linearGradient id="shieldInnerGrad" x1="0" y1="20" x2="100" y2="100" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#0284c7" />
          <stop offset="50%" stopColor="#0f172a" />
          <stop offset="100%" stopColor="#030712" />
        </linearGradient>
        <linearGradient id="lockGrad" x1="30" y1="40" x2="70" y2="90" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#38bdf8" />
          <stop offset="100%" stopColor="#0284c7" />
        </linearGradient>
        <filter id="cyanGlow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
      </defs>

      <path
        d="M50 4 L92 20 V55 C92 82 72 106 50 116 C28 106 8 82 8 55 V20 L50 4 Z"
        fill="url(#shieldOuterGrad)"
        stroke="#38bdf8"
        strokeWidth="2.5"
        filter="url(#cyanGlow)"
      />

      <path
        d="M50 10 L86 24 V54 C86 78 68 99 50 108 C32 99 14 78 14 54 V24 L50 10 Z"
        fill="url(#shieldInnerGrad)"
        stroke="#00E5FF"
        strokeWidth="1.5"
      />

      <g stroke="#00E5FF" strokeWidth="2" strokeLinecap="round" opacity="0.85">
        <path d="M22 42 H34 L40 48 V56" />
        <circle cx="22" cy="42" r="3" fill="#00E5FF" />
        <path d="M20 58 H30 L36 64" />
        <circle cx="20" cy="58" r="3" fill="#00E5FF" />
        
        <path d="M78 42 H66 L60 48 V56" />
        <circle cx="78" cy="42" r="3" fill="#00E5FF" />
        <path d="M80 58 H70 L64 64" />
        <circle cx="80" cy="58" r="3" fill="#00E5FF" />

        <path d="M50 82 V98" />
        <circle cx="50" cy="98" r="3.5" fill="#00FFC6" />
      </g>

      <path
        d="M38 52 V44 C38 37 43 32 50 32 C57 32 62 37 62 44 V52"
        stroke="#00E5FF"
        strokeWidth="4.5"
        strokeLinecap="round"
        fill="none"
      />
      <rect
        x="32"
        y="50"
        width="36"
        height="32"
        rx="6"
        fill="url(#lockGrad)"
        stroke="#38bdf8"
        strokeWidth="2"
      />
      <circle cx="50" cy="62" r="4" fill="#030712" />
      <path d="M48 64 L46 73 H54 L52 64 Z" fill="#030712" />

      <path
        d="M50 0 L52 4 L56 5 L52 6 L50 10 L48 6 L44 5 L48 4 Z"
        fill="#ffffff"
        filter="url(#cyanGlow)"
      />
    </svg>
  );
}

export default function App() {
  const [theme, setTheme] = useState('light');
  const [activeTab, setActiveTab] = useState('threat-detector');

  const [typingText, setTypingText] = useState('');
  const fullTypingText = 'nlp_model.analyze_threat("Urgent ah OTP send pannu, account block aagum")';
  const [progress, setProgress] = useState(0);

  // Cyberbullying State
  const [history, setHistory] = useState([]);
  const [inputText, setInputText] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [currentAnalysis, setCurrentAnalysis] = useState(null);

  // V2 Threat Detection State
  const [threatInputText, setThreatInputText] = useState('');
  const [threatAnalyzing, setThreatAnalyzing] = useState(false);
  const [currentThreatAnalysis, setCurrentThreatAnalysis] = useState(null);
  const [threatHistory, setThreatHistory] = useState([]);
  const [rules, setRules] = useState([]);

  // Rule Creator States
  const [newRuleName, setNewRuleName] = useState('');
  const [newRuleLanguage, setNewRuleLanguage] = useState('All');
  const [newRulePattern, setNewRulePattern] = useState('');
  const [newRuleCategory, setNewRuleCategory] = useState('CREDENTIAL_THEFT');
  const [newRuleSeverity, setNewRuleSeverity] = useState('HIGH');
  const [newRuleRiskScore, setNewRuleRiskScore] = useState(80);
  const [newRuleRecommendation, setNewRuleRecommendation] = useState('');

  // System State
  const [dbStatus, setDbStatus] = useState('Online');
  const [lastLatency, setLastLatency] = useState(null);

  const isLight = theme === 'light';

  useEffect(() => {
    let index = 0;
    const interval = setInterval(() => {
      if (index <= fullTypingText.length) {
        setTypingText(fullTypingText.slice(0, index));
        index++;
      } else {
        index = 0;
      }
    }, 80);

    const progressInterval = setInterval(() => {
      setProgress((prev) => (prev >= 99 ? 15 : prev + 7));
    }, 300);

    return () => {
      clearInterval(interval);
      clearInterval(progressInterval);
    };
  }, []);

  const fetchData = async () => {
    fetchHistory();
    fetchThreatHistory();
    fetchRules();
  };

  const fetchHistory = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/history?limit=100`);
      if (res.ok) setHistory(await res.json());
    } catch (err) {}
  };

  const fetchThreatHistory = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v2/threat-history?limit=100`);
      if (res.ok) setThreatHistory(await res.json());
    } catch (err) {}
  };

  const fetchRules = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v2/rules`);
      if (res.ok) setRules(await res.json());
    } catch (err) {}
  };

  useEffect(() => {
    fetchData();
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/health`);
        if (res.ok) {
          const data = await res.json();
          setDbStatus(data.database === 'connected' ? 'Connected (MySQL)' : 'Connected (SQLite)');
        }
      } catch (err) {
        setDbStatus('Offline');
      }
    };
    checkHealth();
  }, []);

  // Cyberbullying Analyze
  const handleAnalyze = async (e) => {
    e?.preventDefault();
    if (!inputText.trim()) return;

    setAnalyzing(true);
    const startTime = performance.now();
    try {
      const res = await fetch(`${API_BASE_URL}/predict?explain=true`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: inputText }),
      });
      setLastLatency(Math.round(performance.now() - startTime));
      if (res.ok) {
        setCurrentAnalysis(await res.json());
        fetchHistory();
      }
    } catch (err) {
      alert('API error connecting to ' + API_BASE_URL);
    } finally {
      setAnalyzing(false);
    }
  };

  // Threat Analyze
  const handleThreatAnalyze = async (e) => {
    e?.preventDefault();
    if (!threatInputText.trim()) return;

    setThreatAnalyzing(true);
    const startTime = performance.now();
    try {
      const res = await fetch(`${API_BASE_URL}/api/v2/threat-detect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: threatInputText }),
      });
      setLastLatency(Math.round(performance.now() - startTime));
      if (res.ok) {
        setCurrentThreatAnalysis(await res.json());
        fetchThreatHistory();
      } else {
        alert('Failed to analyze threat.');
      }
    } catch (err) {
      alert('Error connecting to API server at ' + API_BASE_URL);
    } finally {
      setThreatAnalyzing(false);
    }
  };

  const handleAddRule = async (e) => {
    e?.preventDefault();
    if (!newRuleName.trim() || !newRulePattern.trim()) {
      alert('Please provide a Rule Name and Pattern Condition.');
      return;
    }

    try {
      const res = await fetch(`${API_BASE_URL}/api/v2/rules`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newRuleName,
          language: newRuleLanguage,
          patternCondition: newRulePattern,
          category: newRuleCategory,
          severity: newRuleSeverity,
          riskScore: parseInt(newRuleRiskScore, 10),
          recommendation: newRuleRecommendation,
          isActive: true
        }),
      });

      if (res.ok) {
        setNewRuleName('');
        setNewRulePattern('');
        setNewRuleRecommendation('');
        fetchRules();
      }
    } catch (err) {}
  };

  const handleToggleRule = async (id, currentStatus) => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/v2/rules/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ isActive: !currentStatus }),
      });
      if (res.ok) fetchRules();
    } catch (err) {}
  };

  const scrollToDemo = () => {
    const el = document.getElementById('demo-section');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  };

  const criticalThreats = threatHistory.filter((t) => t.severity === 'CRITICAL' || t.severity === 'HIGH').length;
  const safeThreats = threatHistory.filter((t) => t.severity === 'SAFE').length;

  const langCounts = {
    English: threatHistory.filter((t) => t.language === 'English').length,
    Tanglish: threatHistory.filter((t) => t.language === 'Tanglish').length,
    Mixed: threatHistory.filter((t) => t.language.includes('Mixed')).length
  };

  const langChartData = [
    { name: 'English', count: langCounts.English, fill: isLight ? '#0284c7' : '#00E5FF' },
    { name: 'Tanglish', count: langCounts.Tanglish, fill: isLight ? '#7c3aed' : '#8b5cf6' },
    { name: 'Mixed (Code-Mixed)', count: langCounts.Mixed, fill: isLight ? '#059669' : '#00FFC6' },
  ];

  const severityChartData = [
    { name: 'Safe', value: threatHistory.filter(t => t.severity === 'SAFE').length, color: '#10b981' },
    { name: 'Low/Med', value: threatHistory.filter(t => t.severity === 'LOW' || t.severity === 'MEDIUM').length, color: '#f59e0b' },
    { name: 'High/Critical', value: threatHistory.filter(t => t.severity === 'HIGH' || t.severity === 'CRITICAL').length, color: '#ef4444' }
  ];

  // Dynamic Radar Dimensions data based on current active threat analysis
  const getRadarData = (analysis) => {
    if (!analysis) {
      return [
        { subject: 'Credential Theft', score: 20 },
        { subject: 'Urgency Demand', score: 15 },
        { subject: 'Financial Fraud', score: 30 },
        { subject: 'Phishing Pattern', score: 25 },
        { subject: 'URL Hazard', score: 10 },
        { subject: 'Code-Mixed Density', score: 40 },
      ];
    }
    const cats = analysis.classification || [];
    const score = analysis.riskScore || 0;
    return [
      { subject: 'Credential Theft', score: cats.includes('CREDENTIAL_THEFT') ? Math.max(score, 75) : 15 },
      { subject: 'Urgency Demand', score: cats.includes('URGENCY_MANIPULATION') || cats.includes('SOCIAL_ENGINEERING') ? Math.max(score - 10, 70) : 10 },
      { subject: 'Financial Fraud', score: cats.includes('FINANCIAL_FRAUD') || cats.includes('SCAM') ? Math.max(score, 80) : 20 },
      { subject: 'Phishing Pattern', score: cats.includes('PHISHING') ? Math.max(score, 85) : 15 },
      { subject: 'URL Hazard', score: analysis.urlRisk === 'CRITICAL' ? 95 : analysis.urlRisk === 'HIGH' ? 75 : analysis.urlRisk === 'MEDIUM' ? 45 : 10 },
      { subject: 'Code-Mixed Density', score: analysis.language.includes('Mixed') ? 90 : analysis.language === 'Tanglish' ? 70 : 30 },
    ];
  };

  const radarData = getRadarData(currentThreatAnalysis);

  // Risk Trend Area Chart Data
  const trendData = threatHistory.slice(0, 10).reverse().map((t, idx) => ({
    scan: `#${t.id || idx + 1}`,
    riskScore: t.riskScore,
    severity: t.severity
  }));

  // Token risk highlighter helper for detailed input insight view
  const renderHighlightedWords = (text, indicators = []) => {
    if (!text) return null;
    const words = text.split(' ');

    const isHighRiskWord = (w) => {
      const clean = (w || '').toLowerCase().replace(/[^\w]/g, '');
      if (!clean) return false;
      const riskTerms = ['otp', 'password', 'pin', 'bank', 'card', 'block', 'lock', 'urgent', 'anuppu', 'sollu', 'claim', 'refund', 'click', 'verify', 'passw0rd', 'cl1ck'];
      return riskTerms.some(t => clean.includes(t));
    };

    const isTanglishWord = (w) => {
      const clean = (w || '').toLowerCase().replace(/[^\w]/g, '');
      if (!clean) return false;
      const tanglishTerms = ['epdi', 'eppadi', 'pantaan', 'pannu', 'anuppu', 'sollu', 'iruka', 'aagum', 'bro', 'unga', 'enakku'];
      return tanglishTerms.some(t => clean.includes(t));
    };


    return (
      <div className="flex flex-wrap gap-1.5 p-3.5 rounded-xl border bg-[#030712]/40 border-slate-800 text-sm font-sans leading-relaxed">
        {words.map((w, i) => {
          const highRisk = isHighRiskWord(w);
          const tanglish = isTanglishWord(w);
          return (
            <span
              key={i}
              className={`px-2 py-0.5 rounded font-mono text-xs transition-all ${
                highRisk
                  ? 'bg-red-500/20 text-red-400 border border-red-500/40 font-bold shadow-sm animate-pulse'
                  : tanglish
                  ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40 font-semibold'
                  : isLight
                  ? 'bg-slate-200 text-slate-800'
                  : 'bg-slate-900 text-slate-300'
              }`}
            >
              {w}
            </span>
          );
        })}
      </div>
    );
  };

  return (
    <div
      data-soc-theme={isLight ? 'light' : 'dark'}
      className={`relative isolate min-h-screen font-sans flex flex-col transition-colors duration-300 ${
        isLight ? 'bg-[#f8fafc] text-slate-900' : 'bg-[#030712] text-slate-100'
      }`}
    >
      <AmbientBackground isLight={isLight} />

      {/* Hero Section */}
      <section className={`relative z-10 overflow-hidden border-b transition-colors duration-300 py-12 px-6 lg:px-16 ${
        isLight 
          ? 'bg-gradient-to-b from-slate-50/80 via-white/70 to-slate-100/80 border-slate-200' 
          : 'bg-gradient-to-b from-[#020617]/80 via-[#090d16]/75 to-[#030712]/80 border-cyan-900/30'
      }`}>
        
        <div className="max-w-[1700px] mx-auto flex items-center justify-between pb-8">
          <div className="flex items-center gap-3.5 group cursor-pointer">
            <div className="relative p-1 rounded-xl transition-all hover:scale-105">
              <CyberShieldLogo className="w-11 h-11 drop-shadow-md" />
              <div className="absolute -top-1 -right-1 w-3 h-3 bg-emerald-500 rounded-full animate-ping"></div>
            </div>
            <div>
              <span className="font-orbitron text-xl font-extrabold tracking-wider flex items-center gap-2">
                CYBERGUARD <span className={`text-xs px-2 py-0.5 rounded font-mono border ${
                  isLight ? 'bg-blue-100 text-blue-800 border-blue-200' : 'bg-cyan-950/80 text-cyan-300 border-cyan-500/40'
                }`}>AI SOC</span>
              </span>
              <p className={`text-[11px] font-mono tracking-widest uppercase ${isLight ? 'text-slate-500' : 'text-cyan-400/80'}`}>NLP Cybersecurity Threat Platform</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              onClick={() => setTheme(isLight ? 'dark' : 'light')}
              className={`flex items-center gap-2 px-3.5 py-2 rounded-xl border text-xs font-semibold shadow-sm transition-all ${
                isLight ? 'bg-white hover:bg-slate-100 text-slate-700 border-slate-300' : 'bg-slate-900 hover:bg-slate-800 text-amber-300 border-slate-700'
              }`}
            >
              {isLight ? <Moon className="w-4 h-4 text-slate-700" /> : <Sun className="w-4 h-4 text-amber-400" />}
              <span>{isLight ? 'Dark Mode' : 'Light Mode'}</span>
            </button>

            <button
              onClick={scrollToDemo}
              className={`px-5 py-2.5 rounded-xl font-orbitron text-xs font-bold shadow-md transition-all flex items-center gap-2 ${
                isLight ? 'bg-blue-600 hover:bg-blue-700 text-white' : 'bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 btn-glow-cyan'
              }`}
            >
              <Zap className="w-4 h-4 fill-current" />
              Try Live Demo
            </button>
          </div>
        </div>

        <div className="max-w-4xl mx-auto text-center space-y-6 py-6">
          <div className={`inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full font-mono text-xs tracking-wider uppercase border ${
            isLight ? 'bg-blue-50 text-blue-800 border-blue-200' : 'bg-cyan-950/80 text-cyan-300 border-cyan-500/40 box-glow-cyan'
          }`}>
            <Sparkles className={`w-4 h-4 ${isLight ? 'text-blue-600' : 'text-[#00E5FF]'} animate-spin`} style={{ animationDuration: '8s' }} />
            REAL-TIME ENGLISH + TANGLISH THREAT INTELLIGENCE
          </div>

          <div className="space-y-1">
            <p className={`text-xl sm:text-2xl font-bold font-orbitron tracking-widest ${isLight ? 'text-blue-600' : 'text-[#00E5FF]'}`}>
              USING NLP & DEEP LEARNING
            </p>
            <h1 className={`text-5xl sm:text-7xl lg:text-8xl font-black font-orbitron tracking-tight uppercase leading-none ${isLight ? 'text-slate-900' : 'text-white'}`}>
              CYBERBULLYING
            </h1>
            <h2 className={`text-3xl sm:text-4xl lg:text-5xl font-extrabold font-orbitron tracking-wider uppercase ${isLight ? 'text-slate-700' : 'text-slate-200'}`}>
              DETECTION SYSTEM
            </h2>
          </div>

          <p className={`text-sm sm:text-base max-w-2xl mx-auto font-poppins leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-300'}`}>
            Detect cyberbullying, phishing, credential theft, and financial fraud in real time across <span className={`font-semibold ${isLight ? 'text-blue-600' : 'text-[#00E5FF]'}`}>English, Tanglish, and Code-Mixed text</span>.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-4 pt-4">
            <button
              onClick={scrollToDemo}
              className={`px-8 py-4 rounded-xl font-orbitron text-sm font-extrabold flex items-center gap-3 tracking-wider uppercase shadow-xl transition-all ${
                isLight ? 'bg-blue-600 hover:bg-blue-700 text-white' : 'bg-gradient-to-r from-[#00E5FF] via-cyan-400 to-[#00FFC6] text-slate-950 btn-glow-cyan'
              }`}
            >
              <Play className="w-4 h-4 fill-current" />
              Launch Threat Engine
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>

      </section>

      {/* Main Dashboard Section */}
      <main id="demo-section" className="relative z-10 flex-1 p-6 max-w-[1700px] mx-auto w-full">

        <div className={`flex items-center justify-between pb-6 mb-6 border-b ${isLight ? 'border-slate-200' : 'border-slate-800'}`}>
          <nav className="flex gap-3">
            <button
              onClick={() => setActiveTab('threat-detector')}
              className={`px-5 py-2.5 rounded-xl font-orbitron text-xs font-bold flex items-center gap-2 transition-all ${
                activeTab === 'threat-detector'
                  ? 'bg-blue-600 text-white shadow-md'
                  : isLight ? 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-300' : 'bg-slate-900 text-slate-300 border border-slate-800'
              }`}
            >
              <Globe className="w-4 h-4" />
              English + Tanglish Threat Engine
            </button>

            <button
              onClick={() => setActiveTab('cyberbullying')}
              className={`px-5 py-2.5 rounded-xl font-orbitron text-xs font-bold flex items-center gap-2 transition-all ${
                activeTab === 'cyberbullying'
                  ? 'bg-blue-600 text-white shadow-md'
                  : isLight ? 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-300' : 'bg-slate-900 text-slate-300 border border-slate-800'
              }`}
            >
              <ShieldAlert className="w-4 h-4" />
              Cyberbullying Monitor
            </button>

            <button
              onClick={() => setActiveTab('rules-manager')}
              className={`px-5 py-2.5 rounded-xl font-orbitron text-xs font-bold flex items-center gap-2 transition-all ${
                activeTab === 'rules-manager'
                  ? 'bg-blue-600 text-white shadow-md'
                  : isLight ? 'bg-white hover:bg-slate-100 text-slate-700 border border-slate-300' : 'bg-slate-900 text-slate-300 border border-slate-800'
              }`}
            >
              <Terminal className="w-4 h-4" />
              Detection Rules Manager
            </button>
          </nav>
        </div>

        {/* TAB 1: THREAT DETECTOR */}
        {activeTab === 'threat-detector' && (
          <div className="flex flex-col gap-6">
              
              {/* Input Inspector Form */}
              <div className={`rounded-2xl p-5 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h2 className="text-sm font-semibold uppercase mb-4 flex items-center gap-2 font-orbitron">
                  <Globe className="w-4 h-4 text-blue-600 dark:text-[#00E5FF]" />
                  Real-Time Threat Inspector
                </h2>

                <form onSubmit={handleThreatAnalyze} className="space-y-4">
                  <textarea
                    rows={4}
                    value={threatInputText}
                    onChange={(e) => setThreatInputText(e.target.value)}
                    placeholder="Enter English, Tanglish, or Code-Mixed message (e.g., 'Bro urgent ah OTP send pannu, account block aagum')..."
                    className={`w-full border rounded-xl p-3.5 text-sm font-sans focus:outline-none ${
                      isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-slate-100'
                    }`}
                  />
                  <button
                    type="submit"
                    disabled={threatAnalyzing || !threatInputText.trim()}
                    className="w-full py-3.5 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 font-orbitron font-extrabold text-xs text-white uppercase shadow-md transition-all flex items-center justify-center gap-2"
                  >
                    {threatAnalyzing ? (
                      <>
                        <RefreshCw className="w-4 h-4 animate-spin" />
                        Analyzing Input...
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        Inspect Cybersecurity Threat
                      </>
                    )}
                  </button>
                </form>
              </div>

              {/* ANIMATED RADAR CHART: NLP Threat Multi-Axis Radar */}
              <div className={`rounded-2xl p-5 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h3 className="text-xs font-semibold uppercase mb-2 font-orbitron flex items-center gap-2">
                  <Crosshair className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                  NLP Threat Vectors Radar
                </h3>

                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                      <PolarGrid stroke={isLight ? '#cbd5e1' : '#334155'} />
                      <PolarAngleAxis dataKey="subject" stroke={isLight ? '#475569' : '#94a3b8'} fontSize={10} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} stroke={isLight ? '#94a3b8' : '#64748b'} fontSize={9} />
                      <Radar
                        name="Threat Score"
                        dataKey="score"
                        stroke="#00E5FF"
                        fill="#00E5FF"
                        fillOpacity={0.45}
                        isAnimationActive={true}
                        animationDuration={1200}
                        animationEasing="ease-in-out"
                      />
                      <Tooltip contentStyle={{ backgroundColor: isLight ? '#fff' : '#0f172a', fontSize: '11px', borderRadius: '8px' }} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* DETAILED INPUT INSIGHTS CARD */}
              {currentThreatAnalysis && (
                <div className={`rounded-2xl p-5 border space-y-4 font-mono transition-all animate-fadeIn ${
                  isLight ? 'bg-white border-slate-200 shadow-md' : 'bg-slate-900/90 border-slate-800 box-glow-cyan'
                }`}>
                  <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
                    <h3 className="text-xs font-bold uppercase font-orbitron flex items-center gap-2 text-blue-600 dark:text-[#00E5FF]">
                      <Eye className="w-4 h-4" />
                      Detailed Input Insight Analysis
                    </h3>
                    <span className={`px-3 py-1 rounded-full text-xs font-bold border ${
                      currentThreatAnalysis.severity === 'CRITICAL' || currentThreatAnalysis.severity === 'HIGH'
                        ? 'bg-red-100 text-red-700 border-red-200 dark:bg-red-500/20 dark:text-red-400'
                        : 'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-500/20 dark:text-emerald-400'
                    }`}>
                      {currentThreatAnalysis.severity} (Score: {currentThreatAnalysis.riskScore}/100)
                    </span>
                  </div>

                  {/* Token Risk Heatmap */}
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-1.5 uppercase">Word Risk Token Heatmap:</p>
                    {renderHighlightedWords(currentThreatAnalysis.originalText, currentThreatAnalysis.detectedIndicators)}
                  </div>

                  {/* Normalized & Language Insight */}
                  <div className="grid grid-cols-2 gap-3 text-xs pt-1">
                    <div className="p-2.5 rounded-lg border bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase">LANGUAGE DETECTED:</p>
                      <p className="font-bold text-blue-600 dark:text-[#00E5FF] mt-0.5">{currentThreatAnalysis.language}</p>
                    </div>
                    <div className="p-2.5 rounded-lg border bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800">
                      <p className="text-[10px] text-slate-400 uppercase">URL HAZARD LEVEL:</p>
                      <p className="font-bold text-emerald-600 dark:text-[#00FFC6] mt-0.5">{currentThreatAnalysis.urlRisk}</p>
                    </div>
                  </div>

                  {/* Triggered Indicators & Rules */}
                  {currentThreatAnalysis.detectedIndicators.length > 0 && (
                    <div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-1 uppercase">Detected Security Indicators:</p>
                      <ul className="list-disc list-inside text-xs space-y-1 text-red-600 dark:text-red-400 font-sans">
                        {currentThreatAnalysis.detectedIndicators.map((ind, idx) => (
                          <li key={idx}>{ind}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Custom Response Recommendation */}
                  <div className="p-3 rounded-xl bg-blue-50 border border-blue-200 text-xs text-blue-800 dark:bg-blue-950/50 dark:border-blue-800 dark:text-blue-300 font-sans leading-relaxed">
                    💡 <strong>Analyst Action Advice:</strong> {currentThreatAnalysis.recommendation}
                  </div>
                </div>
              )}

              {/* ANIMATED BAR & PIE CHARTS */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <div className={`rounded-2xl p-4 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                  <h3 className="text-xs font-semibold uppercase mb-2 font-orbitron">Language Distribution</h3>
                  <div className="h-40 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={langChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke={isLight ? '#e2e8f0' : '#1e293b'} />
                        <XAxis dataKey="name" stroke={isLight ? '#64748b' : '#94a3b8'} fontSize={10} />
                        <YAxis stroke={isLight ? '#64748b' : '#94a3b8'} fontSize={10} />
                        <Tooltip contentStyle={{ backgroundColor: isLight ? '#fff' : '#0f172a', fontSize: '11px' }} />
                        <Bar
                          dataKey="count"
                          fill={isLight ? '#0284c7' : '#00E5FF'}
                          radius={[4, 4, 0, 0]}
                          isAnimationActive={true}
                          animationDuration={1500}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className={`rounded-2xl p-4 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                  <h3 className="text-xs font-semibold uppercase mb-2 font-orbitron">Severity Breakdown</h3>
                  <div className="h-40 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={severityChartData}
                          cx="50%"
                          cy="50%"
                          innerRadius={35}
                          outerRadius={55}
                          dataKey="value"
                          isAnimationActive={true}
                          animationDuration={1500}
                        >
                          {severityChartData.map((e, i) => <Cell key={i} fill={e.color} />)}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: isLight ? '#fff' : '#0f172a', fontSize: '11px' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* ANIMATED AREA CHART: Risk Score History Trend */}
              {trendData.length > 0 && (
                <div className={`rounded-2xl p-4 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                  <h3 className="text-xs font-semibold uppercase mb-2 font-orbitron flex items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-emerald-500" />
                    Threat Risk Trend (Recent Scans)
                  </h3>
                  <div className="h-36 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={trendData}>
                        <defs>
                          <linearGradient id="riskGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#ef4444" stopOpacity={0.8}/>
                            <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke={isLight ? '#e2e8f0' : '#1e293b'} />
                        <XAxis dataKey="scan" stroke={isLight ? '#64748b' : '#94a3b8'} fontSize={10} />
                        <YAxis domain={[0, 100]} stroke={isLight ? '#64748b' : '#94a3b8'} fontSize={10} />
                        <Tooltip contentStyle={{ backgroundColor: isLight ? '#fff' : '#0f172a', fontSize: '11px' }} />
                        <Area
                          type="monotone"
                          dataKey="riskScore"
                          stroke="#ef4444"
                          fillOpacity={1}
                          fill="url(#riskGrad)"
                          isAnimationActive={true}
                          animationDuration={1500}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              {/* Real-time Threat Stream */}
              <div className={`rounded-2xl p-5 border flex-1 ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h3 className="text-sm font-semibold uppercase mb-4 flex items-center gap-2 font-orbitron">
                  <Activity className="w-4 h-4 text-blue-600 dark:text-[#00E5FF]" />
                  Real-Time Cybersecurity Threat Stream
                </h3>

                <div className="space-y-3 overflow-y-auto max-h-[350px]">
                  {threatHistory.map((item) => (
                    <div
                      key={item.id}
                      onClick={() => setCurrentThreatAnalysis(item)}
                      className={`p-4 rounded-xl border cursor-pointer transition-all hover:scale-[1.01] ${
                        item.severity === 'CRITICAL' || item.severity === 'HIGH'
                          ? isLight ? 'bg-red-50 border-red-200' : 'bg-red-950/20 border-red-900/40'
                          : isLight ? 'bg-slate-50 border-slate-200' : 'bg-slate-900/60 border-slate-800'
                      }`}
                    >
                      <div className="flex justify-between items-start">
                        <div>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold border mr-2 ${
                            item.severity === 'CRITICAL' || item.severity === 'HIGH'
                              ? 'bg-red-100 text-red-700 border-red-200'
                              : 'bg-emerald-100 text-emerald-700 border-emerald-200'
                          }`}>
                            {item.severity} ({item.riskScore})
                          </span>
                          <span className="text-xs font-mono text-blue-600">{item.language}</span>
                          <p className="text-sm font-medium mt-1">"{item.originalText}"</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

          </div>
        )}

        {/* TAB 2: CYBERBULLYING MONITOR */}
        {activeTab === 'cyberbullying' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 space-y-6">
              <div className={`rounded-2xl p-5 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h2 className="text-sm font-semibold uppercase mb-4 font-orbitron">Cyberbullying Inspector (4-Class Severity)</h2>
                <form onSubmit={handleAnalyze} className="space-y-4">
                  <textarea
                    rows={4}
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    placeholder="Enter text message to analyze..."
                    className={`w-full border rounded-xl p-3.5 text-sm ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-slate-100'}`}
                  />
                  <button type="submit" disabled={analyzing} className="w-full py-3 bg-blue-600 text-white rounded-xl font-orbitron font-bold text-xs uppercase">
                    {analyzing ? 'Analyzing...' : 'Analyze Cyberbullying'}
                  </button>
                </form>
              </div>

              {currentAnalysis && (
                <div className={`rounded-2xl p-5 border space-y-3 ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono uppercase text-slate-400">Severity Prediction</span>
                    <span className={`px-2.5 py-0.5 rounded text-xs font-bold border ${
                      currentAnalysis.severity === 'High'
                        ? 'bg-red-500/20 text-red-400 border-red-500/40'
                        : currentAnalysis.severity === 'Medium'
                        ? 'bg-amber-500/20 text-amber-400 border-amber-500/40'
                        : currentAnalysis.severity === 'Low'
                        ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/40'
                        : 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40'
                    }`}>
                      {currentAnalysis.severity || (currentAnalysis.is_bullying ? 'Bullying' : 'None')}
                    </span>
                  </div>
                  <div className="flex justify-between text-xs font-mono">
                    <span>Risk Score: {currentAnalysis.risk_score ?? 0}/100</span>
                    <span>Conf: {(currentAnalysis.confidence * 100).toFixed(1)}%</span>
                  </div>
                  {currentAnalysis.explanation_html && (
                    <div className="pt-2" dangerouslySetInnerHTML={{ __html: currentAnalysis.explanation_html }} />
                  )}
                </div>
              )}
            </div>

            <div className="lg:col-span-7">
              <div className={`rounded-2xl p-5 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h3 className="text-sm font-semibold uppercase mb-4 font-orbitron">Cyberbullying Feed</h3>
                <div className="space-y-3 max-h-[500px] overflow-y-auto">
                  {history.map((record) => {
                    const sev = record.severity || (record.is_bullying ? 'Bullying' : 'None');
                    return (
                      <div key={record.id} className={`p-4 rounded-xl border ${isLight ? 'bg-slate-50 border-slate-200' : 'bg-slate-900 border-slate-800'}`}>
                        <p className="text-sm">"{record.input_text}"</p>
                        <div className="flex justify-between text-xs mt-2 font-mono">
                          <span>Severity: {sev} {record.risk_score !== undefined && record.risk_score !== null ? `(${record.risk_score})` : ''}</span>
                          <span>Conf: {(record.confidence * 100).toFixed(1)}%</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: DYNAMIC RULE MANAGER */}
        {activeTab === 'rules-manager' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            
            <div className="lg:col-span-5">
              <div className={`rounded-2xl p-5 border space-y-4 ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h2 className="text-sm font-semibold uppercase font-orbitron flex items-center gap-2">
                  <PlusCircle className="w-4 h-4 text-emerald-600" />
                  Add Dynamic Threat Detection Rule
                </h2>

                <form onSubmit={handleAddRule} className="space-y-3.5">
                  <div>
                    <label className="text-[11px] font-mono font-semibold block mb-1">RULE NAME:</label>
                    <input
                      type="text"
                      value={newRuleName}
                      onChange={(e) => setNewRuleName(e.target.value)}
                      placeholder="e.g. Tanglish UPI Refund Fraud"
                      className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-[11px] font-mono font-semibold block mb-1">TARGET LANGUAGE:</label>
                      <select
                        value={newRuleLanguage}
                        onChange={(e) => setNewRuleLanguage(e.target.value)}
                        className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                      >
                        <option value="All">All Languages</option>
                        <option value="English">English Only</option>
                        <option value="Tanglish">Tanglish Only</option>
                        <option value="Mixed (English+Tanglish)">Code-Mixed Only</option>
                      </select>
                    </div>

                    <div>
                      <label className="text-[11px] font-mono font-semibold block mb-1">THREAT CATEGORY:</label>
                      <select
                        value={newRuleCategory}
                        onChange={(e) => setNewRuleCategory(e.target.value)}
                        className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                      >
                        <option value="CREDENTIAL_THEFT">CREDENTIAL_THEFT</option>
                        <option value="PHISHING">PHISHING</option>
                        <option value="FINANCIAL_FRAUD">FINANCIAL_FRAUD</option>
                        <option value="MALICIOUS_LINK">MALICIOUS_LINK</option>
                        <option value="MALWARE">MALWARE</option>
                        <option value="SOCIAL_ENGINEERING">SOCIAL_ENGINEERING</option>
                        <option value="URGENCY_MANIPULATION">URGENCY_MANIPULATION</option>
                        <option value="SCAM">SCAM</option>
                      </select>
                    </div>
                  </div>

                  <div>
                    <label className="text-[11px] font-mono font-semibold block mb-1">PATTERN CONDITION:</label>
                    <input
                      type="text"
                      value={newRulePattern}
                      onChange={(e) => setNewRulePattern(e.target.value)}
                      placeholder="e.g. UPI + (refund/anuppu/cashback)"
                      className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                    />
                    <p className="text-[10px] text-slate-400 mt-1">Combine keywords with '+' and OR options inside parentheses `(a/b)`.</p>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-[11px] font-mono font-semibold block mb-1">SEVERITY:</label>
                      <select
                        value={newRuleSeverity}
                        onChange={(e) => setNewRuleSeverity(e.target.value)}
                        className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                      >
                        <option value="CRITICAL">CRITICAL</option>
                        <option value="HIGH">HIGH</option>
                        <option value="MEDIUM">MEDIUM</option>
                        <option value="LOW">LOW</option>
                      </select>
                    </div>

                    <div>
                      <label className="text-[11px] font-mono font-semibold block mb-1">RISK POINTS (0-100):</label>
                      <input
                        type="number"
                        min="10"
                        max="100"
                        value={newRuleRiskScore}
                        onChange={(e) => setNewRuleRiskScore(e.target.value)}
                        className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                      />
                    </div>
                  </div>

                  <div>
                    <label className="text-[11px] font-mono font-semibold block mb-1">CUSTOM ANALYST RECOMMENDATION:</label>
                    <input
                      type="text"
                      value={newRuleRecommendation}
                      onChange={(e) => setNewRuleRecommendation(e.target.value)}
                      placeholder="e.g. Do NOT transfer money or share your UPI PIN."
                      className={`w-full border rounded-lg p-2.5 text-xs font-sans ${isLight ? 'bg-slate-50 border-slate-300 text-slate-900' : 'bg-[#030712] border-slate-800 text-white'}`}
                    />
                  </div>

                  <button type="submit" className="w-full py-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-orbitron font-bold uppercase shadow-sm transition-all">
                    Create & Activate Rule Live
                  </button>
                </form>
              </div>
            </div>

            <div className="lg:col-span-7">
              <div className={`rounded-2xl p-5 border ${isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'}`}>
                <h3 className="text-sm font-semibold uppercase mb-4 font-orbitron flex items-center gap-2">
                  <Terminal className="w-4 h-4 text-blue-600" />
                  Active Database Detection Rules (Live Evaluation)
                </h3>

                <div className="space-y-3 max-h-[600px] overflow-y-auto">
                  {rules.map((rule) => (
                    <div key={rule.id} className={`p-4 rounded-xl border flex justify-between items-start ${isLight ? 'bg-slate-50 border-slate-200' : 'bg-slate-900 border-slate-800'}`}>
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-bold text-xs">{rule.name}</span>
                          <span className="px-2 py-0.5 rounded text-[10px] bg-blue-100 text-blue-800 border border-blue-200">{rule.language}</span>
                          <span className="px-2 py-0.5 rounded text-[10px] bg-red-100 text-red-800 border border-red-200">{rule.severity} ({rule.riskScore} pts)</span>
                        </div>
                        <p className="text-xs font-mono text-slate-500">Pattern: <code className="bg-slate-200 dark:bg-slate-950 p-0.5 rounded text-blue-700 dark:text-cyan-300">{rule.patternCondition}</code></p>
                        {rule.recommendation && (
                          <p className="text-[11px] text-emerald-700 dark:text-emerald-400 mt-1">💡 Rec: {rule.recommendation}</p>
                        )}
                      </div>

                      <button onClick={() => handleToggleRule(rule.id, rule.isActive)} className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                        rule.isActive ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' : 'bg-slate-200 text-slate-600'
                      }`}>
                        {rule.isActive ? 'ACTIVE' : 'INACTIVE'}
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>

          </div>
        )}

      </main>

    </div>
  );
}
