'use client';

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  CheckCircle2, 
  Loader2, 
  AlertCircle, 
  RefreshCw, 
  FileText, 
  Database, 
  Network, 
  Sparkles 
} from 'lucide-react';
import { getDocumentStatus, retryDocumentProcessing } from '@/lib/api';

export interface DocumentStatusData {
  document_id: string;
  file_name: string;
  status: 'UPLOADING' | 'UPLOADED' | 'PROCESSING' | 'EXTRACTING_TEXT' | 'EXTRACTING_ENTITIES' | 'GENERATING_EMBEDDINGS' | 'READY' | 'FAILED';
  progress: number;
  message: string;
  error_message?: string | null;
  created_at?: string;
}

interface ProcessingStepperProps {
  documentId: string;
  initialStatus?: DocumentStatusData | null;
  onComplete?: () => void;
  className?: string;
}

const STAGES = [
  { key: 'EXTRACTING_TEXT', label: 'Extracting text & pages', icon: FileText },
  { key: 'EXTRACTING_ENTITIES', label: 'Mining knowledge entities', icon: Network },
  { key: 'GENERATING_EMBEDDINGS', label: 'Generating vector embeddings', icon: Database },
  { key: 'READY', label: 'Ready for analysis', icon: Sparkles },
];

export function ProcessingStepper({
  documentId,
  initialStatus = null,
  onComplete,
  className = '',
}: ProcessingStepperProps) {
  const [statusData, setStatusData] = useState<DocumentStatusData | null>(initialStatus);
  const [retrying, setRetrying] = useState(false);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onCompleteRef.current = onComplete;
  }, [onComplete]);

  const fetchStatus = useCallback(async () => {
    if (!documentId) return;
    const res = await getDocumentStatus(documentId);
    if (res) {
      setStatusData(res);
      if (res.status === 'READY' && onCompleteRef.current) {
        onCompleteRef.current();
      }
    }
  }, [documentId]);

  useEffect(() => {
    let isSubscribed = true;
    (async () => {
      if (!documentId) return;
      const res = await getDocumentStatus(documentId);
      if (isSubscribed && res) {
        setStatusData(res);
        if (res.status === 'READY' && onCompleteRef.current) {
          onCompleteRef.current();
        }
      }
    })();

    // Auto polling every 2 seconds (bounded to avoid endless polling on orphaned uploads)
    let pollCount = 0;
    const interval = setInterval(() => {
      pollCount += 1;
      if (statusData?.status === 'READY' || statusData?.status === 'FAILED' || pollCount >= 90) {
        clearInterval(interval);
        return;
      }
      fetchStatus();
    }, 2000);

    return () => {
      isSubscribed = false;
      clearInterval(interval);
    };
  }, [fetchStatus, statusData?.status]);

  const handleRetry = async () => {
    setRetrying(true);
    const res = await retryDocumentProcessing(documentId);
    if (res) {
      setStatusData(res);
    }
    setRetrying(false);
  };

  if (!statusData) {
    return (
      <div className={`ai-panel p-6 bg-[#0d1824]/65 backdrop-blur-[20px] rounded-2xl border border-cyan-500/20 text-center ${className}`}>
        <Loader2 className="w-6 h-6 text-cyan-400 animate-spin mx-auto mb-2" />
        <p className="text-xs text-slate-400">Connecting to pipeline...</p>
      </div>
    );
  }

  const isFailed = statusData.status === 'FAILED';
  const isReady = statusData.status === 'READY';

  // Determine stage state index
  const getStageIndex = (status: string) => {
    switch (status) {
      case 'UPLOADING':
      case 'UPLOADED':
      case 'PROCESSING':
        return 0;
      case 'EXTRACTING_TEXT':
        return 0;
      case 'EXTRACTING_ENTITIES':
        return 1;
      case 'GENERATING_EMBEDDINGS':
        return 2;
      case 'READY':
        return 3;
      default:
        return 0;
    }
  };

  const currentStageIdx = getStageIndex(statusData.status);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`ai-panel p-6 bg-[#0d1824]/75 backdrop-blur-[20px] border border-cyan-500/25 rounded-2xl shadow-2xl relative overflow-hidden ${className}`}
    >
      {/* Background Sheen Glow */}
      <div className="absolute top-0 right-0 w-64 h-64 bg-cyan-500/5 rounded-full blur-3xl pointer-events-none" />

      {/* Top Header */}
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-cyan-500/15 border border-cyan-400/30 flex items-center justify-center text-cyan-400">
            <FileText className="w-5 h-5" />
          </div>
          <div>
            <h4 className="font-semibold text-white text-sm line-clamp-1">{statusData.file_name}</h4>
            <p className="text-[11px] font-mono text-cyan-400/90 tracking-wide mt-0.5">
              {isFailed ? 'PROCESSING FAILED' : isReady ? 'ANALYSIS COMPLETE' : 'DOCUMENT PROCESSING IN PROGRESS'}
            </p>
          </div>
        </div>

        {/* Status Pill */}
        <div className={`px-3 py-1 rounded-full text-xs font-mono font-semibold flex items-center gap-1.5 border ${
          isFailed 
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-400' 
            : isReady 
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' 
            : 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300 animate-pulse'
        }`}>
          {isFailed ? (
            <AlertCircle className="w-3.5 h-3.5" />
          ) : isReady ? (
            <CheckCircle2 className="w-3.5 h-3.5" />
          ) : (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          )}
          <span>{statusData.status}</span>
        </div>
      </div>

      {/* Stage Steps Checklist */}
      <div className="space-y-3 mb-6">
        {STAGES.map((stage, idx) => {
          const isCompleted = isReady || currentStageIdx > idx;
          const isActive = !isFailed && !isReady && currentStageIdx === idx;
          const Icon = stage.icon;

          return (
            <div
              key={stage.key}
              className={`flex items-center gap-3.5 px-3.5 py-2.5 rounded-xl border transition-all duration-300 ${
                isCompleted
                  ? 'bg-slate-900/40 border-cyan-500/20 text-slate-200'
                  : isActive
                  ? 'bg-cyan-500/10 border-cyan-400/50 text-cyan-300 shadow-[0_0_15px_rgba(0,229,255,0.15)]'
                  : 'bg-slate-950/20 border-slate-800/40 text-slate-500'
              }`}
            >
              {isCompleted ? (
                <CheckCircle2 className="w-4.5 h-4.5 text-cyan-400 flex-shrink-0" />
              ) : isActive ? (
                <div className="relative w-4.5 h-4.5 flex items-center justify-center flex-shrink-0">
                  <Loader2 className="w-4.5 h-4.5 text-cyan-400 animate-spin" />
                </div>
              ) : (
                <div className="w-4.5 h-4.5 rounded-full border border-slate-700 flex items-center justify-center flex-shrink-0">
                  <div className="w-1.5 h-1.5 rounded-full bg-slate-700" />
                </div>
              )}

              <span className="text-xs font-medium flex-1">{stage.label}</span>
              <Icon className={`w-4 h-4 ${isCompleted || isActive ? 'text-cyan-400' : 'text-slate-600'}`} />
            </div>
          );
        })}
      </div>

      {/* Progress Bar & Stage Message */}
      {!isFailed && (
        <div className="space-y-2">
          <div className="flex justify-between items-center text-xs font-mono">
            <span className="text-slate-300 text-[11px] truncate max-w-[80%]">{statusData.message}</span>
            <span className="text-cyan-400 font-bold">{statusData.progress}%</span>
          </div>

          <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden border border-slate-800 relative">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${statusData.progress}%` }}
              transition={{ duration: 0.5, ease: 'easeInOut' }}
              className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 rounded-full relative shadow-[0_0_12px_rgba(0,229,255,0.8)]"
            >
              <div className="absolute top-0 right-0 w-2 h-full bg-white opacity-80 animate-pulse" />
            </motion.div>
          </div>
        </div>
      )}

      {/* Error Message & Retry Button */}
      {isFailed && (
        <AnimatePresence>
          <motion.div
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 space-y-3"
          >
            <div className="flex items-start gap-2.5">
              <AlertCircle className="w-4.5 h-4.5 text-rose-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <strong className="font-semibold block text-rose-200">Processing Error</strong>
                <p className="text-rose-300/90 leading-relaxed">
                  {statusData.error_message || 'An unexpected error occurred while parsing the document.'}
                </p>
              </div>
            </div>

            <button
              onClick={handleRetry}
              disabled={retrying}
              className="flex items-center justify-center gap-2 w-full py-2 px-4 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 border border-rose-400/40 text-xs font-semibold text-white transition-all disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${retrying ? 'animate-spin' : ''}`} />
              <span>{retrying ? 'Initiating Retry...' : 'Retry Processing'}</span>
            </button>
          </motion.div>
        </AnimatePresence>
      )}
    </motion.div>
  );
}
