'use client';

import React, { useState, useEffect } from "react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { BookOpen, FileText, Plus, ArrowRightLeft, Loader2, AlertCircle, CheckCircle2, ChevronRight, Check } from "lucide-react";
import { getDocuments, compareDocuments } from "@/lib/api";

type Document = {
  id: string;
  name: string;
  status: string;
};

type ComparisonResult = {
  similarities: string[];
  differences: {
    topic: string;
    doc_a_value: string;
    doc_b_value: string;
    description: string;
    significance: string;
  }[];
  missing_information: {
    topic: string;
    missing_in: string;
    description: string;
  }[];
  important_clauses: {
    clause: string;
    doc_a_presence: string;
    doc_b_presence: string;
    description: string;
  }[];
  significant_discrepancies: string[];
};

export default function ComparePage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [docA, setDocA] = useState<Document | null>(null);
  const [docB, setDocB] = useState<Document | null>(null);
  const [isSelectingFor, setIsSelectingFor] = useState<'A' | 'B' | null>(null);
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ComparisonResult | null>(null);

  useEffect(() => {
    getDocuments().then(data => {
      const docs = Array.isArray(data) ? data : (data?.data || []);
      setDocuments(docs);
    }).catch(err => console.error(err));
  }, []);

  const handleCompare = async () => {
    if (!docA || !docB) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await compareDocuments([docA.id, docB.id]);
      if (res.success && res.data) {
        setResult(res.data);
      } else {
        setError(res.error?.detail || "Failed to compare documents.");
      }
    } catch (err) {
      setError("An unexpected error occurred during comparison.");
    } finally {
      setLoading(false);
    }
  };

  const renderSelectionModal = () => {
    if (!isSelectingFor) return null;
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
        <div className="bg-ai-surface-1 border border-ai-border rounded-2xl w-full max-w-lg shadow-2xl p-6 flex flex-col max-h-[80vh]">
          <h2 className="text-xl font-bold text-white mb-4">Select Document {isSelectingFor}</h2>
          <div className="flex-1 overflow-y-auto space-y-2">
            {documents.length === 0 ? (
              <p className="text-ai-muted text-center py-8">No documents available.</p>
            ) : documents.map(doc => (
              <div 
                key={doc.id}
                onClick={() => {
                  if (isSelectingFor === 'A') setDocA(doc);
                  if (isSelectingFor === 'B') setDocB(doc);
                  setIsSelectingFor(null);
                }}
                className={`p-4 rounded-xl border cursor-pointer transition-colors flex items-center justify-between ${
                  (docA?.id === doc.id || docB?.id === doc.id)
                    ? "bg-ai-primary/10 border-ai-primary/50 text-white" 
                    : "bg-ai-surface-2 border-ai-border text-ai-muted hover:border-ai-primary/30 hover:text-white"
                }`}
              >
                <div className="flex items-center gap-3">
                  <FileText className="w-5 h-5 text-ai-primary" />
                  <span className="font-medium">{doc.name}</span>
                </div>
                {(docA?.id === doc.id || docB?.id === doc.id) && <Check className="w-4 h-4 text-ai-primary" />}
              </div>
            ))}
          </div>
          <div className="mt-6 pt-4 border-t border-ai-border text-right">
            <button onClick={() => setIsSelectingFor(null)} className="px-4 py-2 text-sm text-ai-muted hover:text-white transition-colors">Cancel</button>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="h-full flex flex-col gap-6 relative overflow-y-auto pb-10">
      {renderSelectionModal()}
      
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 shrink-0">
        <div>
          <div className="text-micro text-ai-secondary mb-1 flex items-center gap-2">
            <BookOpen className="w-3 h-3" /> ANALYSIS
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Compare Documents</h1>
        </div>
        <button 
          onClick={handleCompare}
          disabled={!docA || !docB || loading}
          className="flex items-center gap-2 bg-ai-primary text-ai-bg hover:bg-ai-primary/90 disabled:opacity-50 px-5 py-2.5 rounded-lg text-sm font-bold transition-colors shadow-md"
        >
          {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing...</> : "Run Analysis"}
        </button>
      </header>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 text-red-400 p-4 rounded-xl flex items-center gap-3">
          <AlertCircle className="w-5 h-5" />
          {error}
        </div>
      )}

      {/* Document Selectors */}
      <div className="flex flex-col md:flex-row gap-6 shrink-0 relative">
        <GlassPanel onClick={() => setIsSelectingFor('A')} glow={docA ? "strong" : "subtle"} className={`flex-1 flex flex-col border-dashed border-2 hover:border-ai-primary/50 transition-colors group cursor-pointer relative overflow-hidden ${docA ? 'border-ai-primary/30 bg-ai-primary/5' : 'border-ai-border bg-ai-surface-1/30'}`}>
          <div className="p-6 text-center">
            {docA ? (
              <div className="flex flex-col items-center justify-center">
                 <div className="w-12 h-12 rounded-full bg-ai-primary/20 flex items-center justify-center text-ai-primary mb-3">
                   <FileText className="w-6 h-6" />
                 </div>
                 <h3 className="text-lg font-bold text-white truncate max-w-full px-4">{docA.name}</h3>
                 <p className="text-xs text-ai-muted mt-1 uppercase tracking-widest">Document A</p>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center text-ai-muted group-hover:text-ai-primary transition-colors">
                <Plus className="w-8 h-8 mb-2" />
                <span className="font-medium text-white">Select Primary Document</span>
              </div>
            )}
          </div>
        </GlassPanel>

        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-20 hidden md:flex items-center justify-center pointer-events-none">
          <div className="w-10 h-10 rounded-full bg-ai-surface-3 border border-ai-border flex items-center justify-center text-ai-muted shadow-lg">
            <ArrowRightLeft className="w-4 h-4 text-ai-secondary" />
          </div>
        </div>

        <GlassPanel onClick={() => setIsSelectingFor('B')} glow={docB ? "strong" : "subtle"} className={`flex-1 flex flex-col border-dashed border-2 hover:border-ai-secondary/50 transition-colors group cursor-pointer relative overflow-hidden ${docB ? 'border-ai-secondary/30 bg-ai-secondary/5' : 'border-ai-border bg-ai-surface-1/30'}`}>
          <div className="p-6 text-center">
            {docB ? (
              <div className="flex flex-col items-center justify-center">
                 <div className="w-12 h-12 rounded-full bg-ai-secondary/20 flex items-center justify-center text-ai-secondary mb-3">
                   <FileText className="w-6 h-6" />
                 </div>
                 <h3 className="text-lg font-bold text-white truncate max-w-full px-4">{docB.name}</h3>
                 <p className="text-xs text-ai-muted mt-1 uppercase tracking-widest">Document B</p>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center text-ai-muted group-hover:text-ai-secondary transition-colors">
                <Plus className="w-8 h-8 mb-2" />
                <span className="font-medium text-white">Select Secondary Document</span>
              </div>
            )}
          </div>
        </GlassPanel>
      </div>

      {/* Results View */}
      {result && (
        <div className="mt-4 flex flex-col gap-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
          
          {/* Differences Matrix */}
          <div>
            <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
              <ArrowRightLeft className="w-5 h-5 text-ai-primary" /> Key Differences
            </h2>
            <div className="bg-ai-surface-1 border border-ai-border rounded-2xl overflow-hidden shadow-lg">
              {Array.isArray(result.differences) && result.differences.length > 0 ? (
                result.differences.map((diff, idx) => (
                  <div key={idx} className="border-b border-ai-border last:border-0 p-5 flex flex-col lg:flex-row gap-6 hover:bg-ai-surface-2/50 transition-colors">
                    <div className="w-full lg:w-1/4 shrink-0">
                       <div className="text-xs uppercase tracking-widest text-ai-primary font-bold mb-1">{diff.topic || 'General Difference'}</div>
                       <div className="text-sm text-ai-muted">{diff.description}</div>
                       <div className="mt-3 inline-block bg-ai-surface-3 text-white text-[10px] px-2 py-1 rounded-md font-mono border border-ai-border">
                         Impact: {diff.significance || 'Informational'}
                       </div>
                    </div>
                    <div className="w-full lg:w-3/4 flex flex-col md:flex-row gap-4">
                       <div className="flex-1 bg-ai-bg border border-ai-border rounded-xl p-4 relative">
                          <div className="absolute top-0 right-0 px-2 py-1 bg-ai-surface-2 text-[10px] text-ai-muted rounded-bl-lg font-mono uppercase">Doc A</div>
                          <div className="text-sm font-medium text-white mt-2">{diff.doc_a_value || '-'}</div>
                       </div>
                       <div className="flex-1 bg-ai-bg border border-ai-secondary/30 rounded-xl p-4 relative ai-glow">
                          <div className="absolute top-0 right-0 px-2 py-1 bg-ai-secondary/20 text-[10px] text-ai-secondary font-bold rounded-bl-lg font-mono uppercase">Doc B</div>
                          <div className="text-sm font-medium text-white mt-2">{diff.doc_b_value || '-'}</div>
                       </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-6 text-sm text-ai-muted">No structural differences detected between the selected documents.</div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Missing Information */}
            <GlassPanel className="p-6">
              <h2 className="text-lg font-bold text-white mb-4 text-ai-secondary">Missing Information</h2>
              {!Array.isArray(result.missing_information) || result.missing_information.length === 0 ? (
                <p className="text-sm text-ai-muted">No missing information detected.</p>
              ) : (
                <ul className="space-y-4">
                  {result.missing_information.map((item, idx) => (
                    <li key={idx} className="text-sm text-white">
                      <strong className="text-ai-secondary block mb-1">{item.topic} (Missing in: {item.missing_in})</strong>
                      <span className="text-ai-muted">{item.description}</span>
                    </li>
                  ))}
                </ul>
              )}
            </GlassPanel>

            {/* Important Clauses */}
            <GlassPanel className="p-6">
              <h2 className="text-lg font-bold text-white mb-4 text-ai-primary">Important Clauses</h2>
              {!Array.isArray(result.important_clauses) || result.important_clauses.length === 0 ? (
                <p className="text-sm text-ai-muted">No specific clauses detected.</p>
              ) : (
                <ul className="space-y-4">
                  {result.important_clauses.map((item, idx) => (
                    <li key={idx} className="text-sm text-white">
                      <strong className="block mb-1">{item.clause}</strong>
                      <span className="text-ai-muted">{item.description}</span>
                      <div className="flex gap-2 mt-2 text-xs">
                        <span className="bg-ai-surface-2 px-2 py-1 rounded border border-ai-border">A: {item.doc_a_presence}</span>
                        <span className="bg-ai-surface-2 px-2 py-1 rounded border border-ai-border">B: {item.doc_b_presence}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </GlassPanel>
          </div>

          {/* Similarities & Discrepancies */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <GlassPanel className="p-6 bg-ai-primary/5 border-ai-primary/20">
              <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-ai-primary" /> Key Similarities
              </h2>
              <ul className="space-y-3">
                {Array.isArray(result.similarities) && result.similarities.length > 0 ? (
                  result.similarities.map((item, idx) => (
                    <li key={idx} className="text-sm text-ai-muted flex items-start gap-2">
                      <ChevronRight className="w-4 h-4 text-ai-primary shrink-0 mt-0.5" />
                      <span>{item}</span>
                    </li>
                  ))
                ) : (
                  <li className="text-sm text-ai-muted">No high-level similarities identified.</li>
                )}
              </ul>
            </GlassPanel>

            <GlassPanel className="p-6 bg-red-500/5 border-red-500/20">
              <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
                <AlertCircle className="w-5 h-5 text-red-400" /> Significant Discrepancies
              </h2>
              <ul className="space-y-3">
                {!Array.isArray(result.significant_discrepancies) || result.significant_discrepancies.length === 0 ? (
                  <li className="text-sm text-ai-muted">No significant discrepancies detected.</li>
                ) : (
                  result.significant_discrepancies.map((item, idx) => (
                    <li key={idx} className="text-sm text-ai-muted flex items-start gap-2">
                      <ChevronRight className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                      <span>{item}</span>
                    </li>
                  ))
                )}
              </ul>
            </GlassPanel>
          </div>

        </div>
      )}

    </div>
  );
}
