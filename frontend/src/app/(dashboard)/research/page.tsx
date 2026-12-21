'use client';

import React, { useState, useEffect } from 'react';
import { 
  Compass, 
  Search, 
  Sparkles, 
  ExternalLink, 
  Play, 
  Clock, 
  Layers, 
  Loader2, 
  Film, 
  CheckCircle2, 
  BookOpen, 
  Video
} from 'lucide-react';
import Link from 'next/link';
import { 
  getDocuments, 
  searchResearchVideos, 
  getResearchStatus, 
  VideoRecommendation 
} from '@/lib/api';

export default function ResearchPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [searchTopic, setSearchTopic] = useState<string>('Contract Law and Liability');
  const [difficulty, setDifficulty] = useState<string>('all');
  const [loading, setLoading] = useState<boolean>(false);
  const [videos, setVideos] = useState<VideoRecommendation[]>([]);
  const [statusInfo, setStatusInfo] = useState<{ official_api_configured: boolean; provider_name: string } | null>(null);

  useEffect(() => {
    getDocuments().then((docs) => {
      setDocuments(docs || []);
      if (docs && docs.length > 0) {
        setSearchTopic(docs[0].name);
        handleSearch(docs[0].name, 'all');
      } else {
        handleSearch('Artificial Intelligence in Document Verification', 'all');
      }
    });

    getResearchStatus().then((st) => {
      if (st) setStatusInfo(st);
    });
  }, []);

  const handleSearch = async (topicToSearch?: string, diff?: string) => {
    const q = topicToSearch || searchTopic;
    if (!q.trim()) return;
    setLoading(true);
    try {
      const results = await searchResearchVideos(q, undefined, diff || difficulty);
      setVideos(results || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-8 bg-[#070b12] text-slate-100 font-sans min-h-screen">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* Header Banner */}
        <div className="relative overflow-hidden rounded-2xl border border-cyan-500/20 bg-gradient-to-r from-[#0b101d] via-[#0d1627] to-[#0b101d] p-6 md:p-8 backdrop-blur-xl shadow-2xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative z-10">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono tracking-wider uppercase">
                <Compass className="w-4 h-4" />
                <span>Concept-Grounded Video Intelligence</span>
              </div>
              <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white">
                Research & Video Recommendations
              </h1>
              <p className="text-sm text-slate-400 max-w-2xl">
                Discover verified, educational YouTube videos and reference material grounded in your documents' core topics, contractual terms, and technical architecture.
              </p>
            </div>

            {/* Provider Status Pill */}
            <div className="flex items-center gap-3 px-4 py-2.5 rounded-xl bg-slate-900/80 border border-slate-800 text-xs self-start md:self-auto">
              <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <div>
                <span className="text-slate-400 block text-[10px] uppercase font-mono">Engine</span>
                <span className="text-slate-200 font-semibold">{statusInfo?.provider_name || "Open Video Search (Zero-Key)"}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Search & Filter Bar */}
        <div className="flex flex-col md:flex-row items-center gap-4 bg-[#0b101d]/90 border border-slate-800 rounded-xl p-4 shadow-lg">
          <div className="relative flex-1 w-full">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
            <input 
              type="text"
              value={searchTopic}
              onChange={(e) => setSearchTopic(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="Search concepts, clause types, or legal principles..."
              className="w-full bg-slate-900/90 border border-slate-700/80 rounded-lg pl-10 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
            />
          </div>

          <div className="flex items-center gap-3 w-full md:w-auto">
            <select
              value={difficulty}
              onChange={(e) => {
                setDifficulty(e.target.value);
                handleSearch(searchTopic, e.target.value);
              }}
              className="bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-slate-300 focus:outline-none focus:border-cyan-500"
            >
              <option value="all">All Difficulties</option>
              <option value="beginner">Beginner Focus</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced (Deep Dive)</option>
            </select>

            <button
              onClick={() => handleSearch()}
              disabled={loading || !searchTopic.trim()}
              className="bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-slate-950 font-bold px-5 py-2 rounded-lg text-xs transition flex items-center gap-2 shadow-[0_0_15px_rgba(6,182,212,0.3)] shrink-0"
            >
              {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              <span>Find Videos</span>
            </button>
          </div>
        </div>

        {/* Quick Topic Chips from User Documents */}
        {documents.length > 0 && (
          <div className="flex items-center gap-2 flex-wrap text-xs text-slate-400">
            <span className="text-[11px] font-mono text-slate-500 uppercase">Document Concepts:</span>
            {documents.slice(0, 5).map((d) => (
              <button
                key={d.id}
                onClick={() => {
                  setSearchTopic(d.name);
                  handleSearch(d.name);
                }}
                className="px-3 py-1 rounded-full bg-slate-900 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-300 transition text-[11px]"
              >
                {d.name}
              </button>
            ))}
          </div>
        )}

        {/* Video Cards Grid */}
        {loading ? (
          <div className="flex flex-col items-center justify-center py-24 space-y-3">
            <Loader2 className="w-8 h-8 text-cyan-400 animate-spin" />
            <p className="text-xs text-slate-400 font-mono">Querying authentic video repository...</p>
          </div>
        ) : videos.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {videos.map((vid, idx) => (
              <div 
                key={idx}
                className="group rounded-2xl bg-[#0b101d] border border-slate-800 hover:border-cyan-500/40 transition-all duration-300 overflow-hidden flex flex-col justify-between shadow-xl"
              >
                <div>
                  {/* Thumbnail Container */}
                  <div className="relative aspect-video bg-slate-950 overflow-hidden">
                    <img 
                      src={vid.thumbnail_url || "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=600&auto=format&fit=crop&q=80"}
                      alt={vid.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition duration-500"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-transparent to-transparent" />
                    
                    {/* Play Badge */}
                    <a
                      href={vid.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition duration-300 bg-slate-950/40 backdrop-blur-[2px]"
                    >
                      <div className="w-12 h-12 rounded-full bg-cyan-500 text-slate-950 flex items-center justify-center shadow-lg">
                        <Play className="w-5 h-5 ml-0.5" />
                      </div>
                    </a>

                    {vid.duration && (
                      <span className="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-slate-950/90 text-slate-300 text-[10px] font-mono border border-slate-800">
                        {vid.duration}
                      </span>
                    )}
                  </div>

                  {/* Body Info */}
                  <div className="p-5 space-y-3">
                    <span className="text-[11px] font-mono text-cyan-400 tracking-wider uppercase block">
                      {vid.channel || "YouTube Educator"}
                    </span>
                    <h3 className="text-sm font-bold text-white line-clamp-2 group-hover:text-cyan-300 transition leading-snug">
                      {vid.title}
                    </h3>
                    {vid.relevance_explanation && (
                      <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                        {vid.relevance_explanation}
                      </p>
                    )}
                  </div>
                </div>

                {/* Card Footer Actions */}
                <div className="p-5 pt-0 border-t border-slate-800/60 flex items-center justify-between gap-2 mt-2">
                  <a
                    href={vid.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white transition font-medium"
                  >
                    <span>Watch on YouTube</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>

                  <Link
                    href={`/videos?topic=${encodeURIComponent(vid.title)}`}
                    className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 text-[11px] transition"
                  >
                    <Video className="w-3 h-3" />
                    <span>Create Video</span>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-20 bg-[#0b101d]/40 border border-dashed border-slate-800 rounded-2xl">
            <Compass className="w-12 h-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-base font-semibold text-slate-300 mb-1">No Video Recommendations Found</h3>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Try adjusting your query topic or select one of the document concept chips above.
            </p>
          </div>
        )}

      </div>
    </div>
  );
}
