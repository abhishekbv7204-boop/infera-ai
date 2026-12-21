'use client';

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { 
  LayoutDashboard, 
  Layers, 
  FileText, 
  Network, 
  Settings, 
  BookOpen, 
  GraduationCap, 
  Video, 
  Compass, 
  TableProperties, 
  MessageSquare,
  UserCheck,
  FileSpreadsheet,
  Palette
} from "lucide-react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const NAV_ITEMS = [
  { name: "Chat Workspace", href: "/chat", icon: MessageSquare },
  { name: "Viva Defense", href: "/viva", icon: UserCheck },
  { name: "Exam Cheatsheet", href: "/cheatsheet", icon: FileSpreadsheet },
  { name: "Image Studio", href: "/images", icon: Palette },
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Documents", href: "/documents", icon: FileText },
  { name: "Learn", href: "/learn", icon: GraduationCap },
  { name: "Video Studio", href: "/videos", icon: Video },
  { name: "Research", href: "/research", icon: Compass },
  { name: "Compare", href: "/compare", icon: BookOpen },
  { name: "Extract", href: "/extract", icon: TableProperties },
  { name: "Knowledge", href: "/knowledge", icon: Network },
  { name: "Collections", href: "/collections", icon: Layers },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 flex-shrink-0 bg-[#0b151f]/65 backdrop-blur-[20px] border-r border-cyan-500/15 h-full flex flex-col p-4 z-20 shadow-2xl relative">
      {/* Brand */}
      <div className="flex items-center gap-3 mb-8 px-2 pt-2">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-400 via-blue-500 to-purple-600 flex items-center justify-center shadow-[0_0_15px_rgba(0,229,255,0.4)]">
          <Network className="w-5 h-5 text-slate-950" />
        </div>
        <span className="font-bold text-xl text-white tracking-wide">Infera</span>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1.5">
        {NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href || (pathname === '/' && item.href === '/dashboard');
          const Icon = item.icon;

          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-300 relative group",
                isActive 
                  ? "text-cyan-300 bg-gradient-to-r from-cyan-500/20 to-purple-500/15 border border-cyan-400/40 shadow-[0_0_20px_rgba(0,229,255,0.25)]" 
                  : "text-slate-400 hover:text-white hover:bg-slate-800/40 hover:border hover:border-cyan-500/20"
              )}
            >
              {isActive && (
                <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 bg-cyan-400 rounded-r-full shadow-[0_0_10px_rgba(0,229,255,1)]" />
              )}
              <Icon className={cn("w-4.5 h-4.5 transition-colors", isActive ? "text-cyan-400" : "text-slate-400 group-hover:text-cyan-300")} />
              <span>{item.name}</span>
            </Link>
          );
        })}
      </nav>

      {/* Bottom Actions */}
      <div className="mt-auto space-y-1 pt-4 border-t border-slate-800/60">
        <Link
          href="/settings"
          className={cn(
            "flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-300 text-slate-400 hover:text-white hover:bg-slate-800/40 hover:border hover:border-cyan-500/20",
            pathname === "/settings" && "text-cyan-300 bg-cyan-500/20 border border-cyan-400/40"
          )}
        >
          <Settings className="w-4.5 h-4.5" />
          <span>Settings</span>
        </Link>
      </div>
    </aside>
  );
}
