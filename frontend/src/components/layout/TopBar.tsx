'use client';

import React, { useState, useEffect, useRef } from "react";
import { Search, Bell, Activity, LogOut, CheckCircle2, ShieldCheck, Cpu } from "lucide-react";
import { useRouter } from "next/navigation";
import { getCurrentUser } from "@/lib/api";

export function TopBar() {
  const router = useRouter();
  const searchInputRef = useRef<HTMLInputElement>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [userInitials, setUserInitials] = useState("AI");
  const [userName, setUserName] = useState("User");
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    getCurrentUser().then((user) => {
      if (user) {
        if (user.name) {
          setUserName(user.name);
          const parts = user.name.trim().split(/\s+/);
          if (parts.length >= 2) {
            setUserInitials((parts[0][0] + parts[1][0]).toUpperCase());
          } else {
            setUserInitials(user.name.slice(0, 2).toUpperCase());
          }
        } else if (user.email) {
          setUserName(user.email.split('@')[0]);
          setUserInitials(user.email.slice(0, 2).toUpperCase());
        }
      }
    });

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === '/' && document.activeElement !== searchInputRef.current && (document.activeElement?.tagName !== 'INPUT' && document.activeElement?.tagName !== 'TEXTAREA')) {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleLogout = () => {
    document.cookie = "token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax";
    localStorage.removeItem('token');
    window.location.href = '/login';
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/dashboard?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  return (
    <header className="h-16 flex-shrink-0 bg-[#0b151f]/65 backdrop-blur-[20px] border-b border-cyan-500/15 flex items-center justify-between px-6 z-20 sticky top-0 shadow-lg">
      
      {/* Search Command Bar */}
      <form onSubmit={handleSearchSubmit} className="flex-1 max-w-xl">
        <div className="relative group">
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
            <Search className="h-4 w-4 text-slate-400 group-focus-within:text-cyan-400 transition-colors" />
          </div>
          <input
            ref={searchInputRef}
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="block w-full pl-10 pr-4 py-2 border border-slate-700/60 rounded-xl leading-5 bg-[#0d1824]/60 backdrop-blur-[20px] text-white placeholder-slate-400 focus:outline-none focus:border-cyan-400/80 focus:ring-1 focus:ring-cyan-400/80 shadow-inner text-sm transition-all duration-300"
            placeholder="Search knowledge, documents, or insights... (Press /)"
          />
        </div>
      </form>

      {/* Right Actions */}
      <div className="ml-6 flex items-center gap-4 relative">
        {/* System Status Pill */}
        <div className="hidden sm:flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-emerald-500/40 bg-emerald-500/10 text-emerald-400 text-xs font-mono font-medium animate-heartbeat">
          <Activity className="w-3.5 h-3.5 text-emerald-400" />
          <span>System Nominal</span>
        </div>

        {/* Bell Icon & Notifications Panel */}
        <div className="relative">
          <button 
            type="button"
            onClick={() => setShowNotifications(!showNotifications)}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800/50 transition-colors relative group"
            title="System Notifications"
          >
            <Bell className="w-5 h-5 group-hover:text-cyan-300 transition-colors" />
            <span className="absolute top-1.5 right-1.5 block h-2 w-2 rounded-full bg-cyan-400 ring-2 ring-[#0b151f] shadow-[0_0_8px_rgba(0,229,255,1)]" />
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-3 w-80 rounded-2xl bg-[#0b151f]/95 border border-cyan-500/30 backdrop-blur-xl p-4 shadow-2xl z-50 text-xs text-white">
              <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-3">
                <span className="font-mono font-bold text-cyan-400 uppercase tracking-widest text-[11px]">System Activity Log</span>
                <span className="text-[10px] text-slate-400">Live</span>
              </div>
              <div className="space-y-2.5">
                <div className="flex items-start gap-2.5 p-2 rounded-xl bg-slate-900/60 border border-slate-800">
                  <Cpu className="w-4 h-4 text-cyan-400 mt-0.5 shrink-0" />
                  <div>
                    <div className="font-semibold text-white">Neural Engine Active</div>
                    <div className="text-slate-400 text-[11px]">Google Gemini / Hybrid RAG pipeline active</div>
                  </div>
                </div>
                <div className="flex items-start gap-2.5 p-2 rounded-xl bg-slate-900/60 border border-slate-800">
                  <ShieldCheck className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                  <div>
                    <div className="font-semibold text-white">Vector Vault Secured</div>
                    <div className="text-slate-400 text-[11px]">Document embeddings isolated</div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Profile Avatar */}
        <div 
          className="w-8 h-8 rounded-full border border-cyan-400/40 overflow-hidden bg-gradient-to-tr from-cyan-500/20 to-purple-500/20 flex items-center justify-center text-xs font-bold text-cyan-300 shadow-[0_0_12px_rgba(0,229,255,0.25)]"
          title={`Signed in as ${userName}`}
        >
          {userInitials}
        </div>

        {/* Logout button */}
        <button 
          onClick={handleLogout}
          className="p-2 rounded-xl text-slate-400 hover:text-red-400 hover:bg-slate-800/50 transition-colors relative"
          title="Logout"
        >
          <LogOut className="w-5 h-5" />
        </button>
      </div>
    </header>
  );
}
