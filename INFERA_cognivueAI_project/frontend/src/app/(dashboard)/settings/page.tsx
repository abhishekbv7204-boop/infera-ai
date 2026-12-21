'use client';

import React, { useState, useEffect } from "react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { 
  Settings, 
  Cpu, 
  HardDrive, 
  Shield, 
  RotateCcw, 
  Check, 
  CheckCircle2, 
  Sparkles, 
  Key, 
  Server
} from "lucide-react";
import { getOllamaStatus, configureGemini } from "@/lib/api";

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<'models' | 'knowledge' | 'security'>('models');
  const [providerInfo, setProviderInfo] = useState<{
    online: boolean;
    provider: string;
    active_model: string;
    available_models: string[];
    api_key_configured: boolean;
  }>({
    online: false,
    provider: "gemini",
    active_model: "gemini-1.5-flash",
    available_models: ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"],
    api_key_configured: false
  });

  const [geminiApiKey, setGeminiApiKey] = useState<string>("");
  const [showKey, setShowKey] = useState<boolean>(false);
  const [selectedEngine, setSelectedEngine] = useState<string>("gemini-1.5-flash");
  const [temperature, setTemperature] = useState<number>(20);
  const [autoIndexing, setAutoIndexing] = useState<boolean>(true);
  const [cacheCleared, setCacheCleared] = useState<boolean>(false);
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);

  useEffect(() => {
    // Load from local storage
    const savedEngine = localStorage.getItem('infera_engine');
    const savedTemp = localStorage.getItem('infera_temperature');
    const savedAuto = localStorage.getItem('infera_auto_index');
    const savedKey = localStorage.getItem('infera_gemini_key');

    if (savedEngine) setSelectedEngine(savedEngine);
    if (savedTemp) setTemperature(Number(savedTemp));
    if (savedAuto !== null) setAutoIndexing(savedAuto === 'true');
    if (savedKey) setGeminiApiKey(savedKey);

    getOllamaStatus().then((st) => {
      setProviderInfo({
        online: st.online || false,
        provider: st.provider || "gemini",
        active_model: st.active_model || "gemini-1.5-flash",
        available_models: st.available_models && st.available_models.length > 0 ? st.available_models : ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"],
        api_key_configured: st.api_key_configured || false
      });
    });
  }, []);

  const handleSaveSettings = async () => {
    localStorage.setItem('infera_engine', selectedEngine);
    localStorage.setItem('infera_temperature', String(temperature));
    localStorage.setItem('infera_auto_index', String(autoIndexing));
    if (geminiApiKey) {
      localStorage.setItem('infera_gemini_key', geminiApiKey);
      try {
        await configureGemini(geminiApiKey, selectedEngine);
      } catch (e) {
        console.error("configureGemini failed:", e);
      }
    }
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2500);
  };

  const handleClearCache = () => {
    sessionStorage.clear();
    setCacheCleared(true);
    setTimeout(() => setCacheCleared(false), 2500);
  };

  return (
    <div className="h-full flex flex-col gap-6 max-w-5xl mx-auto w-full">
      <header className="shrink-0 mb-2">
        <div className="text-micro text-cyan-400 mb-1 flex items-center gap-2 font-mono tracking-widest font-semibold uppercase">
          <Settings className="w-3.5 h-3.5 text-cyan-400" /> SYSTEM PREFERENCES
        </div>
        <h1 className="text-3xl font-extrabold text-white tracking-tight">Settings</h1>
      </header>

      {savedSuccess && (
        <div className="p-3.5 bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 rounded-xl text-xs font-mono flex items-center gap-2 shadow-lg">
          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          <span>System configuration parameters saved and active across workspace.</span>
        </div>
      )}

      {cacheCleared && (
        <div className="p-3.5 bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 rounded-xl text-xs font-mono flex items-center gap-2 shadow-lg">
          <CheckCircle2 className="w-4 h-4 text-cyan-400" />
          <span>Local semantic vector cache cleared successfully.</span>
        </div>
      )}

      <div className="flex-1 flex flex-col md:flex-row gap-8">
        
        {/* Settings Navigation Sidebar */}
        <aside className="w-full md:w-60 shrink-0">
          <nav className="space-y-1.5">
            <button
              onClick={() => setActiveTab('models')}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-mono font-bold uppercase tracking-wider transition-all ${
                activeTab === 'models'
                  ? 'text-cyan-300 bg-cyan-500/20 border border-cyan-400/40 shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/40'
              }`}
            >
              <Cpu className="w-4 h-4 text-cyan-400" /> AI Models & Engine
            </button>
            <button
              onClick={() => setActiveTab('knowledge')}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-mono font-bold uppercase tracking-wider transition-all ${
                activeTab === 'knowledge'
                  ? 'text-cyan-300 bg-cyan-500/20 border border-cyan-400/40 shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/40'
              }`}
            >
              <HardDrive className="w-4 h-4 text-blue-400" /> Vector Database
            </button>
            <button
              onClick={() => setActiveTab('security')}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-mono font-bold uppercase tracking-wider transition-all ${
                activeTab === 'security'
                  ? 'text-cyan-300 bg-cyan-500/20 border border-cyan-400/40 shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/40'
              }`}
            >
              <Shield className="w-4 h-4 text-purple-400" /> Security & Keys
            </button>
          </nav>
        </aside>

        {/* Settings Content Area */}
        <div className="flex-1 space-y-6">
          <GlassPanel className="p-0 overflow-hidden bg-[#0d1824]/75 backdrop-blur-[20px] border border-cyan-500/20 rounded-2xl shadow-xl">
            
            {/* TAB 1: AI MODELS CONFIG */}
            {activeTab === 'models' && (
              <div className="p-6 space-y-6">
                <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                  <div className="flex items-center gap-2.5">
                    <Sparkles className="w-5 h-5 text-cyan-400" />
                    <div>
                      <h2 className="text-base font-bold text-white font-sans">Google Gemini AI Engine</h2>
                      <p className="text-xs text-slate-400">High-speed multimodal intelligence, semantic retrieval, and schema extraction</p>
                    </div>
                  </div>
                  <span className={`text-[10px] font-mono px-2.5 py-1 rounded-full border font-bold ${
                    providerInfo.online || providerInfo.api_key_configured 
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' 
                      : 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300'
                  }`}>
                    {providerInfo.online || providerInfo.api_key_configured ? '✨ GEMINI LIVE' : '✨ READY (SIMULATED / LIVE)'}
                  </span>
                </div>

                <div className="space-y-5">
                  {/* Google Gemini API Key Input Card */}
                  <div className="p-4 bg-[#080d19]/80 border border-cyan-500/20 rounded-xl space-y-2.5">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-mono uppercase tracking-wider text-cyan-300 font-bold flex items-center gap-2">
                        <Key className="w-3.5 h-3.5 text-cyan-400" /> Google Gemini API Key
                      </label>
                      <a 
                        href="https://aistudio.google.com/app/apikey" 
                        target="_blank" 
                        rel="noreferrer"
                        className="text-[11px] font-mono text-cyan-400 hover:text-cyan-300 underline flex items-center gap-1"
                      >
                        Get Free Key at Google AI Studio ↗
                      </a>
                    </div>
                    <div className="relative">
                      <input
                        type={showKey ? "text" : "password"}
                        value={geminiApiKey}
                        onChange={(e) => setGeminiApiKey(e.target.value)}
                        placeholder="Paste your Gemini API key (optional — free tier supported)"
                        className="w-full bg-[#040810] border border-slate-700/80 rounded-lg px-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 font-mono pr-20"
                      />
                      <button
                        type="button"
                        onClick={() => setShowKey(!showKey)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] font-mono text-slate-400 hover:text-slate-200 px-2 py-0.5 rounded bg-slate-800"
                      >
                        {showKey ? "HIDE" : "SHOW"}
                      </button>
                    </div>
                    <p className="text-[11px] text-slate-400 leading-relaxed">
                      Zero local installation needed (no Ollama required). The platform runs with smart context synthesis by default, and automatically executes real multimodal reasoning when your Gemini key is entered.
                    </p>
                  </div>

                  {/* Active Inference Provider / Architecture */}
                  <div>
                    <label className="block text-xs font-mono uppercase tracking-wider text-slate-300 mb-2 font-bold">
                      Active Model Architecture
                    </label>
                    <div className="relative">
                      <select 
                        value={selectedEngine}
                        onChange={(e) => setSelectedEngine(e.target.value)}
                        className="w-full bg-[#080d19] border border-slate-700/80 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400 appearance-none font-mono cursor-pointer"
                      >
                        <option value="gemini-1.5-flash">✨ Google Gemini 1.5 Flash (Ultra-Fast & Free Tier Recommended)</option>
                        <option value="gemini-1.5-pro">💎 Google Gemini 1.5 Pro (Deep Multimodal Reasoning)</option>
                        <option value="gemini-2.0-flash">⚡ Google Gemini 2.0 Flash (Next-Gen High Performance)</option>
                        <option value="ollama-llama3.2">🦙 Ollama Local (Optional offline fallback if installed)</option>
                      </select>
                      <div className="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-cyan-400 text-xs">
                        ▼
                      </div>
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between mb-2">
                      <label className="block text-xs font-mono uppercase tracking-wider text-slate-300 font-bold">
                        Reasoning Temperature
                      </label>
                      <span className="text-xs font-mono text-cyan-400 font-bold">{(temperature / 100).toFixed(2)}</span>
                    </div>
                    <input 
                      type="range" 
                      min="0" 
                      max="100" 
                      value={temperature} 
                      onChange={(e) => setTemperature(Number(e.target.value))}
                      className="w-full h-2 bg-slate-950 rounded-lg appearance-none cursor-pointer accent-cyan-400" 
                    />
                    <div className="flex justify-between text-[11px] font-mono text-slate-500 mt-1.5">
                      <span>0.0 (Strict Factual / Extraction)</span>
                      <span>1.0 (Generative / Creative)</span>
                    </div>
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-800 flex justify-end">
                  <button
                    type="button"
                    onClick={handleSaveSettings}
                    className="px-5 py-2.5 bg-gradient-to-r from-cyan-400 to-blue-500 hover:from-cyan-300 hover:to-blue-400 text-slate-950 font-bold text-xs uppercase tracking-wider rounded-xl shadow-lg shadow-cyan-500/20 transition-all flex items-center gap-2"
                  >
                    <Check className="w-3.5 h-3.5" /> Save Preferences
                  </button>
                </div>
              </div>
            )}

            {/* TAB 2: VECTOR DATABASE CONFIG */}
            {activeTab === 'knowledge' && (
              <div className="p-6 space-y-6">
                <div className="flex items-center gap-2.5 border-b border-slate-800 pb-4">
                  <HardDrive className="w-5 h-5 text-blue-400" />
                  <div>
                    <h2 className="text-base font-bold text-white font-sans">Vector Knowledge Base Settings</h2>
                    <p className="text-xs text-slate-400">Manage vector embeddings, chunk storage, and cache</p>
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="flex items-start justify-between py-3 border-b border-slate-800/60">
                    <div>
                      <div className="text-white text-sm font-semibold mb-1">Automatic Document Indexing</div>
                      <div className="text-xs text-slate-400">Automatically generate semantic embeddings and knowledge entities upon upload.</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setAutoIndexing(!autoIndexing)}
                      className={`w-11 h-6 rounded-full relative transition-colors cursor-pointer ${
                        autoIndexing ? 'bg-cyan-500 shadow-[0_0_10px_rgba(0,229,255,0.5)]' : 'bg-slate-800'
                      }`}
                    >
                      <div className={`absolute top-1 w-4 h-4 rounded-full bg-slate-950 transition-all ${
                        autoIndexing ? 'right-1' : 'left-1'
                      }`} />
                    </button>
                  </div>

                  <div className="flex items-start justify-between py-3">
                    <div>
                      <div className="text-white text-sm font-semibold mb-1">Clear Semantic Cache</div>
                      <div className="text-xs text-slate-400">Purge local browser cache and force a live re-sync from the vector database.</div>
                    </div>
                    <button
                      type="button"
                      onClick={handleClearCache}
                      className="flex items-center gap-1.5 text-xs font-mono font-bold bg-slate-900 hover:bg-rose-500/10 text-slate-300 hover:text-rose-400 border border-slate-800 hover:border-rose-500/40 px-3 py-2 rounded-xl transition-all"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Clear Cache
                    </button>
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-800 flex justify-end">
                  <button
                    type="button"
                    onClick={handleSaveSettings}
                    className="px-5 py-2.5 bg-gradient-to-r from-cyan-400 to-blue-500 text-slate-950 font-bold text-xs uppercase tracking-wider rounded-xl shadow-lg shadow-cyan-500/20 transition-all"
                  >
                    Save Preferences
                  </button>
                </div>
              </div>
            )}

            {/* TAB 3: SECURITY & KEYS */}
            {activeTab === 'security' && (
              <div className="p-6 space-y-6">
                <div className="flex items-center gap-2.5 border-b border-slate-800 pb-4">
                  <Shield className="w-5 h-5 text-purple-400" />
                  <div>
                    <h2 className="text-base font-bold text-white font-sans">Security & API Credentials</h2>
                    <p className="text-xs text-slate-400">Local privacy boundaries and cloud provider keys</p>
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="p-4 bg-slate-900/80 border border-slate-800 rounded-xl space-y-2 text-xs">
                    <div className="flex items-center gap-2 text-cyan-400 font-mono font-bold uppercase">
                      <Server className="w-4 h-4" /> Local Isolation Boundary
                    </div>
                    <p className="text-slate-300 font-sans leading-relaxed">
                      All document parsing, PyMuPDF rendering, text chunking, and Ollama reasoning execute locally. Sensitive documents are never transmitted to external APIs unless Google Gemini mode is selected.
                    </p>
                  </div>

                  <div>
                    <label className="block text-xs font-mono uppercase tracking-wider text-slate-300 mb-1.5 font-bold">
                      Ollama Endpoint URL
                    </label>
                    <input
                      type="text"
                      readOnly
                      value="http://localhost:11434"
                      className="w-full bg-[#080d19] border border-slate-800 rounded-xl px-3.5 py-2 text-xs font-mono text-cyan-300 focus:outline-none"
                    />
                  </div>
                </div>
              </div>
            )}

          </GlassPanel>
        </div>
        
      </div>
    </div>
  );
}
