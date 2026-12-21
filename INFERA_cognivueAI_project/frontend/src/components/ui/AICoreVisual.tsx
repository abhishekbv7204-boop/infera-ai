'use client';

import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';

interface BrainNode {
  x: number;
  y: number;
  z: number;
  baseX: number;
  baseY: number;
  baseZ: number;
  hemisphere: 'left' | 'right';
  size: number;
}

interface Spark {
  fromNode: number;
  toNode: number;
  progress: number;
  speed: number;
  color: string;
}

export function AICoreVisual() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    const width = (canvas.width = 720);
    const height = (canvas.height = 340);
    const centerX = width / 2;
    const centerY = height / 2;

    // Generate 3D Brain point cloud
    const nodes: BrainNode[] = [];
    const nodeCount = 130;

    for (let i = 0; i < nodeCount; i++) {
      const isLeft = Math.random() > 0.5;
      const hemisphere = isLeft ? 'left' : 'right';

      // Sphere-like brain coordinates with dual hemispheres
      const u = Math.random() * Math.PI * 2;
      const v = Math.acos(Math.random() * 2 - 1);
      const r = 68 + Math.random() * 18;

      let bx = r * Math.sin(v) * Math.cos(u);
      let by = r * Math.sin(v) * Math.sin(u) * 0.82; // slightly flattened
      let bz = r * Math.cos(v);

      // Separate hemispheres slightly
      if (hemisphere === 'left') bx -= 8;
      else bx += 8;

      nodes.push({
        x: bx,
        y: by,
        z: bz,
        baseX: bx,
        baseY: by,
        baseZ: bz,
        hemisphere,
        size: Math.random() * 1.8 + 1,
      });
    }

    // Electrical synapse sparks
    const sparkColors = ['#00E5FF', '#A855F7', '#FFFFFF', '#3B82F6'];
    const sparks: Spark[] = [];
    for (let i = 0; i < 18; i++) {
      const fromIdx = Math.floor(Math.random() * nodeCount);
      let toIdx = Math.floor(Math.random() * nodeCount);
      while (toIdx === fromIdx) toIdx = Math.floor(Math.random() * nodeCount);

      sparks.push({
        fromNode: fromIdx,
        toNode: toIdx,
        progress: Math.random(),
        speed: Math.random() * 0.02 + 0.008,
        color: sparkColors[Math.floor(Math.random() * sparkColors.length)],
      });
    }

    let rotY = 0;

    const render = () => {
      rotY += 0.007;

      ctx.clearRect(0, 0, width, height);

      // Projected 2D points array
      const projectedNodes: { x: number; y: number; z: number; size: number }[] = [];

      nodes.forEach((n) => {
        // Rotate around Y-axis
        const cosY = Math.cos(rotY);
        const sinY = Math.sin(rotY);

        const rx = n.baseX * cosY - n.baseZ * sinY;
        const rz = n.baseX * sinY + n.baseZ * cosY;
        const ry = n.baseY;

        // Perspective projection
        const scale = 260 / (260 + rz);
        const px = centerX + rx * scale;
        const py = centerY + ry * scale;

        projectedNodes.push({ x: px, y: py, z: rz, size: n.size * scale });
      });

      // 1. Draw Synapse Connections between nearby brain nodes
      for (let i = 0; i < projectedNodes.length; i++) {
        for (let j = i + 1; j < projectedNodes.length; j++) {
          const n1 = projectedNodes[i];
          const n2 = projectedNodes[j];
          const dx = n1.x - n2.x;
          const dy = n1.y - n2.y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < 42) {
            ctx.beginPath();
            ctx.moveTo(n1.x, n1.y);
            ctx.lineTo(n2.x, n2.y);
            const alpha = (1 - dist / 42) * 0.35;
            ctx.strokeStyle = `rgba(168, 85, 247, ${alpha})`;
            ctx.lineWidth = 0.9;
            ctx.stroke();
          }
        }
      }

      // 2. Draw Electrical Sparks moving along synapses
      sparks.forEach((s) => {
        s.progress += s.speed;
        if (s.progress > 1) {
          s.progress = 0;
          s.fromNode = Math.floor(Math.random() * nodeCount);
          s.toNode = Math.floor(Math.random() * nodeCount);
        }

        const n1 = projectedNodes[s.fromNode];
        const n2 = projectedNodes[s.toNode];
        if (n1 && n2) {
          const sx = n1.x + (n2.x - n1.x) * s.progress;
          const sy = n1.y + (n2.y - n1.y) * s.progress;

          const sparkGrad = ctx.createRadialGradient(sx, sy, 0, sx, sy, 8);
          sparkGrad.addColorStop(0, s.color);
          sparkGrad.addColorStop(1, 'rgba(0,229,255,0)');

          ctx.fillStyle = sparkGrad;
          ctx.beginPath();
          ctx.arc(sx, sy, 8, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = '#FFFFFF';
          ctx.beginPath();
          ctx.arc(sx, sy, 1.8, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // 3. Render Brain Nodes
      projectedNodes.sort((a, b) => a.z - b.z);
      projectedNodes.forEach((n) => {
        const alpha = Math.min(1, Math.max(0.2, (n.z + 100) / 200));
        ctx.beginPath();
        ctx.arc(n.x, n.y, Math.max(0.8, n.size), 0, Math.PI * 2);
        ctx.fillStyle = n.z > 0 ? '#00E5FF' : '#A855F7';
        ctx.globalAlpha = alpha;
        ctx.fill();
        ctx.globalAlpha = 1;
      });

      animId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animId);
    };
  }, []);

  return (
    <div className="w-full h-[320px] lg:h-[360px] relative flex items-center justify-center overflow-hidden rounded-2xl border border-ai-border bg-gradient-to-r from-[#09111c]/90 via-[#0d1626]/90 to-[#0b1220]/90 backdrop-blur-xl shadow-2xl group">
      
      {/* 1. Volumetric Nebula & Warp Core Ambient Glows */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-purple-600/25 via-cyan-500/10 to-transparent blur-3xl pointer-events-none" />
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-72 h-72 rounded-full ai-warp-core blur-2xl pointer-events-none" />

      {/* 2. Concentric Radar Ripples (Expanding from Center) */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
        <motion.div
          animate={{ scale: [0.8, 2.2], opacity: [0.6, 0] }}
          transition={{ duration: 4, repeat: Infinity, ease: 'easeOut' }}
          className="w-44 h-44 rounded-full border border-cyan-400/30"
        />
        <motion.div
          animate={{ scale: [0.8, 2.2], opacity: [0.6, 0] }}
          transition={{ duration: 4, delay: 1.3, repeat: Infinity, ease: 'easeOut' }}
          className="w-44 h-44 rounded-full border border-purple-500/30"
        />
        <motion.div
          animate={{ scale: [0.8, 2.2], opacity: [0.6, 0] }}
          transition={{ duration: 4, delay: 2.6, repeat: Infinity, ease: 'easeOut' }}
          className="w-44 h-44 rounded-full border border-blue-500/25"
        />
      </div>

      {/* 3. Concentric Target Rings on Left & PCB Lines on Right (Background Detail) */}
      <div className="absolute left-6 top-1/2 -translate-y-1/2 w-48 h-48 rounded-full border border-cyan-500/10 pointer-events-none hidden md:block">
        <div className="absolute inset-4 rounded-full border border-purple-500/10" />
        <div className="absolute inset-8 rounded-full border border-blue-500/10" />
      </div>

      {/* 4. Canvas for 3D Neural Brain & Synapses */}
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full z-10 pointer-events-none" />

      {/* 5. 3D Intersecting Orbital Rings with Satellite Nodes */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-20">
        
        {/* Ring 1 (Tilted -22deg) */}
        <motion.div
          animate={{ rotateZ: 360 }}
          transition={{ duration: 22, repeat: Infinity, ease: 'linear' }}
          className="absolute w-[520px] h-[160px] rounded-[100%] border border-cyan-400/50 shadow-[0_0_15px_rgba(0,229,255,0.3)]"
          style={{ transform: 'rotateX(68deg) rotateY(-18deg)' }}
        >
          <div className="absolute top-0 left-1/4 w-2.5 h-2.5 rounded-full bg-cyan-400 shadow-[0_0_10px_#00e5ff]" />
          <div className="absolute bottom-2 right-1/3 w-2 h-2 rounded-full bg-white shadow-[0_0_8px_#ffffff]" />
        </motion.div>

        {/* Ring 2 (Tilted 25deg) */}
        <motion.div
          animate={{ rotateZ: -360 }}
          transition={{ duration: 28, repeat: Infinity, ease: 'linear' }}
          className="absolute w-[470px] h-[140px] rounded-[100%] border border-purple-500/50 shadow-[0_0_15px_rgba(168,85,247,0.3)]"
          style={{ transform: 'rotateX(72deg) rotateY(22deg)' }}
        >
          <div className="absolute top-1/3 right-4 w-2.5 h-2.5 rounded-full bg-purple-400 shadow-[0_0_10px_#a855f7]" />
          <div className="absolute bottom-1/4 left-8 w-2 h-2 rounded-full bg-cyan-300 shadow-[0_0_8px_#00e5ff]" />
        </motion.div>

        {/* Ring 3 (Horizontal counter-rotation) */}
        <motion.div
          animate={{ rotateZ: 360 }}
          transition={{ duration: 34, repeat: Infinity, ease: 'linear' }}
          className="absolute w-[420px] h-[120px] rounded-[100%] border border-blue-400/35"
          style={{ transform: 'rotateX(80deg) rotateY(0deg)' }}
        >
          <div className="absolute top-0 right-1/2 w-2 h-2 rounded-full bg-blue-400 shadow-[0_0_8px_#3b82f6]" />
        </motion.div>

      </div>

      {/* 6. Central Floating "WARP CORE ACTIVE" Badge */}
      <motion.div
        animate={{ y: [-5, 5, -5] }}
        transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
        className="relative z-30 px-5 py-3 rounded-full border border-cyan-400/60 bg-[#070f1a]/85 backdrop-blur-xl flex items-center gap-3 shadow-[0_0_25px_rgba(0,229,255,0.4)] group-hover:border-cyan-300 transition-all"
      >
        <div className="relative w-8 h-8 rounded-full border border-cyan-400/80 flex items-center justify-center bg-cyan-950/40">
          <div className="w-3 h-3 rounded-full bg-cyan-400 animate-pulse shadow-[0_0_8px_#00e5ff]" />
          {/* Node ring icon */}
          <div className="absolute -top-1 w-1.5 h-1.5 rounded-full bg-purple-400" />
          <div className="absolute -bottom-1 -left-0.5 w-1.5 h-1.5 rounded-full bg-cyan-300" />
          <div className="absolute -bottom-1 -right-0.5 w-1.5 h-1.5 rounded-full bg-blue-400" />
        </div>

        <div className="flex flex-col text-left">
          <span className="text-[10px] font-mono font-bold tracking-widest text-cyan-300 leading-none">
            WARP CORE
          </span>
          <span className="text-[9px] font-mono font-bold tracking-widest text-purple-300 leading-tight">
            ACTIVE
          </span>
        </div>
      </motion.div>

    </div>
  );
}
