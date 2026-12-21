import React from "react";
import Link from "next/link";

export function TopNavbar() {
  return (
    <header className="h-14 border-b border-[rgba(255,255,255,0.05)] bg-[#05060a] flex items-center justify-between px-6 shrink-0">
      <div className="flex items-center gap-8">
        <Link href="/" className="flex items-center gap-2 font-bold text-white">
          <div className="w-6 h-6 rounded-md bg-gradient-to-br from-indigo-500 to-cyan-400 flex items-center justify-center text-[10px]">⬡</div>
          <span>Infera</span>
        </Link>
        <nav className="hidden md:flex gap-6 text-sm text-[var(--color-ai-muted)] font-medium">
          <Link href="/features" className="hover:text-white transition">Features</Link>
          <Link href="/knowledge" className="hover:text-white transition">Intelligence</Link>
          <Link href="/evidence" className="hover:text-white transition">Evidence</Link>
          <Link href="/pricing" className="hover:text-white transition">Pricing</Link>
        </nav>
      </div>
      <div className="flex items-center gap-6 text-sm">
        <Link href="/login" className="text-[var(--color-ai-muted)] hover:text-white transition font-medium">
          Sign In
        </Link>
        <Link href="/dashboard" className="bg-indigo-200/90 hover:bg-indigo-200 text-indigo-950 px-4 py-1.5 rounded font-semibold transition">
          Start Exploring
        </Link>
      </div>
    </header>
  );
}
