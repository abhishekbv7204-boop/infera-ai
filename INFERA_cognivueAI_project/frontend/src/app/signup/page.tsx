'use client';
import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { GlassPanel } from '@/components/ui/GlassPanel';
import { Network } from 'lucide-react';

export default function SignupPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const router = useRouter();

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, name })
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Signup failed');
      }
      
      // Auto-login after signup
      const loginRes = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });
      if (!loginRes.ok) throw new Error('Login after signup failed');
      
      const data = await loginRes.json();
      document.cookie = `token=${data.access_token}; path=/; max-age=604800; SameSite=Lax`;
      localStorage.setItem('token', data.access_token);
      window.location.href = '/dashboard';
    } catch (err: any) {
      if (err.name === 'TypeError' || err.message?.includes('fetch')) {
        setError('Cannot connect to Infera backend server (http://localhost:8000). Please ensure the backend is running.');
      } else {
        setError(err.message || 'Signup failed');
      }
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#050A18] relative overflow-hidden">
      {/* Background Orbs */}
      <div className="absolute top-1/4 -right-32 w-[600px] h-[600px] bg-ai-primary/10 rounded-full blur-[150px] mix-blend-screen pointer-events-none"></div>
      <div className="absolute -bottom-32 -left-32 w-[600px] h-[600px] bg-ai-secondary/10 rounded-full blur-[150px] mix-blend-screen pointer-events-none"></div>
      
      <GlassPanel className="w-full max-w-md p-8 relative z-10 mx-4">
        <div className="flex flex-col items-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-ai-primary to-ai-secondary flex items-center justify-center mb-4">
            <Network className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Create Account</h1>
          <p className="text-ai-muted text-sm mt-2">Join Infera</p>
        </div>

        {error && <div className="mb-4 text-red-400 bg-red-400/10 p-3 rounded text-sm text-center border border-red-400/20">{error}</div>}

        <form onSubmit={handleSignup} className="flex flex-col gap-5">
          <div>
            <label className="text-sm font-medium text-ai-muted mb-1.5 block">Full Name</label>
            <input 
              type="text" 
              value={name}
              onChange={e => setName(e.target.value)}
              required
              className="w-full bg-[#0A1024]/50 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-ai-primary focus:ring-1 focus:ring-ai-primary transition-all"
              placeholder="Jane Doe"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-ai-muted mb-1.5 block">Email Address</label>
            <input 
              type="email" 
              value={email}
              onChange={e => setEmail(e.target.value)}
              required
              className="w-full bg-[#0A1024]/50 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-ai-primary focus:ring-1 focus:ring-ai-primary transition-all"
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-ai-muted mb-1.5 block">Password</label>
            <input 
              type="password" 
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
              minLength={6}
              className="w-full bg-[#0A1024]/50 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-ai-primary focus:ring-1 focus:ring-ai-primary transition-all"
              placeholder="••••••••"
            />
          </div>
          <button 
            type="submit" 
            className="w-full bg-ai-primary hover:bg-ai-primary/90 text-ai-bg font-bold py-3 rounded-lg mt-2 transition-all ai-glow"
          >
            Sign Up
          </button>
        </form>
        
        <div className="mt-6 text-center text-sm text-ai-muted">
          Already have an account? <Link href="/login" className="text-ai-primary hover:underline">Sign in</Link>
        </div>
      </GlassPanel>
    </div>
  );
}
