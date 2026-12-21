'use client';

import React, { useState, useEffect } from 'react';
import { 
  Eye, 
  Layers, 
  HelpCircle, 
  CheckCircle2, 
  Loader2, 
  Sparkles, 
  Maximize2,
  Table,
  FileText,
  Image as ImageIcon,
  Compass
} from 'lucide-react';
import { getOCRRegions, askVisualEvidence, OCRRegionData } from '@/lib/api';

interface OCREvidenceViewerProps {
  documentId: string;
  pageCount: number;
  initialPage?: number;
}

export function OCREvidenceViewer({ documentId, pageCount = 1, initialPage = 1 }: OCREvidenceViewerProps) {
  const [currentPage, setCurrentPage] = useState<number>(initialPage);
  const [regions, setRegions] = useState<OCRRegionData[]>([]);
  const [selectedRegion, setSelectedRegion] = useState<OCRRegionData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  
  // Visual Q&A
  const [question, setQuestion] = useState<string>('');
  const [asking, setAsking] = useState<boolean>(false);
  const [answer, setAnswer] = useState<{ answer: string; evidence: string[] } | null>(null);

  useEffect(() => {
    loadRegions(currentPage);
  }, [documentId, currentPage]);

  const loadRegions = async (page: number) => {
    setLoading(true);
    try {
      const data = await getOCRRegions(documentId, page);
      setRegions(data || []);
      if (data && data.length > 0) {
        setSelectedRegion(data[0]);
      } else {
        setSelectedRegion(null);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAskQuestion = async () => {
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await askVisualEvidence(documentId, question, currentPage);
      if (res) {
        setAnswer({
          answer: res.answer,
          evidence: res.evidence_snippets || []
        });
      }
    } catch (err) {
      console.error(err);
    } finally {
      setAsking(false);
    }
  };

  const getRegionColor = (type: string, isSelected: boolean) => {
    if (isSelected) return 'border-cyan-400 bg-cyan-400/20 shadow-[0_0_15px_rgba(6,182,212,0.4)]';
    switch (type.toLowerCase()) {
      case 'table':
        return 'border-emerald-500/60 bg-emerald-500/10 hover:border-emerald-400';
      case 'diagram':
      case 'image':
        return 'border-purple-500/60 bg-purple-500/10 hover:border-purple-400';
      case 'heading':
        return 'border-amber-500/60 bg-amber-500/10 hover:border-amber-400';
      default:
        return 'border-cyan-500/30 bg-cyan-500/5 hover:border-cyan-400/60';
    }
  };

  return (
    <div className="bg-[#0b101d] border border-cyan-500/20 rounded-2xl p-6 space-y-6 shadow-2xl">
      {/* Top Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono tracking-wider uppercase">
            <Eye className="w-4 h-4" />
            <span>Spatial OCR & Evidence Grounding</span>
          </div>
          <h3 className="text-base font-bold text-white mt-1">
            Visual Region Inspector
          </h3>
        </div>

        {/* Page Stepper */}
        {pageCount > 1 && (
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 rounded-lg p-1 text-xs">
            <button
              onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
              disabled={currentPage <= 1}
              className="px-2 py-0.5 rounded text-slate-300 hover:text-white disabled:opacity-30"
            >
              Prev
            </button>
            <span className="text-slate-400 font-mono text-[11px]">
              Page {currentPage} of {pageCount}
            </span>
            <button
              onClick={() => setCurrentPage(prev => Math.min(prev + 1, pageCount))}
              disabled={currentPage >= pageCount}
              className="px-2 py-0.5 rounded text-slate-300 hover:text-white disabled:opacity-30"
            >
              Next
            </button>
          </div>
        )}
      </div>

      {/* Visual Canvas & Inspector Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        
        {/* Left 3 Cols: Normalized Spatial Region Canvas */}
        <div className="lg:col-span-3 space-y-3">
          <div className="flex items-center justify-between text-xs text-slate-400 px-1">
            <span>Spatial Layout View (Normalized Coordinates)</span>
            <div className="flex items-center gap-3 text-[10px] font-mono">
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded bg-cyan-400 inline-block" /> Text</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded bg-emerald-400 inline-block" /> Table</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded bg-purple-400 inline-block" /> Diagram</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded bg-amber-400 inline-block" /> Heading</span>
            </div>
          </div>

          <div className="relative aspect-[3/4] w-full bg-[#050811] border border-slate-800 rounded-xl overflow-hidden p-4">
            {loading ? (
              <div className="w-full h-full flex flex-col items-center justify-center space-y-2">
                <Loader2 className="w-6 h-6 text-cyan-400 animate-spin" />
                <span className="text-xs text-slate-500 font-mono">Loading spatial bounding boxes...</span>
              </div>
            ) : regions.length > 0 ? (
              regions.map((r) => {
                const isSelected = selectedRegion?.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => setSelectedRegion(r)}
                    className={`absolute border rounded cursor-pointer transition-all duration-200 z-10 flex items-start p-1 overflow-hidden ${getRegionColor(r.region_type, isSelected)}`}
                    style={{
                      left: `${r.x * 100}%`,
                      top: `${r.y * 100}%`,
                      width: `${r.width * 100}%`,
                      height: `${r.height * 100}%`,
                    }}
                    title={`${r.region_type.toUpperCase()} (${Math.round(r.confidence * 100)}% conf)`}
                  >
                    <span className="text-[9px] font-mono tracking-tighter opacity-80 truncate text-slate-200">
                      {r.region_type}
                    </span>
                  </div>
                );
              })
            ) : (
              <div className="w-full h-full flex flex-col items-center justify-center p-6 text-center text-slate-500 text-xs">
                <FileText className="w-8 h-8 opacity-40 mb-2" />
                <span>No spatial bounding boxes detected on this page.</span>
              </div>
            )}
          </div>
        </div>

        {/* Right 2 Cols: Region Inspector & Visual Q&A */}
        <div className="lg:col-span-2 space-y-5">
          
          {/* Selected Region Card */}
          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-white">Region Details</span>
              {selectedRegion && (
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 uppercase">
                  {selectedRegion.region_type} • {Math.round(selectedRegion.confidence * 100)}%
                </span>
              )}
            </div>

            {selectedRegion ? (
              <div className="space-y-2">
                <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800/80 text-xs text-slate-300 leading-relaxed max-h-40 overflow-y-auto whitespace-pre-wrap font-mono text-[11px]">
                  {selectedRegion.text}
                </div>
                <div className="flex items-center justify-between text-[10px] font-mono text-slate-500">
                  <span>Bounds: x:{selectedRegion.x}, y:{selectedRegion.y}</span>
                  <span>w:{selectedRegion.width}, h:{selectedRegion.height}</span>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500 italic">Click on any region on the canvas to inspect its extracted text.</p>
            )}
          </div>

          {/* Visual Q&A Tool */}
          <div className="p-4 rounded-xl bg-[#070b12] border border-cyan-500/20 space-y-3">
            <div className="flex items-center gap-1.5 text-xs font-bold text-white">
              <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
              <span>Ask Visual Assistant</span>
            </div>

            <div className="space-y-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleAskQuestion()}
                placeholder="Ask about a chart, table, or clause on this page..."
                className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
              <button
                onClick={handleAskQuestion}
                disabled={asking || !question.trim()}
                className="w-full bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-bold px-3 py-1.5 rounded-lg text-xs transition flex items-center justify-center gap-2"
              >
                {asking ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <HelpCircle className="w-3.5 h-3.5" />}
                <span>Explain Page Visuals</span>
              </button>
            </div>

            {answer && (
              <div className="p-3 rounded-lg bg-slate-900/90 border border-cyan-500/30 text-xs text-slate-300 space-y-2 mt-2">
                <p className="leading-relaxed">{answer.answer}</p>
                {answer.evidence && answer.evidence.length > 0 && (
                  <div className="pt-2 border-t border-slate-800/80 space-y-1">
                    <span className="text-[10px] font-mono text-cyan-400 uppercase">Supporting Regions:</span>
                    {answer.evidence.map((ev, idx) => (
                      <p key={idx} className="text-[11px] text-slate-400 italic truncate">
                        • {ev}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

        </div>
      </div>
    </div>
  );
}
