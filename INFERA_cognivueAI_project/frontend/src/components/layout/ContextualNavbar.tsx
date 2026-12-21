'use client';

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { 
  Sparkles, 
  FileText, 
  GraduationCap, 
  Settings, 
  LogOut, 
  ChevronDown, 
  Layers, 
  BookOpen, 
  TableProperties, 
  Network, 
  Video, 
  Compass, 
  UserCheck, 
  FileSpreadsheet, 
  Palette, 
  Search,
  Activity,
  Cpu,
  BrainCircuit,
  ShieldCheck,
  X,
  ArrowRight,
  Menu
} from "lucide-react";
import { getCurrentUser } from "@/lib/api";

export function ContextualNavbar() {
  const pathname = usePathname();
  const router = useRouter();
  
  const [userInitials, setUserInitials] = useState("AI");
  const [userName, setUserName] = useState("User");
  const [userEmail, setUserEmail] = useState("");
  const [isMasteryOpen, setIsMasteryOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const [isUserMenuOpen, setIsUserMenuOpen] = useState(false);

  useEffect(() => {
    getCurrentUser().then((user) => {
      if (user) {
        if (user.name) {
          setUserName(user.name);
          const parts = user.name.trim().split(/\s+/);
          setUserInitials(parts.length >= 2 ? (parts[0][0] + parts[1][0]).toUpperCase() : user.name.slice(0, 2).toUpperCase());
        } else if (user.email) {
          const emailName = user.email.split('@')[0];
          setUserName(emailName);
          setUserInitials(emailName.slice(0, 2).toUpperCase());
        }
        if (user.email) setUserEmail(user.email);
      }
    }).catch(() => {});
  }, []);

  const handleLogout = () => {
    document.cookie = "token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax";
    localStorage.removeItem('token');
    window.location.href = '/login';
  };

  const MASTERY_CATEGORIES = [
    {
      title: "Reasoning & Extraction",
      items: [
        { name: "Conversational RAG", href: "/chat", icon: Sparkles, desc: "Multi-turn grounded Q&A with citations" },
        { name: "Knowledge Graph", href: "/knowledge", icon: Network, desc: "Topological entity & triple networks" },
        { name: "Compare Documents", href: "/compare", icon: BookOpen, desc: "Cross-document discrepancy matrix" },
        { name: "Structured Extraction", href: "/extract", icon: TableProperties, desc: "JSON schema-guided parsing" },
      ]
    },
    {
      title: "Academic & Mastery",
      items: [
        { name: "Oral Viva Simulator", href: "/viva", icon: UserCheck, desc: "External examiner oral defense" },
        { name: "Exam Cheatsheet", href: "/cheatsheet", icon: FileSpreadsheet, desc: "Formulas, acronyms & protocol bits" },
        { name: "Interactive Learning", href: "/learn", icon: GraduationCap, desc: "Concept flashcards & dynamic quizzes" },
      ]
    },
    {
      title: "Visual & Media Studios",
      items: [
        { name: "Technical Diagram Studio", href: "/images", icon: Palette, desc: "AI-generated architecture diagrams" },
        { name: "Video Studio", href: "/videos", icon: Video, desc: "Automated video slides compilation" },
        { name: "Topic Research", href: "/research", icon: Compass, desc: "Academic literature & video discovery" },
        { name: "Document Collections", href: "/collections", icon: Layers, desc: "Multi-tenant corpus grouping" },
        { name: "Model Training Studio", href: "/training", icon: BrainCircuit, desc: "Interactive bbox annotations & fine-tuning" },
      ]
    }
  ];

  return (
    <>
      <header className="h-16 flex-shrink-0 bg-[#060b13]/80 backdrop-blur-2xl border-b border-cyan-500/15 flex items-center justify-between px-4 sm:px-6 z-40 sticky top-0 shadow-[0_4px_30px_rgba(0,0,0,0.5)]">
        {/* Brand Logo */}
        <div className="flex items-center gap-3">
          <Link href="/dashboard" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-cyan-400 via-blue-500 to-indigo-600 flex items-center justify-center shadow-[0_0_15px_rgba(0,229,255,0.4)] group-hover:shadow-[0_0_25px_rgba(0,229,255,0.7)] transition-all">
              <Network className="w-4.5 h-4.5 text-slate-950 font-bold" />
            </div>
            <div className="flex flex-col">
              <span className="font-extrabold text-base tracking-wider text-white group-hover:text-cyan-300 transition-colors drop-shadow-md">
                INFERA
              </span>
              <span className="text-[9px] font-mono text-cyan-400 tracking-widest uppercase -mt-1 hidden sm:block">
                Multimodal AI
              </span>
            </div>
          </Link>
        </div>

        {/* Minimal Contextual Navigation Hub */}
        <nav className="hidden md:flex items-center gap-1.5 p-1 rounded-xl bg-[#0b1320]/70 border border-cyan-500/20 backdrop-blur-md">
          <Link
            href="/dashboard"
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              pathname === "/dashboard"
                ? "bg-gradient-to-r from-cyan-500/25 to-blue-500/25 text-cyan-300 border border-cyan-400/40 shadow-[0_0_12px_rgba(0,229,255,0.2)]"
                : "text-slate-300 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>Discovery</span>
          </Link>

          <Link
            href="/documents"
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              pathname.startsWith("/documents")
                ? "bg-gradient-to-r from-cyan-500/25 to-blue-500/25 text-cyan-300 border border-cyan-400/40 shadow-[0_0_12px_rgba(0,229,255,0.2)]"
                : "text-slate-300 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            <FileText className="w-3.5 h-3.5 text-blue-400" />
            <span>My Documents</span>
          </Link>

          <Link
            href="/training"
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              pathname.startsWith("/training")
                ? "bg-gradient-to-r from-cyan-500/25 to-blue-500/25 text-cyan-300 border border-cyan-400/40 shadow-[0_0_12px_rgba(0,229,255,0.2)]"
                : "text-slate-300 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            <BrainCircuit className="w-3.5 h-3.5 text-emerald-400" />
            <span>Training Studio</span>
          </Link>

          {/* Knowledge Mastery Menu Trigger */}
          <button
            type="button"
            onClick={() => setIsMasteryOpen(!isMasteryOpen)}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              isMasteryOpen || ["/viva", "/cheatsheet", "/learn", "/videos", "/research", "/compare", "/extract", "/knowledge", "/chat", "/images", "/collections"].some(p => pathname.startsWith(p))
                ? "bg-purple-500/20 text-purple-300 border border-purple-400/40 shadow-[0_0_12px_rgba(168,85,247,0.2)]"
                : "text-slate-300 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            <GraduationCap className="w-3.5 h-3.5 text-purple-400" />
            <span>Knowledge Mastery</span>
            <ChevronDown className={`w-3 h-3 text-slate-400 transition-transform ${isMasteryOpen ? 'rotate-180' : ''}`} />
          </button>

          <Link
            href="/settings"
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              pathname === "/settings"
                ? "bg-gradient-to-r from-cyan-500/25 to-blue-500/25 text-cyan-300 border border-cyan-400/40 shadow-[0_0_12px_rgba(0,229,255,0.2)]"
                : "text-slate-300 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            <Settings className="w-3.5 h-3.5 text-slate-400" />
            <span>Settings</span>
          </Link>
        </nav>

        {/* Right Section: Status & User Menu */}
        <div className="flex items-center gap-3">
          {/* Status Indicator */}
          <div className="hidden lg:flex items-center gap-2 px-3 py-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 text-emerald-400 text-[11px] font-mono">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shadow-[0_0_8px_rgba(52,211,153,1)]" />
            <span>Engines Active</span>
          </div>

          {/* User Profile Dropdown */}
          <div className="relative">
            <button
              onClick={() => setIsUserMenuOpen(!isUserMenuOpen)}
              className="flex items-center gap-2 p-1 pl-2 pr-2.5 rounded-full bg-slate-900/80 border border-cyan-500/30 hover:border-cyan-400/60 transition-all text-xs text-white"
            >
              <div className="w-6 h-6 rounded-full bg-gradient-to-tr from-cyan-400 to-purple-600 flex items-center justify-center text-[10px] font-bold text-slate-950 shadow-sm">
                {userInitials}
              </div>
              <span className="font-medium hidden sm:inline max-w-[90px] truncate">{userName}</span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>

            {isUserMenuOpen && (
              <div className="absolute right-0 mt-2 w-56 rounded-2xl bg-[#0a1120]/95 border border-cyan-500/30 backdrop-blur-2xl p-3 shadow-2xl z-50 text-xs">
                <div className="border-b border-slate-800 pb-2 mb-2">
                  <div className="font-semibold text-white">{userName}</div>
                  <div className="text-[11px] text-slate-400 truncate">{userEmail || "admin@infera.ai"}</div>
                </div>
                <div className="space-y-1">
                  <Link
                    href="/settings"
                    onClick={() => setIsUserMenuOpen(false)}
                    className="flex items-center gap-2 px-2.5 py-2 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 transition-colors"
                  >
                    <Settings className="w-4 h-4 text-cyan-400" />
                    <span>Engine & Security Settings</span>
                  </Link>
                  <Link
                    href="/documents"
                    onClick={() => setIsUserMenuOpen(false)}
                    className="flex items-center gap-2 px-2.5 py-2 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 transition-colors"
                  >
                    <FileText className="w-4 h-4 text-blue-400" />
                    <span>My Document Corpus</span>
                  </Link>
                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2 px-2.5 py-2 rounded-xl text-rose-400 hover:bg-rose-500/10 transition-colors text-left"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>Sign Out</span>
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Mobile Menu Button */}
          <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            className="md:hidden p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <Menu className="w-5 h-5" />
          </button>
        </div>
      </header>

      {/* Slide-Over Knowledge Mastery & Intelligence Hub */}
      <AnimatePresence>
        {isMasteryOpen && (
          <div className="fixed inset-0 z-50 flex justify-end">
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setIsMasteryOpen(false)}
              className="fixed inset-0 bg-slate-950/75 backdrop-blur-md"
            />

            {/* Slide-over Drawer */}
            <motion.div
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", damping: 28, stiffness: 280 }}
              className="relative w-full max-w-xl bg-[#070d19]/95 border-l border-cyan-500/25 backdrop-blur-2xl p-6 sm:p-8 h-full shadow-2xl flex flex-col overflow-y-auto custom-scrollbar z-10"
            >
              {/* Header */}
              <div className="flex items-center justify-between pb-4 border-b border-slate-800/80 mb-6">
                <div>
                  <div className="text-micro text-purple-400 font-mono tracking-widest font-semibold uppercase flex items-center gap-2">
                    <GraduationCap className="w-3.5 h-3.5 text-purple-400" />
                    <span>COGNITIVE SUITE</span>
                  </div>
                  <h3 className="text-xl font-bold text-white mt-1">Knowledge Mastery & Tools</h3>
                </div>
                <button
                  onClick={() => setIsMasteryOpen(false)}
                  className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800/60 transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Categorized Tool Hub */}
              <div className="space-y-6 flex-1">
                {MASTERY_CATEGORIES.map((cat, idx) => (
                  <div key={idx} className="space-y-2.5">
                    <div className="text-[11px] font-mono font-bold text-slate-400 uppercase tracking-wider pl-1">
                      {cat.title}
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {cat.items.map((item, itemIdx) => {
                        const Icon = item.icon;
                        const isCurrent = pathname === item.href;
                        return (
                          <Link
                            key={itemIdx}
                            href={item.href}
                            onClick={() => setIsMasteryOpen(false)}
                            className={`p-3 rounded-xl border transition-all text-left flex items-start gap-3 group ${
                              isCurrent
                                ? "bg-purple-500/20 border-purple-400/50 shadow-[0_0_15px_rgba(168,85,247,0.25)]"
                                : "bg-slate-900/60 border-slate-800 hover:border-cyan-500/40 hover:bg-slate-800/40"
                            }`}
                          >
                            <div className="p-2 rounded-lg bg-slate-800 group-hover:bg-cyan-500/20 text-cyan-400 transition-colors shrink-0 mt-0.5">
                              <Icon className="w-4 h-4" />
                            </div>
                            <div>
                              <div className="text-xs font-semibold text-white group-hover:text-cyan-300 transition-colors flex items-center gap-1">
                                <span>{item.name}</span>
                                <ArrowRight className="w-3 h-3 opacity-0 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all text-cyan-400" />
                              </div>
                              <p className="text-[11px] text-slate-400 line-clamp-2 mt-0.5 leading-relaxed">
                                {item.desc}
                              </p>
                            </div>
                          </Link>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>

              {/* Footer Quick Return */}
              <div className="mt-8 pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
                <span>All tools preserved & active</span>
                <Link
                  href="/dashboard"
                  onClick={() => setIsMasteryOpen(false)}
                  className="text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1"
                >
                  Return to Discovery →
                </Link>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* Mobile Drawer Menu */}
      <AnimatePresence>
        {isMobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="md:hidden fixed top-16 inset-x-0 bg-[#070d19]/98 border-b border-cyan-500/30 p-4 space-y-2 z-50 backdrop-blur-2xl shadow-2xl text-xs"
          >
            <Link
              href="/dashboard"
              onClick={() => setIsMobileMenuOpen(false)}
              className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 font-semibold"
            >
              <Sparkles className="w-4 h-4" />
              <span>Discovery Journey</span>
            </Link>
            <Link
              href="/documents"
              onClick={() => setIsMobileMenuOpen(false)}
              className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-slate-300 hover:bg-slate-800/60 font-semibold"
            >
              <FileText className="w-4 h-4 text-blue-400" />
              <span>My Documents</span>
            </Link>
            <button
              onClick={() => {
                setIsMobileMenuOpen(false);
                setIsMasteryOpen(true);
              }}
              className="w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-purple-300 hover:bg-purple-500/10 font-semibold text-left"
            >
              <span className="flex items-center gap-2.5">
                <GraduationCap className="w-4 h-4 text-purple-400" />
                <span>Knowledge Mastery Hub</span>
              </span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <Link
              href="/settings"
              onClick={() => setIsMobileMenuOpen(false)}
              className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-slate-300 hover:bg-slate-800/60 font-semibold"
            >
              <Settings className="w-4 h-4" />
              <span>Settings</span>
            </Link>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
