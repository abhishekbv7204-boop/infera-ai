'use client';
import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { Network, Eye, EyeOff } from 'lucide-react';

interface Dot {
  x: number; y: number; vx: number;
  radius: number; opacity: number; baseY: number; phase: number;
}
interface Particle {
  x: number; y: number; vx: number; vy: number;
  life: number; maxLife: number; radius: number;
}

function CyberCanvas({ mouseRef }: { mouseRef: React.MutableRefObject<{x:number;y:number}> }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const dotsRef = useRef<Dot[]>([]);
  const particlesRef = useRef<Particle[]>([]);
  const frameRef = useRef(0);
  const timeRef = useRef(0);

  useEffect(() => {
    const canvas = canvasRef.current!;
    const ctx = canvas.getContext('2d')!;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      const count = Math.floor((canvas.width * canvas.height) / 13000);
      dotsRef.current = Array.from({ length: count }, () => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height * 0.75,
        vx: (Math.random() - 0.5) * 0.22,
        radius: Math.random() * 2 + 0.8,
        opacity: Math.random() * 0.5 + 0.2,
        baseY: Math.random() * canvas.height * 0.75,
        phase: Math.random() * Math.PI * 2,
      }));
    };

    const draw = () => {
      const t = (timeRef.current += 0.008);
      const W = canvas.width, H = canvas.height;
      const mx = mouseRef.current.x, my = mouseRef.current.y;
      ctx.clearRect(0, 0, W, H);

      if (Math.random() < 0.3 && mx > 0 && particlesRef.current.length < 55) {
        const a = Math.random() * Math.PI * 2, s = Math.random() * 1.4 + 0.4;
        particlesRef.current.push({ x: mx, y: my, vx: Math.cos(a)*s, vy: Math.sin(a)*s,
          life: 0, maxLife: 55 + Math.random() * 35, radius: Math.random()*2+1 });
      }
      particlesRef.current = particlesRef.current.filter(p => p.life < p.maxLife);
      particlesRef.current.forEach(p => {
        p.life++; p.x += p.vx*0.95; p.y += p.vy*0.95; p.vx *= 0.97; p.vy *= 0.97;
        const prog = p.life / p.maxLife;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.radius*(1-prog*0.5), 0, Math.PI*2);
        ctx.fillStyle = `hsla(${180+prog*60},100%,70%,${Math.sin(prog*Math.PI)*0.65})`;
        ctx.fill();
      });

      const dots = dotsRef.current;
      dots.forEach(d => {
        d.phase += 0.011;
        d.y = d.baseY + Math.sin(d.phase) * 11;
        d.x += d.vx;
        if (d.x < 0) d.x = W; if (d.x > W) d.x = 0;
        const dx = d.x-mx, dy = d.y-my, dist = Math.sqrt(dx*dx+dy*dy);
        if (dist < 115 && dist > 0) { d.x += (dx/dist)*((115-dist)/115)*1.4; d.y += (dy/dist)*((115-dist)/115)*1.4; }
      });

      for (let i = 0; i < dots.length; i++) {
        for (let j = i+1; j < dots.length; j++) {
          const dx = dots[i].x-dots[j].x, dy = dots[i].y-dots[j].y, d = Math.sqrt(dx*dx+dy*dy);
          if (d < 105) {
            ctx.beginPath(); ctx.moveTo(dots[i].x, dots[i].y); ctx.lineTo(dots[j].x, dots[j].y);
            ctx.strokeStyle = `rgba(0,229,255,${(1-d/105)*0.16})`; ctx.lineWidth = 0.5; ctx.stroke();
          }
        }
      }

      dots.forEach(d => {
        const dx=d.x-mx, dy=d.y-my, dist=Math.sqrt(dx*dx+dy*dy);
        const boost = dist < 95 ? 1+(1-dist/95)*1.4 : 1;
        const g = ctx.createRadialGradient(d.x,d.y,0,d.x,d.y,d.radius*3*boost);
        g.addColorStop(0, `rgba(0,229,255,${d.opacity*boost})`); g.addColorStop(1,'rgba(0,229,255,0)');
        ctx.fillStyle=g; ctx.beginPath(); ctx.arc(d.x,d.y,d.radius*3*boost,0,Math.PI*2); ctx.fill();
        ctx.beginPath(); ctx.arc(d.x,d.y,d.radius*0.6,0,Math.PI*2);
        ctx.fillStyle=`rgba(200,245,255,${d.opacity*boost})`; ctx.fill();
      });

      const rows=10, cols=20, cw=W/cols, ch=H*0.38, by=H*0.62;
      for (let r=0; r<=rows; r++) {
        ctx.beginPath();
        for (let c=0; c<=cols; c++) {
          const wx=c*cw, dx=wx-mx, dy2=(by+r*(ch/rows))-my, dd=Math.sqrt(dx*dx+dy2*dy2);
          const wi=dd<200?(200-dd)/200*7:0;
          const wy=by+r*(ch/rows)+Math.sin(c*0.4+t*0.6+r*0.3)*(5+r*1.2)+Math.cos(r*0.5+t*0.4)*3-wi;
          c===0?ctx.moveTo(wx,wy):ctx.lineTo(wx,wy);
        }
        const gr=ctx.createLinearGradient(0,by,W,by+ch);
        gr.addColorStop(0,`rgba(0,229,255,${0.04+r*0.008})`);
        gr.addColorStop(0.5,`rgba(99,102,241,${0.03+r*0.006})`);
        gr.addColorStop(1,`rgba(0,229,255,${0.02+r*0.004})`);
        ctx.strokeStyle=gr; ctx.lineWidth=0.6; ctx.stroke();
      }
      for (let c=0; c<=cols; c++) {
        ctx.beginPath();
        for (let r=0; r<=rows; r++) {
          const wx=c*cw, wy=by+r*(ch/rows)+Math.sin(c*0.4+t*0.6+r*0.3)*(5+r*1.2)+Math.cos(r*0.5+t*0.4)*3;
          r===0?ctx.moveTo(wx,wy):ctx.lineTo(wx,wy);
        }
        ctx.strokeStyle=`rgba(0,229,255,${0.04+(c/cols)*0.04})`; ctx.lineWidth=0.4; ctx.stroke();
      }

      frameRef.current = requestAnimationFrame(draw);
    };

    resize();
    window.addEventListener('resize', resize);
    draw();
    return () => { cancelAnimationFrame(frameRef.current); window.removeEventListener('resize', resize); };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      style={{ position:'fixed', inset:0, zIndex:-1, pointerEvents:'none', display:'block' }}
    />
  );
}

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [clicked, setClicked] = useState(false);
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, gx: 50, gy: 50 });
  const [isHovering, setIsHovering] = useState(false);
  const cardRef = useRef<HTMLDivElement>(null);
  const mouseRef = useRef({ x: -9999, y: -9999 });
  const router = useRouter();

  useEffect(() => {
    const onMove = (e: MouseEvent) => { mouseRef.current = { x: e.clientX, y: e.clientY }; };
    window.addEventListener('mousemove', onMove);
    return () => window.removeEventListener('mousemove', onMove);
  }, []);

  const handleCardMouseMove = useCallback((e: React.MouseEvent<HTMLDivElement>) => {
    if (!cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;
    setTilt({ rx: (y - 0.5) * -6, ry: (x - 0.5) * 6, gx: x * 100, gy: y * 100 });
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(''); setLoading(true); setClicked(true);
    setTimeout(() => setClicked(false), 600);
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'}/auth/login`,
        { 
          method: 'POST', 
          headers: { 'Content-Type': 'application/json' }, 
          body: JSON.stringify({ email: email.trim(), password }) 
        }
      );
      if (!res.ok) {
        const errData = await res.json().catch(() => null);
        throw new Error(errData?.detail || 'Incorrect email or password');
      }
      const data = await res.json();
      document.cookie = `token=${data.access_token}; path=/; max-age=604800; SameSite=Lax`;
      localStorage.setItem('token', data.access_token);
      window.location.href = '/dashboard';
    } catch (err: any) {
      if (err.name === 'TypeError' || err.message?.includes('fetch')) {
        setError('Cannot connect to Infera backend server (http://localhost:8000). Please ensure the backend is running.');
      } else {
        setError(err.message || 'Login failed');
      }
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setEmail('admin@infera.ai');
    setPassword('admin123');
    setError(''); setLoading(true); setClicked(true);
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'}/auth/login`,
        { 
          method: 'POST', 
          headers: { 'Content-Type': 'application/json' }, 
          body: JSON.stringify({ email: 'admin@infera.ai', password: 'admin123' }) 
        }
      );
      if (!res.ok) {
        const errData = await res.json().catch(() => null);
        throw new Error(errData?.detail || 'Demo login failed');
      }
      const data = await res.json();
      document.cookie = `token=${data.access_token}; path=/; max-age=604800; SameSite=Lax`;
      localStorage.setItem('token', data.access_token);
      window.location.href = '/dashboard';
    } catch (err: any) {
      if (err.name === 'TypeError' || err.message?.includes('fetch')) {
        setError('Cannot connect to Infera backend server (http://localhost:8000). Please ensure the backend is running.');
      } else {
        setError(err.message || 'Demo login failed');
      }
      setLoading(false);
    }
  };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        .lg-aurora {
          position:fixed; inset:0; z-index:-2; pointer-events:none;
          background:
            radial-gradient(ellipse 80% 55% at 15% 30%, rgba(0,200,255,0.14) 0%, transparent 65%),
            radial-gradient(ellipse 70% 50% at 85% 20%, rgba(139,92,246,0.13) 0%, transparent 60%),
            radial-gradient(ellipse 90% 60% at 50% 80%, rgba(37,99,235,0.10) 0%, transparent 70%),
            radial-gradient(ellipse 60% 40% at 30% 68%, rgba(0,229,255,0.07) 0%, transparent 55%),
            #030610;
          animation: aurora-shift 13s ease-in-out infinite alternate;
        }
        @keyframes aurora-shift {
          0%   { filter: hue-rotate(0deg) brightness(1); }
          50%  { filter: hue-rotate(12deg) brightness(1.04); }
          100% { filter: hue-rotate(-8deg) brightness(0.98); }
        }
        .lg-page {
          position:relative; z-index:1;
          min-height:100vh;
          display:flex; align-items:center; justify-content:center;
          padding:24px; font-family:'Inter',sans-serif;
        }
        .lg-border {
          border-radius:20px; padding:1.5px;
          background:linear-gradient(135deg,rgba(0,229,255,0.7) 0%,rgba(99,102,241,0.55) 30%,rgba(139,92,246,0.45) 55%,rgba(0,229,255,0.7) 100%);
          background-size:300% 300%;
          animation:border-travel 4s linear infinite;
        }
        @keyframes border-travel {
          0%   { background-position:0% 50%; }
          50%  { background-position:100% 50%; }
          100% { background-position:0% 50%; }
        }
        .lg-card {
          background:rgba(7,12,28,0.8);
          backdrop-filter:blur(24px) saturate(1.5);
          -webkit-backdrop-filter:blur(24px) saturate(1.5);
          border-radius:19px; padding:42px 38px 38px;
          position:relative; overflow:hidden;
          width:380px; max-width:calc(100vw - 48px);
        }
        .lg-card::before {
          content:''; position:absolute; inset:0; border-radius:19px; pointer-events:none;
          background:linear-gradient(140deg,rgba(255,255,255,0.05) 0%,transparent 55%);
        }
        .lg-cursor-glow { position:absolute; inset:0; border-radius:19px; pointer-events:none; transition:opacity 0.3s; }
        .lg-scan {
          position:absolute; left:0; right:0; height:1px; pointer-events:none; z-index:0;
          background:linear-gradient(90deg,transparent 0%,rgba(0,229,255,0.25) 30%,rgba(0,229,255,0.55) 50%,rgba(0,229,255,0.25) 70%,transparent 100%);
          animation:scan-down 8s linear infinite;
        }
        @keyframes scan-down {
          0%   { top:0; opacity:0; }
          4%   { opacity:1; }
          96%  { opacity:1; }
          100% { top:100%; opacity:0; }
        }
        .lg-corner { position:absolute; width:16px; height:16px; border-color:rgba(0,229,255,0.55); border-style:solid; pointer-events:none; z-index:0; }
        .lg-tl { top:9px; left:9px; border-width:2px 0 0 2px; border-radius:3px 0 0 0; }
        .lg-tr { top:9px; right:9px; border-width:2px 2px 0 0; border-radius:0 3px 0 0; }
        .lg-bl { bottom:9px; left:9px; border-width:0 0 2px 2px; border-radius:0 0 0 3px; }
        .lg-br { bottom:9px; right:9px; border-width:0 2px 2px 0; border-radius:0 0 3px 0; }
        .lg-logo-wrap {
          animation:logo-float 5s ease-in-out infinite;
          filter:drop-shadow(0 0 16px rgba(0,229,255,0.6)) drop-shadow(0 0 36px rgba(0,229,255,0.22));
        }
        @keyframes logo-float { 0%,100%{transform:translateY(0);} 40%{transform:translateY(-7px);} 70%{transform:translateY(-3px);} }
        .lg-logo-box {
          width:60px; height:60px; border-radius:16px;
          background:linear-gradient(135deg,#00bcd4 0%,#3b82f6 50%,#7c3aed 100%);
          display:flex; align-items:center; justify-content:center;
          animation:logo-glow 3s ease-in-out infinite;
        }
        @keyframes logo-glow {
          0%,100%{ box-shadow:0 0 22px rgba(0,229,255,0.5),0 0 55px rgba(0,229,255,0.15); }
          50%    { box-shadow:0 0 34px rgba(0,229,255,0.75),0 0 75px rgba(0,229,255,0.25); }
        }
        .lg-label { display:block; margin-bottom:7px; font-size:0.72rem; font-weight:600; color:rgba(140,195,215,0.7); letter-spacing:0.08em; text-transform:uppercase; }
        .lg-input {
          display:block; width:100%; box-sizing:border-box; padding:11px 15px;
          background:rgba(4,10,26,0.65); border:1px solid rgba(0,229,255,0.16);
          border-radius:10px; color:#dff4ff; font-size:0.94rem; font-family:'Inter',sans-serif;
          outline:none; position:relative; z-index:10;
          transition:border-color 0.2s, box-shadow 0.2s, background 0.2s;
        }
        .lg-input::placeholder { color:rgba(130,185,210,0.38); }
        .lg-input:focus {
          border-color:rgba(0,229,255,0.7); background:rgba(0,18,40,0.72);
          box-shadow:0 0 0 3px rgba(0,229,255,0.11),0 0 16px rgba(0,229,255,0.15),inset 0 0 8px rgba(0,229,255,0.04);
        }
        .lg-pw-wrap { position:relative; }
        .lg-pw-wrap .lg-input { padding-right:46px; }
        .lg-eye {
          position:absolute; right:13px; top:50%; transform:translateY(-50%);
          background:none; border:none; cursor:pointer; padding:0;
          color:rgba(0,229,255,0.45); display:flex; align-items:center;
          transition:color 0.2s; z-index:11;
        }
        .lg-eye:hover { color:rgba(0,229,255,0.88); }
        .lg-btn {
          position:relative; overflow:hidden; display:block; width:100%; padding:13px;
          border-radius:50px; border:none; cursor:pointer;
          font-family:'Inter',sans-serif; font-size:0.97rem; font-weight:700;
          letter-spacing:0.06em; color:#020810;
          background:linear-gradient(90deg,#00e5ff,#00c4d8,#00e5ff); background-size:200% 100%;
          transition:transform 0.12s, box-shadow 0.12s, background-position 0.35s;
          animation:btn-breathe 3s ease-in-out infinite; z-index:10;
        }
        @keyframes btn-breathe {
          0%,100%{ box-shadow:0 0 20px rgba(0,229,255,0.38),0 4px 22px rgba(0,229,255,0.18); }
          50%    { box-shadow:0 0 32px rgba(0,229,255,0.58),0 4px 30px rgba(0,229,255,0.28); }
        }
        .lg-btn:hover:not(:disabled) { background-position:100% 0; box-shadow:0 0 38px rgba(0,229,255,0.68),0 5px 34px rgba(0,229,255,0.3); transform:translateY(-1px); }
        .lg-btn:disabled { opacity:0.55; cursor:not-allowed; }
        .lg-btn::before { content:''; position:absolute; top:0; left:-100%; width:55%; height:100%; background:linear-gradient(90deg,transparent,rgba(255,255,255,0.3),transparent); transform:skewX(-18deg); pointer-events:none; }
        .lg-btn:hover::before { animation:shimmer 0.5s ease forwards; }
        @keyframes shimmer { 0%{left:-100%;} 100%{left:160%;} }
        .lg-btn-click { transform:scale(0.97)!important; }
        .lg-btn-click::after { content:''; position:absolute; inset:0; border-radius:50px; animation:ring-out 0.5s ease-out forwards; }
        @keyframes ring-out { 0%{box-shadow:0 0 0 0 rgba(0,229,255,0.7);opacity:1;} 100%{box-shadow:0 0 0 22px rgba(0,229,255,0);opacity:0;} }
        .lg-error { animation:shake 0.4s ease; }
        @keyframes shake { 0%,100%{transform:translateX(0);} 25%{transform:translateX(-5px);} 75%{transform:translateX(5px);} }
        @keyframes spin { to { transform:rotate(360deg); } }
      `}</style>

      <div className="lg-aurora" />
      <CyberCanvas mouseRef={mouseRef} />

      <div className="lg-page">
        <div
          ref={cardRef}
          onMouseMove={handleCardMouseMove}
          onMouseEnter={() => setIsHovering(true)}
          onMouseLeave={() => { setIsHovering(false); setTilt({ rx:0, ry:0, gx:50, gy:50 }); }}
          style={{
            transform: `perspective(900px) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg) scale(${isHovering?1.012:1})`,
            transition: isHovering ? 'transform 0.09s ease-out' : 'transform 0.45s ease-out',
          }}
        >
          <div className="lg-border">
            <div className="lg-card">
              <div className="lg-scan" />
              <div className="lg-corner lg-tl" />
              <div className="lg-corner lg-tr" />
              <div className="lg-corner lg-bl" />
              <div className="lg-corner lg-br" />
              <div className="lg-cursor-glow" style={{
                background: `radial-gradient(circle at ${tilt.gx}% ${tilt.gy}%, rgba(0,229,255,0.07) 0%, transparent 60%)`,
                opacity: isHovering ? 1 : 0,
              }} />

              <div style={{ display:'flex', flexDirection:'column', alignItems:'center', marginBottom:'26px', position:'relative', zIndex:1 }}>
                <div className="lg-logo-wrap" style={{ marginBottom:'14px' }}>
                  <div className="lg-logo-box">
                    <Network style={{ width:'28px', height:'28px', color:'#fff' }} />
                  </div>
                </div>
                <h1 style={{
                  margin:'0 0 5px', fontSize:'1.65rem', fontWeight:800,
                  background:'linear-gradient(135deg,#00e5ff 0%,#818cf8 55%,#a78bfa 100%)',
                  WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text',
                }}>Welcome to Infera</h1>
                <p style={{ margin:0, color:'rgba(140,195,215,0.62)', fontSize:'0.86rem' }}>
                  Sign in to your intelligent workspace
                </p>
              </div>

              {error && (
                <div className="lg-error" style={{
                  marginBottom:'14px', padding:'9px 14px', borderRadius:'8px',
                  background:'rgba(239,68,68,0.1)', border:'1px solid rgba(239,68,68,0.22)',
                  color:'#fca5a5', fontSize:'0.84rem', textAlign:'center',
                  position:'relative', zIndex:1,
                }}>{error}</div>
              )}

              <form onSubmit={handleLogin} style={{ display:'flex', flexDirection:'column', gap:'16px', position:'relative', zIndex:1 }}>
                <div>
                  <label className="lg-label" htmlFor="login-email">Email Address</label>
                  <input
                    id="login-email" type="email" autoComplete="email"
                    value={email} onChange={e => setEmail(e.target.value)}
                    required placeholder="you@example.com"
                    className="lg-input"
                  />
                </div>
                <div>
                  <label className="lg-label" htmlFor="login-password">Password</label>
                  <div className="lg-pw-wrap">
                    <input
                      id="login-password" type={showPass ? 'text' : 'password'} autoComplete="current-password"
                      value={password} onChange={e => setPassword(e.target.value)}
                      required placeholder="&#8226;&#8226;&#8226;&#8226;&#8226;&#8226;&#8226;&#8226;"
                      className="lg-input"
                    />
                    <button type="button" className="lg-eye" tabIndex={-1}
                      onClick={() => setShowPass(v => !v)}
                      aria-label={showPass ? 'Hide password' : 'Show password'}>
                      {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>
                <div style={{ marginTop:'6px', display:'flex', flexDirection:'column', gap:'8px' }}>
                  <button id="login-submit" type="submit" disabled={loading}
                    className={`lg-btn${clicked ? ' lg-btn-click' : ''}`}>
                    {loading ? (
                      <span style={{ display:'inline-flex', alignItems:'center', gap:'8px' }}>
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
                          style={{ animation:'spin 0.75s linear infinite' }}>
                          <path d="M21 12a9 9 0 11-6.22-8.56" strokeLinecap="round" />
                        </svg>
                        Authenticating...
                      </span>
                    ) : 'Sign In'}
                  </button>

                  <button 
                    type="button" 
                    onClick={handleDemoLogin} 
                    disabled={loading}
                    style={{
                      background: 'rgba(0, 229, 255, 0.08)',
                      border: '1px solid rgba(0, 229, 255, 0.3)',
                      color: '#00e5ff',
                      borderRadius: '8px',
                      padding: '8px 14px',
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px'
                    }}
                    onMouseEnter={e => { e.currentTarget.style.background = 'rgba(0, 229, 255, 0.16)'; }}
                    onMouseLeave={e => { e.currentTarget.style.background = 'rgba(0, 229, 255, 0.08)'; }}
                  >
                    ⚡ Quick Demo Sign-In (admin@infera.ai)
                  </button>
                </div>
              </form>

              <div style={{ marginTop:'20px', textAlign:'center', fontSize:'0.84rem', color:'rgba(140,195,215,0.5)', position:'relative', zIndex:1 }}>
                Don't have an account?{' '}
                <Link href="/signup" style={{ color:'#00e5ff', textDecoration:'none', fontWeight:600 }}
                  onMouseEnter={e => (e.currentTarget.style.textShadow='0 0 10px rgba(0,229,255,0.65)')}
                  onMouseLeave={e => (e.currentTarget.style.textShadow='none')}>
                  Sign up
                </Link>
              </div>
              <div style={{ marginTop:'18px', textAlign:'center', position:'relative', zIndex:1 }}>
                <span style={{ fontSize:'0.62rem', letterSpacing:'0.12em', textTransform:'uppercase', color:'rgba(0,229,255,0.22)' }}>
                  INFERA · INTELLIGENCE v1.0
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
