import React from "react";
import Link from "next/link";
import { LevitatingCard } from "./LevitatingCard";
import { Clock, FileText, ChevronRight } from "lucide-react";

interface DataCardProps {
  id: string;
  title: string;
  subtitle: string;
  time: string;
  type?: "document" | "entity" | "report";
  delay?: number;
}

export function DataCard({ id, title, subtitle, time, type = "document", delay = 0 }: DataCardProps) {
  return (
    <Link href={`/documents/${id}`} className="group block">
      <LevitatingCard delay={delay} className="p-4 h-full flex flex-col justify-between border-l-4 border-l-transparent group-hover:border-l-ai-primary transition-all duration-300">
        <div>
          <div className="flex items-start justify-between mb-2">
            <div className="flex items-center gap-2 text-ai-primary">
              <FileText className="w-4 h-4" />
              <span className="font-semibold text-sm truncate">{title}</span>
            </div>
            <ChevronRight className="w-4 h-4 text-ai-muted opacity-0 group-hover:opacity-100 group-hover:translate-x-1 transition-all" />
          </div>
          <p className="text-xs text-ai-muted line-clamp-2 mt-1">
            {subtitle}
          </p>
        </div>
        <div className="mt-4 flex items-center gap-1.5 text-[10px] text-ai-muted group-hover:text-ai-primary transition-colors">
          <Clock className="w-3 h-3" />
          {time}
        </div>
      </LevitatingCard>
    </Link>
  );
}
