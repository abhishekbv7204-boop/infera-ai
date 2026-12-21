'use client';

import React from "react";
import { ContextualNavbar } from "./ContextualNavbar";
import { CosmicBackgroundCanvas } from "@/components/ui/CosmicBackgroundCanvas";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-screen w-full bg-[#050a10] overflow-hidden text-slate-100 font-sans relative">
      {/* 1. Dynamic Cyber-Cosmic HTML5 Background Canvas */}
      <CosmicBackgroundCanvas />

      {/* 2. Minimal Contextual Navigation Hub */}
      <ContextualNavbar />

      {/* 3. Full-Width Cinematic Main Workspace */}
      <main className="flex-1 overflow-y-auto overflow-x-hidden p-4 sm:p-6 lg:p-8 custom-scrollbar relative z-10">
        <div className="max-w-[1680px] mx-auto w-full flex flex-col min-h-full">
          {children}
        </div>
      </main>
    </div>
  );
}
