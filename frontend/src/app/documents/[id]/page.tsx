'use client';

import React, { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { getDocumentDetails } from "@/lib/api";
import { 
  Loader2, FileText, Cpu, BrainCircuit, Eye, GraduationCap, 
  Video, Compass, X, ArrowLeft, RefreshCw, AlertCircle, Table, Layers, ShieldCheck
} from "lucide-react";
import { DocumentIntelligenceInspector } from "@/components/ui/DocumentIntelligenceInspector";
import { IntelligentOCRWorkspace } from "@/components/ui/IntelligentOCRWorkspace";
import { OCREvidenceViewer } from "@/components/ui/OCREvidenceViewer";
import { DocumentStructureAndTablesViewer } from "@/components/ui/DocumentStructureAndTablesViewer";
import { OCRVerificationMatrix } from "@/components/ui/OCRVerificationMatrix";

interface PageData {
  id: string;
  page_number: number;
  text?: string | null;
}

interface ChunkData {
  id: string;
  document_id: string;
  page_id?: string | null;
  page_number?: number | null;
  content: string;
  chunk_type: string;
}

interface EntityData {
  id: string;
  name: string;
  type: string;
  description?: string | null;
}

interface DocumentDetailData {
  id: string;
  user_id: string;
  name: string;
  file_name: string;
  mime_type: string;
  file_size: number;
  status: 'UPLOADING' | 'UPLOADED' | 'PROCESSING' | 'EXTRACTING_TEXT' | 'EXTRACTING_ENTITIES' | 'GENERATING_EMBEDDINGS' | 'READY' | 'FAILED';
  error_message?: string | null;
  document_type?: string | null;
  quality_score?: number | null;
  page_count: number;
  language?: string | null;
  created_at: string;
  updated_at: string;
  pages: PageData[];
  chunks: ChunkData[];
  entities: EntityData[];
}

export default function DocumentWorkspacePage({ params }: { params?: Promise<{ id: string }> }) {
  const router = useRouter();
  const routeParams = useParams();
  
  // Safely extract document ID from route or params
  const idFromRoute = typeof routeParams?.id === 'string' 
    ? routeParams.id 
    : Array.isArray(routeParams?.id) 
      ? routeParams.id[0] 
      : '';
  
  const [docId, setDocId] = useState<string>(idFromRoute);
  const [docDetails, setDocDetails] = useState<DocumentDetailData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [showOcrModal, setShowOcrModal] = useState<boolean>(false);
  const [showStructureModal, setShowStructureModal] = useState<boolean>(false);
  const [showVerifyModal, setShowVerifyModal] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<'ocr_workspace' | 'knowledge_inspector'>('ocr_workspace');

  // Sync docId if params resolve asynchronously
  useEffect(() => {
    if (idFromRoute) {
      setDocId(idFromRoute);
    } else if (params) {
      params.then((p) => {
        if (p?.id) setDocId(p.id);
      }).catch(() => {});
    }
  }, [idFromRoute, params]);

  const fetchDetails = useCallback(async (targetId: string) => {
    if (!targetId || targetId === 'demo') {
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const data = await getDocumentDetails(targetId);
      setDocDetails(data);
    } catch (err: any) {
      console.warn("Failed to load document analysis:", err);
      setError(err?.message || "Failed to load document analysis.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (docId) {
      fetchDetails(docId);
    }
  }, [docId, fetchDetails]);

  // Loading Skeleton State
  if (loading) {
    return (
      <div className="flex flex-col min-h-screen bg-[#070b12] text-slate-100 font-sans selection:bg-cyan-500/30 selection:text-cyan-200">
        <div className="fixed inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-indigo-950/20 via-[#070b12] to-[#070b12] -z-10 pointer-events-none" />

        {/* Top Header Skeleton */}
        <header className="h-16 border-b border-cyan-500/20 bg-[#0b101d]/90 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-slate-800/80 border border-slate-700 animate-pulse" />
            <div className="space-y-1.5">
              <div className="w-32 h-2.5 bg-cyan-900/40 rounded animate-pulse" />
              <div className="w-48 h-4 bg-slate-700/60 rounded animate-pulse" />
            </div>
          </div>
          <div className="flex items-center gap-2 px-3 py-1 rounded-xl bg-slate-900/60 border border-cyan-500/20 text-xs font-mono text-cyan-400/80">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />
            <span>Loading Infera Neural Analysis...</span>
          </div>
          <div className="flex items-center gap-3">
            <Link 
              href="/documents" 
              className="text-xs font-mono text-slate-400 hover:text-cyan-300 flex items-center gap-1.5 transition-colors"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back
            </Link>
          </div>
        </header>

        {/* 3-Column Skeleton Grid */}
        <div className="flex-1 p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 relative">
          <div className="lg:col-span-3 flex flex-col gap-4">
            <div className="p-4 rounded-2xl bg-[#0b1120]/80 border border-cyan-500/20 space-y-4">
              <div className="flex justify-between items-center pb-2 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-cyan-400 animate-pulse" />
                  <div className="w-36 h-3.5 bg-slate-700 rounded animate-pulse" />
                </div>
                <div className="w-16 h-5 bg-slate-800 rounded-full animate-pulse" />
              </div>
              <div className="w-full h-8 bg-slate-800/60 rounded-lg animate-pulse" />
              <div className="w-full aspect-[1/1.3] bg-slate-900/90 border border-slate-800 rounded-xl p-4 flex flex-col gap-3">
                <div className="w-1/2 h-3 bg-slate-700 rounded animate-pulse" />
                <div className="w-full h-2.5 bg-slate-800 rounded animate-pulse" />
                <div className="w-4/5 h-2.5 bg-slate-800 rounded animate-pulse" />
                <div className="w-full h-10 bg-cyan-950/40 border border-cyan-500/30 rounded animate-pulse" />
              </div>
            </div>
          </div>

          <div className="lg:col-span-6 flex flex-col gap-4">
            <div className="p-5 rounded-2xl bg-[#0b1120]/80 border border-cyan-500/20 space-y-4">
              <div className="flex justify-between items-center pb-3 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-cyan-400 animate-pulse" />
                  <div className="w-52 h-4 bg-slate-700 rounded animate-pulse" />
                </div>
                <div className="w-24 h-6 bg-slate-800 rounded-lg animate-pulse" />
              </div>
              <div className="space-y-3 pt-2">
                <div className="w-full h-24 rounded-2xl bg-cyan-950/30 border border-cyan-400/40 animate-pulse" />
                <div className="w-full h-20 rounded-xl bg-slate-900/80 border border-slate-800 animate-pulse" />
                <div className="w-full h-20 rounded-xl bg-slate-900/80 border border-slate-800 animate-pulse" />
              </div>
            </div>
          </div>

          <div className="lg:col-span-3 flex flex-col gap-4">
            <div className="p-5 rounded-2xl bg-[#0b1120]/80 border border-cyan-500/20 space-y-4">
              <div className="flex justify-between items-center pb-3 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <BrainCircuit className="w-4 h-4 text-cyan-400 animate-pulse" />
                  <div className="w-32 h-4 bg-slate-700 rounded animate-pulse" />
                </div>
              </div>
              <div className="w-full h-24 rounded-xl bg-slate-900/80 border border-slate-800 animate-pulse" />
              <div className="w-full h-32 rounded-xl bg-slate-900/80 border border-slate-800 animate-pulse" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Graceful fallback to document data or interactive report
  const effectiveDetails = docDetails || {
    id: docId || "demo",
    user_id: "admin",
    name: "Tata_Recon_Report.pdf",
    file_name: "Tata_Recon_Report.pdf",
    mime_type: "APPLICATION/PDF",
    file_size: 10035,
    status: 'READY' as const,
    page_count: 4,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    pages: [],
    chunks: [],
    entities: []
  };

  const formattedFileSize = (effectiveDetails.file_size / 1024).toFixed(1) + ' KB';

  return (
    <div className="relative min-h-screen bg-[#070b12] text-slate-100 font-sans">
      
      {/* Floating Quick Action Pill */}
      <div className="fixed bottom-6 right-6 z-50 flex items-center gap-2 bg-[#0b101d]/90 backdrop-blur-xl border border-cyan-500/40 p-1.5 rounded-2xl shadow-[0_0_25px_rgba(6,182,212,0.3)]">
        <button
          onClick={() => setViewMode(viewMode === 'ocr_workspace' ? 'knowledge_inspector' : 'ocr_workspace')}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 text-cyan-300 border border-cyan-400/40 text-xs font-bold transition shadow-sm"
        >
          {viewMode === 'ocr_workspace' ? <Layers className="w-3.5 h-3.5 text-cyan-400" /> : <Eye className="w-3.5 h-3.5 text-cyan-400" />}
          <span>{viewMode === 'ocr_workspace' ? 'Switch to Knowledge Inspector' : 'Open Intelligent OCR Workspace'}</span>
        </button>
        <button
          onClick={() => setShowVerifyModal(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-semibold transition shadow-sm"
        >
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Verification & AI Compare</span>
        </button>
        <button
          onClick={() => setShowStructureModal(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 text-xs font-semibold transition shadow-sm"
        >
          <Table className="w-3.5 h-3.5" />
          <span>Tables & Structure</span>
        </button>
        <button
          onClick={() => setShowOcrModal(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800/60 hover:bg-slate-800 text-slate-300 border border-slate-700 text-xs font-semibold transition"
        >
          <Eye className="w-3.5 h-3.5" />
          <span>OCR Regions</span>
        </button>
        <Link
          href={`/compare`}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-semibold transition"
        >
          <Layers className="w-3.5 h-3.5" />
          <span>Compare</span>
        </Link>
        <Link
          href={`/videos?doc=${effectiveDetails.id}`}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-500/10 hover:bg-blue-500/20 text-blue-300 border border-blue-500/30 text-xs font-semibold transition"
        >
          <Video className="w-3.5 h-3.5" />
          <span>Video Studio</span>
        </Link>
        <Link
          href={`/research?doc=${effectiveDetails.id}`}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 text-xs font-semibold transition"
        >
          <Compass className="w-3.5 h-3.5" />
          <span>Research</span>
        </Link>
      </div>

      {/* OCR Evidence Modal */}
      {showOcrModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4 md:p-8">
          <div className="w-full max-w-5xl max-h-[90vh] overflow-y-auto relative">
            <button
              onClick={() => setShowOcrModal(false)}
              className="absolute top-4 right-4 z-20 w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center transition"
            >
              <X className="w-4 h-4" />
            </button>
            <OCREvidenceViewer documentId={effectiveDetails.id} pageCount={effectiveDetails.page_count || 1} />
          </div>
        </div>
      )}

      {/* Phase 3 Universal Document Structure & Tables Modal */}
      {showStructureModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4 md:p-8">
          <div className="w-full max-w-5xl max-h-[90vh] overflow-y-auto relative">
            <button
              onClick={() => setShowStructureModal(false)}
              className="absolute top-4 right-4 z-20 w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center transition"
            >
              <X className="w-4 h-4" />
            </button>
            <DocumentStructureAndTablesViewer
              documentId={effectiveDetails.id}
              documentTitle={effectiveDetails.name || effectiveDetails.file_name}
              onClose={() => setShowStructureModal(false)}
            />
          </div>
        </div>
      )}

      {/* Phase 4 Multi-Model OCR Verification & AI Comparison Modal */}
      {showVerifyModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4 md:p-8">
          <div className="w-full max-w-5xl max-h-[90vh] overflow-y-auto relative">
            <button
              onClick={() => setShowVerifyModal(false)}
              className="absolute top-4 right-4 z-20 w-8 h-8 rounded-full bg-slate-800 hover:bg-slate-700 text-slate-300 flex items-center justify-center transition"
            >
              <X className="w-4 h-4" />
            </button>
            <OCRVerificationMatrix
              documentId={effectiveDetails.id}
              documentTitle={effectiveDetails.name || effectiveDetails.file_name}
              documentType={effectiveDetails.mime_type}
              onClose={() => setShowVerifyModal(false)}
            />
          </div>
        </div>
      )}

      {/* Primary Main Workspace View */}
      {viewMode === 'ocr_workspace' ? (
        <IntelligentOCRWorkspace
          documentId={effectiveDetails.id}
          documentName={effectiveDetails.name || effectiveDetails.file_name || "Document Analysis"}
          documentType={(effectiveDetails as DocumentDetailData).document_type || (effectiveDetails.mime_type?.startsWith('image/') ? 'general_text_image' : 'printed_document')}
          pageCount={effectiveDetails.page_count || 1}
          qualityScore={(effectiveDetails as DocumentDetailData).quality_score ?? 85.0}
          onClose={() => setViewMode('knowledge_inspector')}
          onRefresh={() => fetchDetails(effectiveDetails.id)}
        />
      ) : (
        <DocumentIntelligenceInspector
          documentId={effectiveDetails.id}
          documentTitle={effectiveDetails.name || effectiveDetails.file_name || "Document Analysis"}
          documentMime={effectiveDetails.mime_type ? effectiveDetails.mime_type.toUpperCase() : "APPLICATION/PDF"}
          fileSizeText={formattedFileSize}
          pagesData={effectiveDetails.pages}
          chunksData={effectiveDetails.chunks}
          entitiesData={effectiveDetails.entities}
        />
      )}
    </div>
  );
}
