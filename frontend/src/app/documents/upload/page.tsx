'use client';

import React, { useState, useRef, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import { 
  uploadDocumentsBatch, 
  analyzeImageQuality, 
  classifyDocumentImage, 
  updateDocumentCategory,
  preprocessImageWithVariants,
  ImageQualityReport,
  DocumentClassificationResult,
  DOCUMENT_CATEGORIES
} from "@/lib/api";
import { 
  UploadCloud, FileType2, Loader2, Target, X, Plus, Sparkles, 
  CheckCircle2, ArrowLeft, LayoutDashboard, Cpu, Trash2, 
  RotateCw, RotateCcw, ZoomIn, ZoomOut, Maximize2, AlertTriangle, 
  ShieldCheck, Activity, Pill, PenTool, FileText, Receipt, 
  CreditCard, Shield, Grid, BarChart2, Image as ImageIcon, Eye, 
  Sliders, Info, Check, ChevronDown, SlidersHorizontal, Layers
} from "lucide-react";

interface StagedFileItem {
  id: string;
  file: File;
  previewUrl: string;
  rotation: number;
  isImage: boolean;
  category: string;
  categoryConfidence: number;
  categoryRationale?: string;
  analyzingClassification: boolean;
  qualityReport: ImageQualityReport | null;
  analyzingQuality: boolean;
  variants: Record<string, string> | null;
  loadingVariants: boolean;
}

export default function UploadPage() {
  const router = useRouter();
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgressText, setUploadProgressText] = useState("");
  const [stagedFiles, setStagedFiles] = useState<StagedFileItem[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [activeModalFileId, setActiveModalFileId] = useState<string | null>(null);
  const [modalZoom, setModalZoom] = useState(1);
  const [modalActiveVariant, setModalActiveVariant] = useState<string>("original");
  const [showCategoryMenuId, setShowCategoryMenuId] = useState<string | null>(null);

  // Preprocessing toggles applied to the batch
  const [preprocessingSettings, setPreprocessingSettings] = useState({
    removeShadows: true,
    enhanceContrast: true,
    deskew: true,
    denoise: true,
    sharpen: true,
    adaptiveThreshold: true,
  });

  const inputRef = useRef<HTMLInputElement>(null);

  // Helper to categorize category icon
  const getCategoryIcon = (catId: string) => {
    switch (catId) {
      case 'medical_prescription': return <Pill className="w-3.5 h-3.5" />;
      case 'medical_report': return <Activity className="w-3.5 h-3.5" />;
      case 'handwritten_notes': return <PenTool className="w-3.5 h-3.5" />;
      case 'invoice': return <Receipt className="w-3.5 h-3.5" />;
      case 'receipt': return <CreditCard className="w-3.5 h-3.5" />;
      case 'identity_document': return <Shield className="w-3.5 h-3.5" />;
      case 'table_document': return <Grid className="w-3.5 h-3.5" />;
      case 'chart_document': return <BarChart2 className="w-3.5 h-3.5" />;
      case 'technical_diagram': return <Cpu className="w-3.5 h-3.5" />;
      case 'printed_document': return <FileText className="w-3.5 h-3.5" />;
      default: return <ImageIcon className="w-3.5 h-3.5" />;
    }
  };

  const getCategoryMeta = (catId: string) => {
    return DOCUMENT_CATEGORIES.find(c => c.id === catId) || {
      id: catId,
      label: catId.replace(/_/g, ' '),
      color: 'text-slate-400 border-slate-500/40 bg-slate-500/10'
    };
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const addFiles = (files: FileList | File[]) => {
    const newFiles = Array.from(files);
    const emptyFiles = newFiles.filter((f) => f.size === 0);
    if (emptyFiles.length > 0) {
      setUploadError(`File '${emptyFiles[0].name}' is empty (0.0 KB). Please select files with valid content.`);
    } else {
      setUploadError(null);
    }

    const validFiles = newFiles.filter(f => f.size > 0);
    const newItems: StagedFileItem[] = validFiles.map((file) => {
      const isImg = file.type.startsWith('image/') || /\.(png|jpe?g|webp|bmp|tiff)$/i.test(file.name);
      return {
        id: `${file.name}-${Date.now()}-${Math.random().toString(36).substr(2, 5)}`,
        file,
        previewUrl: isImg ? URL.createObjectURL(file) : "",
        rotation: 0,
        isImage: isImg,
        category: 'printed_document',
        categoryConfidence: 0.5,
        analyzingClassification: isImg,
        qualityReport: null,
        analyzingQuality: isImg,
        variants: null,
        loadingVariants: false
      };
    });

    setStagedFiles(prev => [...prev, ...newItems]);

    // Asynchronously kick off live quality assessment and document classification for images
    newItems.forEach((item) => {
      if (!item.isImage) return;

      // 1. Analyze Quality
      analyzeImageQuality(item.file).then((quality) => {
        setStagedFiles(current => current.map(st => {
          if (st.id === item.id) {
            return { ...st, qualityReport: quality, analyzingQuality: false };
          }
          return st;
        }));
      }).catch(() => {
        setStagedFiles(current => current.map(st => st.id === item.id ? { ...st, analyzingQuality: false } : st));
      });

      // 2. Classify Document
      classifyDocumentImage(item.file).then((clf) => {
        if (clf) {
          setStagedFiles(current => current.map(st => {
            if (st.id === item.id) {
              return { 
                ...st, 
                category: clf.category || st.category, 
                categoryConfidence: clf.confidence || 0.8,
                categoryRationale: clf.rationale,
                analyzingClassification: false 
              };
            }
            return st;
          }));
        } else {
          setStagedFiles(current => current.map(st => st.id === item.id ? { ...st, analyzingClassification: false } : st));
        }
      }).catch(() => {
        setStagedFiles(current => current.map(st => st.id === item.id ? { ...st, analyzingClassification: false } : st));
      });
    });
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      addFiles(e.dataTransfer.files);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files.length > 0) {
      addFiles(e.target.files);
    }
  };

  const removeStagedFile = (id: string) => {
    setStagedFiles(prev => {
      const target = prev.find(p => p.id === id);
      if (target?.previewUrl) URL.revokeObjectURL(target.previewUrl);
      return prev.filter(p => p.id !== id);
    });
    if (activeModalFileId === id) setActiveModalFileId(null);
  };

  const clearAllFiles = () => {
    stagedFiles.forEach(f => {
      if (f.previewUrl) URL.revokeObjectURL(f.previewUrl);
    });
    setStagedFiles([]);
    setUploadError(null);
    setActiveModalFileId(null);
  };

  const rotateFile = (id: string, delta: number) => {
    setStagedFiles(prev => prev.map(item => {
      if (item.id === id) {
        const nextRotation = (item.rotation + delta + 360) % 360;
        return { ...item, rotation: nextRotation };
      }
      return item;
    }));
  };

  const setManualCategory = (fileId: string, newCategory: string) => {
    setStagedFiles(prev => prev.map(item => {
      if (item.id === fileId) {
        return { 
          ...item, 
          category: newCategory, 
          categoryConfidence: 1.0,
          categoryRationale: "Manually overridden by user"
        };
      }
      return item;
    }));
    setShowCategoryMenuId(null);
  };

  const loadVariantsForFile = async (item: StagedFileItem) => {
    if (item.variants || item.loadingVariants || !item.isImage) return;
    
    setStagedFiles(prev => prev.map(st => st.id === item.id ? { ...st, loadingVariants: true } : st));
    try {
      const res = await preprocessImageWithVariants(item.file, {
        remove_shadows: preprocessingSettings.removeShadows,
        enhance_contrast: preprocessingSettings.enhanceContrast,
        deskew: preprocessingSettings.deskew,
        denoise: preprocessingSettings.denoise,
        sharpen: preprocessingSettings.sharpen,
        binarize: preprocessingSettings.adaptiveThreshold,
      });

      if (res && res.variants) {
        setStagedFiles(prev => prev.map(st => {
          if (st.id === item.id) {
            return { ...st, variants: res.variants, loadingVariants: false };
          }
          return st;
        }));
      } else {
        setStagedFiles(prev => prev.map(st => st.id === item.id ? { ...st, loadingVariants: false } : st));
      }
    } catch {
      setStagedFiles(prev => prev.map(st => st.id === item.id ? { ...st, loadingVariants: false } : st));
    }
  };

  const openInspectionModal = (item: StagedFileItem) => {
    setActiveModalFileId(item.id);
    setModalZoom(1);
    setModalActiveVariant("original");
    if (item.isImage && !item.variants && !item.loadingVariants) {
      loadVariantsForFile(item);
    }
  };

  const processBatchUpload = async () => {
    if (stagedFiles.length === 0 || uploading) return;
    setUploading(true);
    setUploadError(null);
    setUploadProgressText("Transmitting files to Multimodal Processing Router...");

    try {
      const filesToSend = stagedFiles.map(s => s.file);
      const response = await uploadDocumentsBatch(filesToSend);

      if (response && response.success && response.documents && response.documents.length > 0) {
        setUploadProgressText("Applying user classification metadata overrides...");
        
        // Sync any manual classification overrides to backend documents
        const overridePromises = response.documents.map(async (doc: any, idx: number) => {
          const staged = stagedFiles[idx];
          if (staged && staged.category) {
            try {
              await updateDocumentCategory(doc.id, staged.category, staged.categoryConfidence, staged.categoryRationale);
            } catch (e) {
              console.warn(`Could not sync manual category for doc ${doc.id}:`, e);
            }
          }
        });

        await Promise.allSettled(overridePromises);

        setUploadProgressText("Batch staged successfully. Redirecting to Documents Workspace...");
        setTimeout(() => {
          router.push('/documents');
        }, 600);
      } else {
        const firstErr = response?.errors?.[0];
        const errDetail = firstErr?.detail || firstErr?.error || firstErr?.message || "Batch upload failed. Please try again.";
        setUploadError(errDetail);
        setUploading(false);
      }
    } catch (error: any) {
      console.error("Batch upload error:", error);
      setUploadError(error?.message || "Failed to transmit files to Infera intake portal.");
      setUploading(false);
    }
  };

  const activeModalItem = stagedFiles.find(f => f.id === activeModalFileId) || null;

  return (
    <div className="min-h-screen w-full bg-[#050a10] text-slate-100 flex flex-col items-center justify-start overflow-y-auto overflow-x-hidden relative z-0 selection:bg-cyan-500/30">
      
      {/* Background Ambience */}
      <div className="fixed inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-cyan-500/10 via-[#050a10] to-[#050a10] -z-10 pointer-events-none" />

      {/* Top Navigation Header */}
      <nav className="w-full max-w-6xl px-6 py-4 flex items-center justify-between border-b border-cyan-500/15 backdrop-blur-md sticky top-0 z-30 bg-[#050a10]/80">
        <Link 
          href="/documents" 
          className="flex items-center gap-2 text-xs font-mono font-medium text-slate-400 hover:text-cyan-300 transition-colors py-1.5 px-3 rounded-lg hover:bg-cyan-500/10 border border-transparent hover:border-cyan-500/20"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Documents
        </Link>

        <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 bg-cyan-500/10 border border-cyan-500/20 px-3 py-1.5 rounded-full">
          <Cpu className="w-3.5 h-3.5 text-cyan-300 animate-pulse" />
          <span>Multimodal Pipeline: Phase 1 OpenCV &amp; Multi-OCR Handoff</span>
        </div>

        <Link 
          href="/dashboard" 
          className="flex items-center gap-2 text-xs font-mono font-medium text-slate-400 hover:text-cyan-300 transition-colors py-1.5 px-3 rounded-lg hover:bg-cyan-500/10 border border-transparent hover:border-cyan-500/20"
        >
          <LayoutDashboard className="w-4 h-4" /> Dashboard
        </Link>
      </nav>

      {/* Main Container */}
      <main className="w-full max-w-5xl flex flex-col items-center justify-start py-8 px-4 flex-1">
        
        {/* Title Header */}
        <header className="text-center mb-6">
          <div className="text-[11px] text-cyan-400 mb-1 flex items-center justify-center gap-2 font-mono tracking-widest uppercase">
            <Target className="w-3.5 h-3.5 text-cyan-400" /> MULTIMODAL INTAKE &amp; PREPROCESSING ENGINE
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold text-white tracking-tight">Intake Portal</h1>
          <p className="text-xs text-slate-400 mt-1 max-w-xl mx-auto">
            Drop prescriptions, reports, invoices, tables or notes. Real-time OpenCV quality assessment, automatic deskewing, shadow removal, and 11-category multimodal classification.
          </p>
        </header>

        {/* Circular Intake Orb Core */}
        <div 
          className={`relative w-[280px] h-[280px] sm:w-[320px] sm:h-[320px] flex items-center justify-center cursor-pointer group ${dragActive ? 'scale-105' : ''} transition-all duration-500 mb-6`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          title="Click or drag files here to upload"
        >
          {/* Core Ambient Radial Glow */}
          <div className={`absolute inset-0 rounded-full blur-[70px] transition-colors duration-500 ${dragActive ? 'bg-cyan-500/35' : 'bg-cyan-500/15 group-hover:bg-cyan-500/25'}`} />
          
          {/* Spinning Orbital Dashed Rings */}
          <div className={`absolute w-[240px] h-[240px] sm:w-[280px] sm:h-[280px] rounded-full border-2 border-dashed animate-[spin_20s_linear_infinite] transition-colors duration-500 ${dragActive ? 'border-cyan-400' : 'border-cyan-500/25 group-hover:border-cyan-400/40'}`} />
          <div className="absolute w-[260px] h-[260px] sm:w-[300px] sm:h-[300px] rounded-full border border-blue-500/20 animate-[spin_30s_linear_reverse_infinite]" />
          
          {/* Inner Dark Glass Orb */}
          <div className="absolute w-[200px] h-[200px] sm:w-[240px] sm:h-[240px] rounded-full bg-[#0b151f]/90 backdrop-blur-md border border-cyan-500/30 flex flex-col items-center justify-center shadow-[inset_0_0_50px_rgba(0,0,0,0.85)] group-hover:border-cyan-400/60 transition-colors" />
          
          {/* Central Content */}
          <div className="relative z-10 flex flex-col items-center justify-center text-center p-4">
             <div className={`w-12 h-12 sm:w-14 sm:h-14 rounded-full flex items-center justify-center mb-3 border-2 transition-all duration-300 shadow-[0_0_20px_rgba(0,229,255,0.25)] ${dragActive ? 'bg-cyan-400/20 text-cyan-300 border-cyan-400' : 'bg-slate-900 text-slate-400 border-slate-700/60 group-hover:text-cyan-400 group-hover:border-cyan-400/60 group-hover:bg-cyan-500/15'}`}>
               {uploading ? (
                 <Loader2 className="w-6 h-6 sm:w-7 sm:h-7 animate-spin text-cyan-400" />
               ) : (
                 <UploadCloud className="w-6 h-6 sm:w-7 sm:h-7" />
               )}
             </div>
             <p className="text-white text-sm sm:text-base font-medium max-w-[190px] leading-tight">
               {uploading ? "Transmitting..." : dragActive ? "Release to stage files" : "Drop documents or raw images"}
             </p>
             <span className="text-[11px] text-cyan-400/80 font-mono mt-1">
               or click to browse multiple files
             </span>
          </div>
        </div>

        {/* Upload Error Banner */}
        {uploadError && (
          <div className="w-full max-w-2xl my-3 p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs font-medium flex flex-col items-center gap-2 text-center shadow-lg animate-in fade-in">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
              <span>{uploadError}</span>
            </div>
            {(uploadError.toLowerCase().includes('sign in') || uploadError.toLowerCase().includes('authentication') || uploadError.toLowerCase().includes('logged in')) && (
              <Link 
                href="/login" 
                className="mt-1 px-4 py-1.5 rounded-lg bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-bold text-xs transition-colors shadow-[0_0_12px_rgba(0,229,255,0.4)]"
              >
                Sign In to Infera Account &rarr;
              </Link>
            )}
          </div>
        )}

        {/* Global Preprocessing Enhancement Toggles */}
        <div className="w-full max-w-4xl mb-6 p-4 rounded-xl bg-[#0b151f]/80 border border-slate-800/80 backdrop-blur-md">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-xs font-mono font-semibold uppercase tracking-wider text-cyan-400">
              <SlidersHorizontal className="w-4 h-4" />
              <span>OpenCV Pipeline Active Enhancements</span>
            </div>
            <span className="text-[11px] text-slate-500 font-mono">Dynamic Multi-Variant Preprocessing</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2">
            {[
              { key: 'removeShadows', label: 'Shadow Removal' },
              { key: 'enhanceContrast', label: 'CLAHE Contrast' },
              { key: 'deskew', label: 'Auto Deskew' },
              { key: 'denoise', label: 'Bilateral Filter' },
              { key: 'sharpen', label: 'Unsharp Mask' },
              { key: 'adaptiveThreshold', label: 'Adaptive Binarize' },
            ].map((toggle) => (
              <button
                key={toggle.key}
                type="button"
                onClick={() => setPreprocessingSettings(prev => ({
                  ...prev,
                  [toggle.key]: !prev[toggle.key as keyof typeof prev]
                }))}
                className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg border text-[11px] font-mono transition-all ${
                  preprocessingSettings[toggle.key as keyof typeof preprocessingSettings]
                    ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-300 shadow-[0_0_10px_rgba(0,229,255,0.15)]'
                    : 'bg-slate-900/60 border-slate-800 text-slate-500 hover:text-slate-400'
                }`}
              >
                <span className="truncate">{toggle.label}</span>
                {preprocessingSettings[toggle.key as keyof typeof preprocessingSettings] ? (
                  <Check className="w-3 h-3 text-cyan-400 flex-shrink-0 ml-1" />
                ) : (
                  <div className="w-3 h-3 rounded-full border border-slate-700 flex-shrink-0 ml-1" />
                )}
              </button>
            ))}
          </div>
        </div>

        {/* Selected Batch Files Queue Staging with Image Preview & Classification */}
        {stagedFiles.length > 0 && (
          <div className="w-full max-w-4xl my-4 ai-panel p-5 rounded-2xl bg-[#0d1824]/90 backdrop-blur-[20px] border border-cyan-500/30 shadow-2xl space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-mono font-bold uppercase tracking-widest text-white">
                  Staged Document Queue ({stagedFiles.length} file{stagedFiles.length > 1 ? 's' : ''})
                </span>
              </div>

              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={clearAllFiles}
                  className="text-xs text-rose-400 hover:text-rose-300 font-medium flex items-center gap-1 transition-colors"
                  title="Clear all staged files"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Clear All
                </button>
                <button
                  type="button"
                  onClick={() => inputRef.current?.click()}
                  className="text-xs text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1 transition-colors"
                >
                  <Plus className="w-3.5 h-3.5" /> Add More
                </button>
              </div>
            </div>

            {/* Grid of Staged File Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-[480px] overflow-y-auto pr-2 custom-scrollbar">
              {stagedFiles.map((item) => {
                const catMeta = getCategoryMeta(item.category);
                const fileSizeFormatted = (item.file.size / 1024).toFixed(1) + ' KB';
                const quality = item.qualityReport;

                return (
                  <div
                    key={item.id}
                    className="flex flex-col p-3 rounded-xl bg-slate-950/80 border border-slate-800/80 hover:border-cyan-500/40 text-xs transition-all relative group"
                  >
                    <div className="flex items-start gap-3">
                      {/* Thumbnail or File Icon */}
                      <div 
                        className="w-16 h-16 rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-center overflow-hidden flex-shrink-0 cursor-pointer relative group/thumb"
                        onClick={() => openInspectionModal(item)}
                        title="Click to zoom & inspect variants"
                      >
                        {item.isImage && item.previewUrl ? (
                          <div 
                            className="w-full h-full flex items-center justify-center transition-transform duration-200"
                            style={{ transform: `rotate(${item.rotation}deg)` }}
                          >
                            <img 
                              src={item.previewUrl} 
                              alt={item.file.name} 
                              className="w-full h-full object-cover" 
                            />
                          </div>
                        ) : (
                          <FileText className="w-7 h-7 text-cyan-400/80" />
                        )}
                        <div className="absolute inset-0 bg-cyan-950/60 opacity-0 group-hover/thumb:opacity-100 flex items-center justify-center transition-opacity">
                          <Eye className="w-4 h-4 text-cyan-300" />
                        </div>
                      </div>

                      {/* Info & Badges */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-1 mb-1">
                          <span className="text-white font-medium truncate text-xs" title={item.file.name}>
                            {item.file.name}
                          </span>
                          <span className="text-slate-500 font-mono text-[10px] flex-shrink-0">{fileSizeFormatted}</span>
                        </div>

                        {/* Document Classification Pill with Dropdown Override */}
                        <div className="relative mb-2">
                          <button
                            type="button"
                            onClick={() => setShowCategoryMenuId(showCategoryMenuId === item.id ? null : item.id)}
                            className={`flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-mono border font-semibold transition-all ${catMeta.color} hover:brightness-125`}
                            title="Click to manually change category"
                          >
                            {getCategoryIcon(item.category)}
                            <span className="truncate max-w-[140px]">{catMeta.label}</span>
                            {item.analyzingClassification ? (
                              <Loader2 className="w-2.5 h-2.5 animate-spin ml-1 text-cyan-400" />
                            ) : (
                              <ChevronDown className="w-2.5 h-2.5 ml-0.5 opacity-70" />
                            )}
                          </button>

                          {/* Dropdown Menu for Category Selection */}
                          {showCategoryMenuId === item.id && (
                            <div className="absolute left-0 top-full mt-1 w-56 rounded-xl bg-[#09121d] border border-cyan-500/30 shadow-2xl p-1 z-40 max-h-56 overflow-y-auto custom-scrollbar">
                              <div className="px-2 py-1 text-[10px] font-mono text-cyan-400 uppercase tracking-wider border-b border-slate-800">
                                Select Document Category
                              </div>
                              {DOCUMENT_CATEGORIES.map(cat => (
                                <button
                                  key={cat.id}
                                  type="button"
                                  onClick={() => setManualCategory(item.id, cat.id)}
                                  className={`w-full text-left px-2 py-1.5 rounded-lg text-[11px] flex items-center justify-between transition-colors ${
                                    item.category === cat.id 
                                      ? 'bg-cyan-500/20 text-cyan-300 font-semibold' 
                                      : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                                  }`}
                                >
                                  <div className="flex items-center gap-1.5 truncate">
                                    {getCategoryIcon(cat.id)}
                                    <span className="truncate">{cat.label}</span>
                                  </div>
                                  {item.category === cat.id && <Check className="w-3 h-3 text-cyan-400" />}
                                </button>
                              ))}
                            </div>
                          )}
                        </div>

                        {/* Quality Assessment Micro-Bar */}
                        {item.isImage && (
                          <div className="flex items-center gap-2 text-[10px] font-mono">
                            {item.analyzingQuality ? (
                              <span className="text-slate-400 flex items-center gap-1">
                                <Loader2 className="w-2.5 h-2.5 animate-spin" /> Analyzing quality...
                              </span>
                            ) : quality ? (
                              <div className="flex items-center gap-2">
                                <span className={`px-1.5 py-0.2 rounded font-bold ${
                                  quality.overall_score >= 75 
                                    ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' 
                                    : quality.overall_score >= 50 
                                      ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' 
                                      : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                                }`}>
                                  Q: {Math.round(quality.overall_score)}/100
                                </span>
                                {quality.is_blurry && (
                                  <span className="text-rose-400" title="Blur detected">Blurry</span>
                                )}
                                {quality.has_shadows && (
                                  <span className="text-amber-400" title="Shadow detected">Shadow</span>
                                )}
                                {quality.is_rotated && (
                                  <span className="text-cyan-400" title={`Skew ~${quality.estimated_skew_angle}°`}>Skewed</span>
                                )}
                              </div>
                            ) : (
                              <span className="text-slate-500">Quality ready</span>
                            )}
                          </div>
                        )}
                      </div>

                      {/* Action buttons: Rotate, Inspect, Delete */}
                      <div className="flex flex-col items-end gap-1 flex-shrink-0">
                        <button
                          type="button"
                          onClick={() => removeStagedFile(item.id)}
                          className="p-1 rounded text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
                          title="Remove file"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                        {item.isImage && (
                          <div className="flex items-center gap-1 mt-1">
                            <button
                              type="button"
                              onClick={() => rotateFile(item.id, -90)}
                              className="p-1 rounded text-slate-400 hover:text-cyan-300 hover:bg-slate-800 transition-colors"
                              title="Rotate left 90°"
                            >
                              <RotateCcw className="w-3 h-3" />
                            </button>
                            <button
                              type="button"
                              onClick={() => rotateFile(item.id, 90)}
                              className="p-1 rounded text-slate-400 hover:text-cyan-300 hover:bg-slate-800 transition-colors"
                              title="Rotate right 90°"
                            >
                              <RotateCw className="w-3 h-3" />
                            </button>
                            <button
                              type="button"
                              onClick={() => openInspectionModal(item)}
                              className="p-1 rounded text-cyan-400 hover:text-cyan-200 hover:bg-cyan-500/15 transition-colors"
                              title="Inspect Preprocessing Variants"
                            >
                              <Maximize2 className="w-3 h-3" />
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Big Action Submit Button */}
            <button
              type="button"
              onClick={processBatchUpload}
              disabled={uploading}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 hover:from-cyan-300 hover:to-purple-400 text-slate-950 font-bold text-sm transition-all shadow-[0_0_20px_rgba(0,229,255,0.4)] disabled:opacity-50 flex items-center justify-center gap-2 cursor-pointer mt-2"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-slate-950" />
                  <span>{uploadProgressText || "Ingesting Batch Into Infera Platform..."}</span>
                </>
              ) : (
                <>
                  <CheckCircle2 className="w-4 h-4 text-slate-950" />
                  <span>Ingest {stagedFiles.length} File{stagedFiles.length > 1 ? 's' : ''} with Preprocessed Enhancements</span>
                </>
              )}
            </button>
          </div>
        )}

        {/* Format Indicator Icons */}
        <div className="flex flex-wrap justify-center gap-6 mt-6 mb-8 text-slate-400 text-sm px-4">
          {[
            { ext: 'PRESCRIPTION', color: 'text-rose-400', border: 'border-rose-400/30' },
            { ext: 'MEDICAL REPORT', color: 'text-red-400', border: 'border-red-400/30' },
            { ext: 'INVOICE / RECEIPT', color: 'text-emerald-400', border: 'border-emerald-400/30' },
            { ext: 'HANDWRITTEN NOTE', color: 'text-amber-400', border: 'border-amber-400/30' },
            { ext: 'TABLE / PDF', color: 'text-blue-400', border: 'border-blue-400/30' }
          ].map((type) => (
            <div 
              key={type.ext} 
              className="flex flex-col items-center gap-2 cursor-pointer group hover:-translate-y-1 transition-transform" 
              onClick={() => inputRef.current?.click()}
            >
              <div className={`w-10 h-10 rounded-xl bg-slate-900/90 border ${type.border} flex items-center justify-center ${type.color} group-hover:shadow-[0_0_15px_currentColor] transition-all`}>
                <FileType2 className="w-4 h-4" />
              </div>
              <span className="font-mono text-[10px] uppercase tracking-wider">{type.ext}</span>
            </div>
          ))}
        </div>
        
        {/* Hidden File Input */}
        <input 
          ref={inputRef}
          type="file" 
          multiple
          className="hidden" 
          onChange={handleChange}
          accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.txt,.prd,.md,.png,.jpg,.jpeg,.webp,.json" 
        />
      </main>

      {/* Expanded Inspection & Variant Viewer Modal */}
      <AnimatePresence>
        {activeModalItem && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-md p-4">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-5xl h-[85vh] bg-[#08101a] border border-cyan-500/40 rounded-2xl shadow-2xl flex flex-col overflow-hidden"
            >
              {/* Modal Header */}
              <div className="flex items-center justify-between px-6 py-3 border-b border-slate-800 bg-[#060c14]/90">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs text-cyan-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                    <Eye className="w-4 h-4" /> Document Inspection &amp; Preprocessing
                  </span>
                  <span className="text-slate-400 text-xs font-mono truncate max-w-xs">
                    {activeModalItem.file.name}
                  </span>
                </div>

                <div className="flex items-center gap-3">
                  {/* Zoom Controls */}
                  <div className="flex items-center gap-1 bg-slate-900 border border-slate-800 rounded-lg p-0.5">
                    <button
                      type="button"
                      onClick={() => setModalZoom(z => Math.max(0.5, z - 0.25))}
                      className="p-1 rounded text-slate-300 hover:text-white hover:bg-slate-800"
                      title="Zoom Out"
                    >
                      <ZoomOut className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[10px] font-mono px-1.5 text-slate-400">
                      {Math.round(modalZoom * 100)}%
                    </span>
                    <button
                      type="button"
                      onClick={() => setModalZoom(z => Math.min(3, z + 0.25))}
                      className="p-1 rounded text-slate-300 hover:text-white hover:bg-slate-800"
                      title="Zoom In"
                    >
                      <ZoomIn className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setModalZoom(1)}
                      className="p-1 rounded text-slate-400 hover:text-white text-[10px] font-mono px-1"
                      title="Reset Zoom"
                    >
                      1:1
                    </button>
                  </div>

                  {/* Rotation Controls */}
                  <div className="flex items-center gap-1 bg-slate-900 border border-slate-800 rounded-lg p-0.5">
                    <button
                      type="button"
                      onClick={() => rotateFile(activeModalItem.id, -90)}
                      className="p-1 rounded text-slate-300 hover:text-cyan-300 hover:bg-slate-800"
                      title="Rotate -90°"
                    >
                      <RotateCcw className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => rotateFile(activeModalItem.id, 90)}
                      className="p-1 rounded text-slate-300 hover:text-cyan-300 hover:bg-slate-800"
                      title="Rotate +90°"
                    >
                      <RotateCw className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() => setActiveModalFileId(null)}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Modal Body */}
              <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
                {/* Left: Interactive Canvas */}
                <div className="flex-1 bg-[#03060a] relative overflow-hidden flex items-center justify-center p-4">
                  {/* Preprocessing Variant Tabs */}
                  {activeModalItem.isImage && (
                    <div className="absolute top-4 left-4 z-20 flex flex-wrap gap-1 bg-[#0b151f]/90 p-1 rounded-xl border border-slate-800 backdrop-blur-md">
                      {[
                        { key: 'original', label: 'Original' },
                        { key: 'enhanced', label: 'Enhanced' },
                        { key: 'high_contrast', label: 'High Contrast (CLAHE)' },
                        { key: 'binarized_otsu', label: 'Otsu Binarized' },
                        { key: 'binarized_adaptive', label: 'Adaptive Threshold' },
                      ].map((v) => (
                        <button
                          key={v.key}
                          type="button"
                          onClick={() => setModalActiveVariant(v.key)}
                          className={`px-2.5 py-1 rounded-lg text-[10px] font-mono transition-all ${
                            modalActiveVariant === v.key
                              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-bold'
                              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                          }`}
                        >
                          {v.label}
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Image View with Zoom & Rotation */}
                  <div 
                    className="max-w-full max-h-full flex items-center justify-center transition-transform duration-200"
                    style={{ 
                      transform: `scale(${modalZoom}) rotate(${activeModalItem.rotation}deg)`,
                      transformOrigin: 'center center'
                    }}
                  >
                    {activeModalItem.isImage ? (
                      <img 
                        src={
                          modalActiveVariant !== 'original' && activeModalItem.variants?.[modalActiveVariant]
                            ? activeModalItem.variants[modalActiveVariant]
                            : activeModalItem.previewUrl
                        } 
                        alt="Document Preview" 
                        className="max-h-[65vh] max-w-full object-contain rounded shadow-2xl border border-slate-800/80" 
                      />
                    ) : (
                      <div className="p-8 text-center text-slate-400">
                        <FileText className="w-16 h-16 mx-auto mb-2 text-cyan-400" />
                        <p className="font-mono text-xs">Binary document format: {activeModalItem.file.name}</p>
                      </div>
                    )}
                  </div>

                  {activeModalItem.loadingVariants && (
                    <div className="absolute bottom-4 left-4 z-20 bg-slate-900/90 border border-cyan-500/30 px-3 py-1.5 rounded-lg flex items-center gap-2 text-xs font-mono text-cyan-300">
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Generating OpenCV Preprocessing Variants...</span>
                    </div>
                  )}
                </div>

                {/* Right: Quality & Classification Inspector Panel */}
                <div className="w-full md:w-80 bg-[#08111c] border-t md:border-t-0 md:border-l border-slate-800 p-5 overflow-y-auto space-y-5 custom-scrollbar">
                  {/* Category Selector */}
                  <div>
                    <span className="text-[10px] font-mono text-cyan-400 uppercase tracking-widest font-semibold block mb-1">
                      Assigned Category
                    </span>
                    <select
                      value={activeModalItem.category}
                      onChange={(e) => setManualCategory(activeModalItem.id, e.target.value)}
                      className="w-full bg-slate-900 border border-cyan-500/30 text-white rounded-lg p-2 text-xs font-mono focus:outline-none focus:border-cyan-400"
                    >
                      {DOCUMENT_CATEGORIES.map(cat => (
                        <option key={cat.id} value={cat.id}>
                          {cat.label}
                        </option>
                      ))}
                    </select>
                    {activeModalItem.categoryRationale && (
                      <p className="text-[10px] text-slate-400 mt-1 italic">
                        {activeModalItem.categoryRationale}
                      </p>
                    )}
                  </div>

                  {/* Quality Metrics */}
                  {activeModalItem.qualityReport ? (
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-mono text-cyan-400 uppercase tracking-widest font-semibold">
                          Quality Assessment
                        </span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                          activeModalItem.qualityReport.overall_score >= 75
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            : activeModalItem.qualityReport.overall_score >= 50
                              ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                              : 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                        }`}>
                          Score: {Math.round(activeModalItem.qualityReport.overall_score)}/100
                        </span>
                      </div>

                      <div className="space-y-1.5 text-xs font-mono">
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Blur:</span>
                          <span className={activeModalItem.qualityReport.is_blurry ? 'text-rose-400' : 'text-emerald-400'}>
                            {activeModalItem.qualityReport.is_blurry ? 'Blurry' : 'Sharp'} (Laplacian: {Math.round(activeModalItem.qualityReport.blur_score)})
                          </span>
                        </div>
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Resolution:</span>
                          <span className={activeModalItem.qualityReport.is_low_res ? 'text-rose-400' : 'text-emerald-400'}>
                            {activeModalItem.qualityReport.width}x{activeModalItem.qualityReport.height} ({activeModalItem.qualityReport.resolution_megapixels} MP)
                          </span>
                        </div>
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Lighting:</span>
                          <span className={activeModalItem.qualityReport.has_uneven_lighting ? 'text-amber-400' : 'text-emerald-400'}>
                            {activeModalItem.qualityReport.has_uneven_lighting ? 'Uneven' : 'Uniform'}
                          </span>
                        </div>
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Shadow:</span>
                          <span className={activeModalItem.qualityReport.has_shadows ? 'text-amber-400' : 'text-emerald-400'}>
                            {activeModalItem.qualityReport.has_shadows ? `${activeModalItem.qualityReport.shadow_coverage_pct}% coverage` : 'None'}
                          </span>
                        </div>
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Estimated Skew:</span>
                          <span className="text-slate-200">
                            {activeModalItem.qualityReport.estimated_skew_angle}°
                          </span>
                        </div>
                        <div className="flex justify-between py-1 border-b border-slate-800">
                          <span className="text-slate-400">Noise Sigma:</span>
                          <span className="text-slate-200">
                            {activeModalItem.qualityReport.noise_sigma}
                          </span>
                        </div>
                      </div>

                      {/* Issues & Recommendations */}
                      {activeModalItem.qualityReport.issues.length > 0 && (
                        <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-[11px]">
                          <span className="text-amber-400 font-bold block mb-1">Detected Issues:</span>
                          <ul className="list-disc list-inside space-y-0.5 text-amber-200">
                            {activeModalItem.qualityReport.issues.map((iss, i) => (
                              <li key={i}>{iss}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ) : activeModalItem.analyzingQuality ? (
                    <div className="flex items-center gap-2 text-xs font-mono text-cyan-400">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Computing quality metrics...</span>
                    </div>
                  ) : null}

                  {/* Preprocessing Actions in Modal */}
                  <div>
                    <span className="text-[10px] font-mono text-cyan-400 uppercase tracking-widest font-semibold block mb-2">
                      Variant Generation
                    </span>
                    <button
                      type="button"
                      disabled={activeModalItem.loadingVariants}
                      onClick={() => loadVariantsForFile(activeModalItem)}
                      className="w-full py-2 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 text-xs font-mono font-semibold transition-colors flex items-center justify-center gap-1.5"
                    >
                      {activeModalItem.loadingVariants ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Layers className="w-3.5 h-3.5" />
                      )}
                      <span>Regenerate Preprocessing Variants</span>
                    </button>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
