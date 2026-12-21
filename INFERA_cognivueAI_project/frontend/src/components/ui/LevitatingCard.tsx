"use client";

import React from "react";
import { motion, type HTMLMotionProps } from "framer-motion";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

interface LevitatingCardProps extends HTMLMotionProps<"div"> {
  children: React.ReactNode;
  delay?: number;
}

export function LevitatingCard({ children, className, delay = 0, ...props }: LevitatingCardProps) {
  return (
    <motion.div
      initial={{ y: 0 }}
      animate={{ y: [-8, 0, -8] }}
      transition={{
        duration: 5,
        repeat: Infinity,
        ease: "easeInOut",
        delay: delay,
      }}
      className={cn(
        "ai-panel ai-antigrav-glow relative overflow-hidden",
        className
      )}
      {...props}
    >
      {/* Subtle top glare for glassmorphism */}
      <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
      
      {children}
    </motion.div>
  );
}
