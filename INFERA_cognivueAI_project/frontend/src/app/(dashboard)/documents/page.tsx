'use client';

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { FileText, ArrowRight, UploadCloud, Database, AlertCircle, Clock, CheckCircle2, Trash2 } from "lucide-react";
import { getDocuments, deleteDocument } from "@/lib/api";
import { ProcessingStepper } from "@/components/ui/ProcessingStepper";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const loadDocs = useCallback(async () => {
    try {
      const docs = await getDocuments();
      setDocuments(docs);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  const processingDocs = documents.filter((d: any) => d.status !== 'READY' && d.status !== 'FAILED');
  const readyOrFailedDocs = documents.filter((d: any) => d.status === 'READY' || d.status === 'FAILED');

  return (
    <div className="h-full flex flex-col gap-6">
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="text-micro text-cyan-400 mb-2 flex items-center gap-2 font-mono tracking-widest font-semibold">
            <Database className="w-3.5 h-3.5 text-cyan-400" /> WORKSPACE
          </div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Documents</h1>
        </div>
        <Link 
          href="/documents/upload" 
          className="flex items-center justify-center gap-2 bg-gradient-to-r from-cyan-400 to-blue-500 hover:from-cyan-300 hover:to-blue-400 text-slate-950 px-5 py-2.5 rounded-xl text-sm font-bold transition-all shadow-[0_0_20px_rgba(0,229,255,0.35)]"
        >
          <UploadCloud className="w-4 h-4" />
          Upload New Document
        </Link>
      </header>

      {/* Active Processing Steppers */}
      {processingDocs.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-xs font-mono font-bold uppercase tracking-widest text-cyan-400 flex items-center gap-2">
            <Clock className="w-4 h-4 text-cyan-400 animate-pulse" /> Active Pipelines ({processingDocs.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {processingDocs.map((doc: any) => (
              <ProcessingStepper 
                key={doc.id} 
                documentId={doc.id} 
                onComplete={loadDocs} 
              />
            ))}
          </div>
        </section>
      )}

      {/* Main Documents Grid */}
      {loading ? (
        <div className="flex flex-col items-center justify-center p-12 text-center h-[40vh]">
          <div className="w-8 h-8 border-4 border-cyan-400 border-t-transparent rounded-full animate-spin mb-4" />
          <h2 className="text-lg font-semibold text-white font-sans">Loading documents...</h2>
        </div>
      ) : documents.length === 0 ? (
        <div className="flex flex-col items-center justify-center p-12 text-center h-[40vh] ai-panel rounded-2xl bg-[#0d1824]/60 backdrop-blur-[20px] border border-cyan-500/20">
          <FileText className="w-16 h-16 text-slate-600 mb-4" />
          <h2 className="text-xl font-bold text-white mb-2 font-sans">No documents found</h2>
          <p className="text-sm text-slate-400 mb-6 max-w-md">
            Upload a document (PDF, TXT, PNG) to initiate automated text extraction, entity mining, and vector embeddings.
          </p>
          <Link 
            href="/documents/upload" 
            className="flex items-center justify-center gap-2 bg-gradient-to-r from-cyan-400 to-blue-500 text-slate-950 px-5 py-2.5 rounded-xl text-sm font-bold transition-all shadow-[0_0_15px_rgba(0,229,255,0.3)]"
          >
            <UploadCloud className="w-4 h-4" />
            Upload New Document
          </Link>
        </div>
      ) : (
        <section className="space-y-4">
          {processingDocs.length > 0 && (
            <h2 className="text-xs font-mono font-bold uppercase tracking-widest text-slate-400">
              Processed & Saved Documents ({readyOrFailedDocs.length})
            </h2>
          )}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {readyOrFailedDocs.map((doc: any) => (
              <Link key={doc.id} href={`/documents/${doc.id}`}>
                <GlassPanel className="p-6 hover:border-cyan-400/60 transition-all cursor-pointer group flex flex-col h-full relative overflow-hidden rounded-2xl bg-[#0d1824]/65 backdrop-blur-[20px] border border-cyan-500/20 shadow-xl">
                  <div className="flex items-start justify-between mb-4">
                    <div className="w-10 h-10 rounded-xl bg-cyan-500/15 border border-cyan-400/30 flex items-center justify-center text-cyan-400 group-hover:scale-110 transition-transform">
                      <FileText className="w-5 h-5" />
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-[10px] font-mono px-2.5 py-1 rounded-full border ${
                        doc.status === 'READY' 
                          ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' 
                          : 'bg-rose-500/10 border-rose-500/30 text-rose-400'
                      }`}>
                        {doc.status}
                      </span>
                      <button
                        onClick={async (e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          if (!confirm(`Are you sure you want to permanently delete "${doc.name}"?`)) return;
                          setDeletingId(doc.id);
                          await deleteDocument(doc.id);
                          await loadDocs();
                          setDeletingId(null);
                        }}
                        disabled={deletingId === doc.id}
                        className="w-7 h-7 rounded-lg bg-rose-500/10 hover:bg-rose-500/25 border border-rose-500/30 flex items-center justify-center text-rose-400 hover:text-rose-200 transition-all opacity-70 hover:opacity-100"
                        title="Delete document"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  <h3 className="font-semibold text-white mb-2 line-clamp-1 group-hover:text-cyan-300 transition-colors">
                    {doc.name}
                  </h3>

                  <div className="text-xs text-slate-400 mt-auto pt-4 flex items-center justify-between border-t border-slate-800/60">
                    <span>{(doc.file_size / 1024).toFixed(1)} KB</span>
                    <span className="flex items-center text-cyan-400 font-medium group-hover:translate-x-1 transition-transform">
                      Open Workspace <ArrowRight className="w-3.5 h-3.5 ml-1" />
                    </span>
                  </div>
                </GlassPanel>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
