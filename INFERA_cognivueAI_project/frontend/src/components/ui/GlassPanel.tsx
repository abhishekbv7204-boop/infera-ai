import React from "react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

interface GlassPanelProps extends React.HTMLAttributes<HTMLDivElement> {
  glow?: "none" | "subtle" | "strong";
}

export function GlassPanel({ 
  children, 
  className, 
  glow = "none",
  ...props 
}: GlassPanelProps) {
  return (
    <div 
      className={cn(
        "ai-panel",
        glow === "subtle" && "hover:ai-glow transition-shadow duration-300",
        glow === "strong" && "ai-glow-strong",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
