'use client';

import React, { useEffect, useRef } from 'react';

interface Particle {
  x: number;
  y: number;
  originX: number;
  originY: number;
  vx: number;
  vy: number;
  size: number;
  color: string;
  alpha: number;
  baseAlpha: number;
  pulseSpeed: number;
  layer: number; // 1 to 3 for parallax depth
}

interface CircuitPulse {
  pathIndex: number;
  progress: number;
  speed: number;
  color: string;
}

export function CosmicBackgroundCanvas() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId: number;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    const handleResize = () => {
      if (!canvas) return;
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };

    window.addEventListener('resize', handleResize);

    // Mouse tracking with lerp physics
    const mouse = { x: -1000, y: -1000, targetX: -1000, targetY: -1000 };
    const handleMouseMove = (e: MouseEvent) => {
      mouse.targetX = e.clientX;
      mouse.targetY = e.clientY;
    };
    window.addEventListener('mousemove', handleMouseMove);

    // Initialize particle system
    const particleCount = 180;
    const particles: Particle[] = [];
    const colors = ['#00E5FF', '#3B82F6', '#A855F7', '#C084FC', '#FFFFFF'];

    for (let i = 0; i < particleCount; i++) {
      const x = Math.random() * width;
      const y = Math.random() * height;
      const layer = Math.floor(Math.random() * 3) + 1;
      const size = (Math.random() * 1.8 + 0.6) * (layer * 0.45);
      const color = colors[Math.floor(Math.random() * colors.length)];
      const baseAlpha = Math.random() * 0.6 + 0.2;

      particles.push({
        x,
        y,
        originX: x,
        originY: y,
        vx: (Math.random() - 0.5) * 0.3 * (layer * 0.5),
        vy: (Math.random() - 0.5) * 0.3 * (layer * 0.5),
        size,
        color,
        alpha: baseAlpha,
        baseAlpha,
        pulseSpeed: Math.random() * 0.03 + 0.005,
        layer,
      });
    }

    // Circuit paths setup (right side cybernetic traces)
    const circuitPaths = [
      [
        { x: 0.75, y: 0.1 },
        { x: 0.85, y: 0.1 },
        { x: 0.92, y: 0.2 },
        { x: 0.98, y: 0.2 },
      ],
      [
        { x: 0.72, y: 0.25 },
        { x: 0.8, y: 0.25 },
        { x: 0.88, y: 0.35 },
        { x: 0.98, y: 0.35 },
      ],
      [
        { x: 0.78, y: 0.4 },
        { x: 0.86, y: 0.4 },
        { x: 0.9, y: 0.48 },
        { x: 0.98, y: 0.48 },
      ],
      [
        { x: 0.76, y: 0.55 },
        { x: 0.84, y: 0.55 },
        { x: 0.92, y: 0.65 },
        { x: 0.98, y: 0.65 },
      ],
    ];

    const pulses: CircuitPulse[] = [
      { pathIndex: 0, progress: 0, speed: 0.004, color: '#00E5FF' },
      { pathIndex: 1, progress: 0.3, speed: 0.003, color: '#A855F7' },
      { pathIndex: 2, progress: 0.6, speed: 0.005, color: '#3B82F6' },
      { pathIndex: 3, progress: 0.1, speed: 0.0035, color: '#00E5FF' },
    ];

    let time = 0;

    const render = () => {
      time += 0.016;

      // Mouse lerp
      mouse.x += (mouse.targetX - mouse.x) * 0.08;
      mouse.y += (mouse.targetY - mouse.y) * 0.08;

      ctx.clearRect(0, 0, width, height);

      // 1. DYNAMIC NEBULA CLOUDS (Layered Panning Anti-Gravity Glows)
      const n1X = width * 0.3 + Math.sin(time * 0.4) * 40;
      const n1Y = height * 0.35 + Math.cos(time * 0.3) * 30;
      const grad1 = ctx.createRadialGradient(n1X, n1Y, 50, n1X, n1Y, width * 0.45);
      grad1.addColorStop(0, 'rgba(124, 58, 237, 0.18)');
      grad1.addColorStop(0.5, 'rgba(59, 130, 246, 0.08)');
      grad1.addColorStop(1, 'rgba(5, 10, 16, 0)');
      ctx.fillStyle = grad1;
      ctx.fillRect(0, 0, width, height);

      const n2X = width * 0.75 + Math.cos(time * 0.35) * 50;
      const n2Y = height * 0.6 + Math.sin(time * 0.45) * 40;
      const grad2 = ctx.createRadialGradient(n2X, n2Y, 30, n2X, n2Y, width * 0.4);
      grad2.addColorStop(0, 'rgba(0, 229, 255, 0.15)');
      grad2.addColorStop(0.6, 'rgba(168, 85, 247, 0.06)');
      grad2.addColorStop(1, 'rgba(5, 10, 16, 0)');
      ctx.fillStyle = grad2;
      ctx.fillRect(0, 0, width, height);

      // 2. CYBERNETIC CIRCUIT TRACES (Right side glowing wires)
      ctx.lineWidth = 1;
      circuitPaths.forEach((path, idx) => {
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(59, 130, 246, 0.18)';
        ctx.moveTo(path[0].x * width, path[0].y * height);
        for (let p = 1; p < path.length; p++) {
          ctx.lineTo(path[p].x * width, path[p].y * height);
        }
        ctx.stroke();

        // Node dots at junctions
        path.forEach((pt) => {
          ctx.beginPath();
          ctx.arc(pt.x * width, pt.y * height, 2.5, 0, Math.PI * 2);
          ctx.fillStyle = 'rgba(0, 229, 255, 0.4)';
          ctx.fill();
        });
      });

      // Animate Light Pulses along circuit paths
      pulses.forEach((pulse) => {
        pulse.progress += pulse.speed;
        if (pulse.progress > 1) pulse.progress = 0;

        const path = circuitPaths[pulse.pathIndex];
        const totalSegments = path.length - 1;
        const segmentProgress = pulse.progress * totalSegments;
        const currentSegment = Math.floor(segmentProgress);
        const t = segmentProgress - currentSegment;

        if (currentSegment < totalSegments) {
          const p1 = path[currentSegment];
          const p2 = path[currentSegment + 1];
          const px = (p1.x + (p2.x - p1.x) * t) * width;
          const py = (p1.y + (p2.y - p1.y) * t) * height;

          const pulseGrad = ctx.createRadialGradient(px, py, 0, px, py, 12);
          pulseGrad.addColorStop(0, pulse.color);
          pulseGrad.addColorStop(1, 'rgba(0, 229, 255, 0)');

          ctx.fillStyle = pulseGrad;
          ctx.beginPath();
          ctx.arc(px, py, 12, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = '#FFFFFF';
          ctx.beginPath();
          ctx.arc(px, py, 2, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // 3. DIGITAL TERRAIN PERSPECTIVE GRID (Bottom Right)
      const gridOriginX = width * 0.88;
      const gridOriginY = height * 0.85;
      ctx.lineWidth = 0.8;
      ctx.strokeStyle = 'rgba(0, 229, 255, 0.12)';

      for (let angle = -0.8; angle <= 0.8; angle += 0.15) {
        ctx.beginPath();
        ctx.moveTo(gridOriginX, gridOriginY);
        ctx.lineTo(
          gridOriginX + Math.cos(angle + Math.PI * 0.25) * 350,
          gridOriginY + Math.sin(angle + Math.PI * 0.25) * 350
        );
        ctx.stroke();
      }

      for (let r = 30; r < 280; r += 30) {
        ctx.beginPath();
        ctx.arc(gridOriginX, gridOriginY, r, 0, Math.PI * 0.6);
        ctx.stroke();
      }

      // 4. STARBURST STAR (Bottom Right Sparkle)
      const starX = width * 0.91;
      const starY = height * 0.84;
      const starGlow = ctx.createRadialGradient(starX, starY, 0, starX, starY, 35);
      starGlow.addColorStop(0, 'rgba(0, 229, 255, 0.8)');
      starGlow.addColorStop(0.4, 'rgba(168, 85, 247, 0.3)');
      starGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
      ctx.fillStyle = starGlow;
      ctx.beginPath();
      ctx.arc(starX, starY, 35, 0, Math.PI * 2);
      ctx.fill();

      // 4-point star flare
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.9)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(starX - 25, starY);
      ctx.lineTo(starX + 25, starY);
      ctx.moveTo(starX, starY - 25);
      ctx.lineTo(starX, starY + 25);
      ctx.stroke();

      // 5. INTERACTIVE PARTICLES & MICRO-STARS
      particles.forEach((p) => {
        // Natural drift
        p.x += p.vx;
        p.y += p.vy;

        // Wrap edges
        if (p.x < 0) p.x = width;
        if (p.x > width) p.x = 0;
        if (p.y < 0) p.y = height;
        if (p.y > height) p.y = 0;

        // Mouse attraction/deflection physics
        const dx = mouse.x - p.x;
        const dy = mouse.y - p.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        const maxDist = 160;

        if (dist < maxDist) {
          const force = (1 - dist / maxDist) * 35;
          const angle = Math.atan2(dy, dx);
          // Gently push particles away from mouse pointer
          p.x -= Math.cos(angle) * force * 0.08;
          p.y -= Math.sin(angle) * force * 0.08;
        }

        // Twinkle
        p.alpha = p.baseAlpha + Math.sin(time * p.pulseSpeed * 10) * 0.25;
        p.alpha = Math.max(0.1, Math.min(1, p.alpha));

        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.globalAlpha = p.alpha;
        ctx.fill();

        // Node connections for nearby particles
        particles.forEach((p2) => {
          if (p === p2) return;
          const pdx = p.x - p2.x;
          const pdy = p.y - p2.y;
          const pdist = Math.sqrt(pdx * pdx + pdy * pdy);

          if (pdist < 75 && p.layer === p2.layer) {
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(p2.x, p2.y);
            ctx.strokeStyle = p.color;
            ctx.globalAlpha = (1 - pdist / 75) * 0.15;
            ctx.stroke();
          }
        });

        ctx.globalAlpha = 1;
      });

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('mousemove', handleMouseMove);
      cancelAnimationFrame(animationFrameId);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 z-0 pointer-events-none w-full h-full"
      style={{ opacity: 0.95 }}
    />
  );
}
