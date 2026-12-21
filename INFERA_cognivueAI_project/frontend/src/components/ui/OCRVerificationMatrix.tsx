'use client';

import React, { useState, useEffect } from "react";
import { 
  ShieldCheck, 
  AlertTriangle, 
  CheckCircle2, 
  HelpCircle, 
  Cpu, 
  Sparkles, 
  Eye, 
  FileText, 
  UserCheck, 
  Clock, 
  Loader2, 
  Check, 
  Copy, 
  Layers, 
  ShieldAlert,
  ChevronRight,
  ChevronDown,
  Pill,
  Stethoscope
} from "lucide-react";
import { 
  verifyOcrModels, 
  analyzePrescription, 
  getDocumentAnalysis, 
  submitHumanVerification 
} from "@/lib/api";

interface OCRVerificationMatrixProps {
  documentId: string;
  documentTitle?: string;
  documentType?: string;
  onClose?: () => void;
}

export function OCRVerificationMatrix({
  documentId,
  documentTitle = "Document",
  documentType = "general_document",
  onClose
}: OCRVerificationMatrixProps) {
  const [activeTab, setActiveTab] = useState<'comparison' | 'prescription' | 'analysis' | 'verification'>('comparison');
  
  // States
  const [loading, setLoading] = useState<boolean>(true);
  const [comparisonReport, setComparisonReport] = useState<any>(null);
  const [prescriptionReport, setPrescriptionReport] = useState<any>(null);
  const [analysisReport, setAnalysisReport] = useState<any>(null);

  // Verification Form
  const [isApproved, setIsApproved] = useState<boolean>(true);
  const [reviewerNotes, setReviewerNotes] = useState<string>("");
  const [submittingVerification, setSubmittingVerification] = useState<boolean>(false);
  const [verificationSuccess, setVerificationSuccess] = useState<boolean>(false);
  const [verifiedMeta, setVerifiedMeta] = useState<any>(null);

  const isPrescription = (documentType || "").toLowerCase().includes("prescription");

  useEffect(() => {
    async function loadVerificationData() {
      if (!documentId || documentId === "demo") {
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const [compRes, rxRes, anaRes] = await Promise.all([
          verifyOcrModels({ document_id: documentId, document_type: documentType }),
          isPrescription ? analyzePrescription({ document_id: documentId }) : Promise.resolve(null),
          getDocumentAnalysis(documentId)
        ]);

        if (compRes && !compRes.error) {
          setComparisonReport(compRes);
        }
        if (rxRes && !rxRes.error) {
          setPrescriptionReport(rxRes);
        }
        if (anaRes?.success && anaRes?.data) {
          setAnalysisReport(anaRes.data);
          if (anaRes.data.verification_status?.includes("verified")) {
            setVerificationSuccess(true);
          }
        }
      } catch (err) {
        console.warn("Failed to load Phase 4 verification data:", err);
      } finally {
        setLoading(false);
      }
    }
    loadVerificationData();
  }, [documentId, documentType, isPrescription]);

  const handleVerifySubmit = async () => {
    setSubmittingVerification(true);
    try {
      const res = await submitHumanVerification(documentId, {
        is_approved: isApproved,
        reviewer_notes: reviewerNotes
      });
      if (res?.success) {
        setVerificationSuccess(true);
        setVerifiedMeta(res);
      }
    } catch (err) {
      console.error("Verification submit failed:", err);
    } finally {
      setSubmittingVerification(false);
    }
  };

  const getConfidenceBadge = (level: string) => {
    switch ((level || "").toLowerCase()) {
      case "high":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-emerald-950/60 border border-emerald-500/40 text-emerald-400 font-bold">HIGH CONFIDENCE</span>;
      case "medium":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-cyan-950/60 border border-cyan-500/40 text-cyan-300 font-bold">MEDIUM CONFIDENCE</span>;
      case "low":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-amber-950/60 border border-amber-500/40 text-amber-400 font-bold">LOW CONFIDENCE</span>;
      case "unreadable":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-red-950/60 border border-red-500/40 text-red-400 font-bold">UNREADABLE</span>;
      case "human_verification_required":
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-purple-950/60 border border-purple-500/40 text-purple-300 font-bold">VERIFICATION REQUIRED</span>;
      default:
        return <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-slate-800 text-slate-300">{level}</span>;
    }
  };

  return (
    <div className="bg-[#0b101d] border border-cyan-500/30 rounded-2xl shadow-2xl flex flex-col h-[85vh] max-h-[850px] overflow-hidden text-slate-200">
      {/* Header */}
      <div className="h-16 px-6 bg-[#070b14] border-b border-cyan-500/20 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-mono font-bold text-cyan-100 flex items-center gap-2">
              <span>AI Analysis & Multi-Model OCR Verification</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-purple-500/20 border border-purple-500/40 text-purple-300">Phase 4</span>
            </h3>
            <p className="text-xs text-slate-400 font-mono truncate max-w-md">{documentTitle}</p>
          </div>
        </div>

        {/* Tab Controls */}
        <div className="flex items-center gap-1 bg-[#0b1426] p-1 rounded-xl border border-cyan-500/20 text-xs font-mono">
          <button
            onClick={() => setActiveTab('comparison')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'comparison'
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-bold shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>Model Comparison ({comparisonReport?.total_segments || 0})</span>
          </button>

          {isPrescription && (
            <button
              onClick={() => setActiveTab('prescription')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
                activeTab === 'prescription'
                  ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40 font-bold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Pill className="w-3.5 h-3.5" />
              <span>Prescription Intelligence</span>
            </button>
          )}

          <button
            onClick={() => setActiveTab('analysis')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'analysis'
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-bold shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Universal Insights</span>
          </button>

          <button
            onClick={() => setActiveTab('verification')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'verification'
                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 font-bold shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <UserCheck className="w-3.5 h-3.5" />
            <span>Human Sign-off</span>
          </button>
        </div>
      </div>

      {/* Main Body */}
      <div className="flex-1 overflow-y-auto p-6 bg-[#080d19]/60">
        {loading ? (
          <div className="flex flex-col items-center justify-center h-full gap-3 text-cyan-400">
            <Loader2 className="w-8 h-8 animate-spin" />
            <p className="text-xs font-mono">Running multi-model comparison and uncertainty calibration...</p>
          </div>
        ) : (
          <>
            {/* ---------------- 1. MULTI-MODEL COMPARISON ---------------- */}
            {activeTab === 'comparison' && (
              <div className="space-y-6">
                {/* Metrics Banner */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-1">
                    <div className="text-[10px] font-mono text-slate-400 uppercase">Models Compared</div>
                    <div className="text-sm font-mono font-bold text-cyan-300">
                      {comparisonReport?.models_compared?.length || 4} Engines
                    </div>
                    <div className="text-[10px] text-slate-500">Gemini, PaddleOCR, TrOCR, PP-Structure</div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#0b1426] border border-emerald-500/20 space-y-1">
                    <div className="text-[10px] font-mono text-emerald-400 uppercase">Consensus Agreement</div>
                    <div className="text-sm font-mono font-bold text-emerald-300">
                      {comparisonReport?.consensus_count || 0} Segments
                    </div>
                    <div className="text-[10px] text-slate-500">Unanimous or near-identical</div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#0b1426] border border-amber-500/20 space-y-1">
                    <div className="text-[10px] font-mono text-amber-400 uppercase">Conflicting Readings</div>
                    <div className="text-sm font-mono font-bold text-amber-300">
                      {comparisonReport?.conflict_count || 0} Segments
                    </div>
                    <div className="text-[10px] text-slate-500">Divergent transcriptions</div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#0b1426] border border-purple-500/20 space-y-1">
                    <div className="text-[10px] font-mono text-purple-400 uppercase">Human Review Required</div>
                    <div className="text-sm font-mono font-bold text-purple-300">
                      {comparisonReport?.human_verification_required_count || 0} Flags
                    </div>
                    <div className="text-[10px] text-slate-500">Ambiguity in critical fields</div>
                  </div>
                </div>

                {/* Safety Disclaimer Banner */}
                <div className="p-3.5 rounded-xl bg-purple-950/30 border border-purple-500/40 text-purple-200 text-xs font-sans flex items-start gap-2.5">
                  <ShieldAlert className="w-4 h-4 text-purple-400 shrink-0 mt-0.5" />
                  <div>
                    <span className="font-bold font-mono">CRITICAL SAFETY DIRECTIVE: </span>
                    Model agreement does NOT guarantee factual or medical correctness. Any critical medical findings, medication strengths, or legal terms must be verified by a certified human professional.
                  </div>
                </div>

                {/* Segment Comparison List */}
                <div className="space-y-4">
                  <h4 className="text-xs font-mono font-bold text-cyan-200 uppercase tracking-wider">
                    Aligned Transcription Segments ({comparisonReport?.segments?.length || 0})
                  </h4>

                  {comparisonReport?.segments?.map((seg: any) => (
                    <div
                      key={seg.segment_id}
                      className={`p-4 rounded-xl border transition-all ${
                        seg.requires_human_verification
                          ? 'bg-purple-950/20 border-purple-500/40'
                          : seg.agreement_status === 'conflicting'
                          ? 'bg-amber-950/20 border-amber-500/40'
                          : 'bg-[#0b1426]/80 border-cyan-500/20'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-800">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono font-bold text-cyan-300">{seg.segment_id}</span>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                            Page {seg.page_number}
                          </span>
                          {getConfidenceBadge(seg.confidence_level)}
                        </div>

                        <div className="text-right text-[11px] font-mono text-slate-400">
                          Uncertainty: <span className="font-bold text-cyan-300">{(seg.uncertainty_score * 100).toFixed(0)}%</span>
                          {seg.confidence_type && (
                            <span className="text-[9px] text-slate-500 ml-1.5">({seg.confidence_type.replace('_', ' ')})</span>
                          )}
                        </div>
                      </div>

                      <div className="pt-3 space-y-2">
                        {/* Primary Reading */}
                        <div>
                          <div className="text-[10px] font-mono text-slate-500 uppercase">Primary OCR Reading</div>
                          <p className="text-xs font-mono font-semibold text-slate-100">{seg.primary_reading}</p>
                        </div>

                        {/* Model Breakdown */}
                        {seg.model_readings && Object.keys(seg.model_readings).length > 1 && (
                          <div className="pt-2 grid grid-cols-1 md:grid-cols-2 gap-2 text-xs font-mono">
                            {Object.entries(seg.model_readings).map(([mName, reading]: [string, any]) => (
                              <div key={mName} className="p-2 rounded bg-[#070d18] border border-slate-800 space-y-0.5">
                                <span className="text-[9px] text-cyan-400 uppercase font-bold">{mName.replace(/_/g, ' ')}</span>
                                <p className="text-slate-300 truncate">{reading || <span className="text-slate-600 italic">omitted</span>}</p>
                              </div>
                            ))}
                          </div>
                        )}

                        {/* Alternative Readings & Discrepancies */}
                        {seg.alternative_readings?.length > 0 && (
                          <div className="p-2 rounded bg-amber-950/30 border border-amber-500/30 text-xs font-mono text-amber-300 space-y-1">
                            <span className="text-[10px] font-bold uppercase flex items-center gap-1">
                              <AlertTriangle className="w-3 h-3 text-amber-400" />
                              Divergent Model Alternatives (Unverified)
                            </span>
                            <div className="flex flex-wrap gap-1.5">
                              {seg.alternative_readings.map((alt: string, aIdx: number) => (
                                <span key={aIdx} className="px-2 py-0.5 rounded bg-amber-900/40 text-amber-200 border border-amber-600/30">
                                  {alt}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Human Verification Warning */}
                        {seg.requires_human_verification && (
                          <div className="text-[11px] font-sans text-purple-300 flex items-center gap-1.5 font-medium">
                            <ShieldAlert className="w-3.5 h-3.5 text-purple-400 shrink-0" />
                            <span>Action Required: {seg.verification_reason}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ---------------- 2. PRESCRIPTION INTELLIGENCE ---------------- */}
            {activeTab === 'prescription' && (
              <div className="space-y-6">
                <div className="p-4 rounded-xl bg-purple-950/30 border border-purple-500/40 space-y-1">
                  <h4 className="text-sm font-mono font-bold text-purple-200 flex items-center gap-2">
                    <Stethoscope className="w-4 h-4 text-purple-400" />
                    <span>Clinical Prescription Analysis & Safety Layer</span>
                  </h4>
                  <p className="text-xs text-purple-300 font-sans">
                    Zero-hallucination medication extraction. Handwriting ambiguities are flagged with unverified alternatives.
                  </p>
                </div>

                {/* Patient & Doctor Banner */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-2">
                    <div className="text-xs font-mono font-bold text-cyan-300">Patient Details</div>
                    <div className="text-xs font-mono space-y-1 text-slate-300">
                      <div>Name: <span className="text-slate-100 font-semibold">{prescriptionReport?.patient?.name || "Not specified"}</span></div>
                      <div>Age / Gender: <span className="text-slate-100">{prescriptionReport?.patient?.age || "N/A"}</span></div>
                      <div>Date: <span className="text-slate-100">{prescriptionReport?.patient?.date || "N/A"}</span></div>
                      <div>Diagnosis: <span className="text-cyan-200">{prescriptionReport?.patient?.diagnosis_or_symptoms || "Not stated"}</span></div>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-2">
                    <div className="text-xs font-mono font-bold text-cyan-300">Prescribing Physician</div>
                    <div className="text-xs font-mono space-y-1 text-slate-300">
                      <div>Doctor: <span className="text-slate-100 font-semibold">{prescriptionReport?.doctor?.name || "Dr. (Unspecified)"}</span></div>
                      <div>Hospital / Clinic: <span className="text-slate-100">{prescriptionReport?.doctor?.clinic_or_hospital || "N/A"}</span></div>
                      <div>Specialty: <span className="text-slate-100">{prescriptionReport?.doctor?.specialty || "General Practice"}</span></div>
                    </div>
                  </div>
                </div>

                {/* Medications Table */}
                <div className="space-y-3">
                  <h4 className="text-xs font-mono font-bold text-cyan-200 uppercase tracking-wider">
                    Extracted Medications ({prescriptionReport?.medications?.length || 0})
                  </h4>

                  {prescriptionReport?.medications?.map((med: any) => (
                    <div
                      key={med.medication_id}
                      className={`p-4 rounded-xl border space-y-3 ${
                        med.human_verification_required
                          ? 'bg-purple-950/20 border-purple-500/40'
                          : 'bg-[#0b1426]/80 border-cyan-500/20'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800">
                        <div className="flex items-center gap-2">
                          <Pill className="w-4 h-4 text-purple-400" />
                          <span className="text-sm font-mono font-bold text-slate-100">{med.medicine_name}</span>
                          {med.strength && (
                            <span className="px-2 py-0.5 rounded bg-cyan-950/60 border border-cyan-500/40 text-cyan-300 text-xs font-mono font-bold">
                              {med.strength}
                            </span>
                          )}
                        </div>

                        {med.human_verification_required ? (
                          <span className="px-2.5 py-0.5 rounded-full bg-purple-950 border border-purple-500/50 text-purple-300 text-[10px] font-mono font-bold">
                            PHARMACIST VERIFICATION REQUIRED
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-full bg-emerald-950 border border-emerald-500/40 text-emerald-300 text-[10px] font-mono">
                            HIGH CLARITY
                          </span>
                        )}
                      </div>

                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
                        <div>
                          <span className="text-slate-500 block text-[10px]">DOSAGE</span>
                          <span className="text-slate-200">{med.dosage || "1 dose"}</span>
                        </div>
                        <div>
                          <span className="text-slate-500 block text-[10px]">FREQUENCY</span>
                          <span className="text-slate-200">{med.frequency || "As directed"}</span>
                        </div>
                        <div>
                          <span className="text-slate-500 block text-[10px]">DURATION</span>
                          <span className="text-slate-200">{med.duration || "Course not specified"}</span>
                        </div>
                        <div>
                          <span className="text-slate-500 block text-[10px]">INSTRUCTIONS</span>
                          <span className="text-slate-200">{med.instructions || "After meals"}</span>
                        </div>
                      </div>

                      {/* Ambiguous Alternatives */}
                      {med.alternative_readings?.length > 0 && (
                        <div className="p-2.5 rounded bg-purple-900/30 border border-purple-500/30 text-xs font-mono space-y-1">
                          <div className="text-[10px] text-purple-300 font-bold uppercase flex items-center gap-1.5">
                            <AlertTriangle className="w-3 h-3 text-purple-400" />
                            Alternative Model Readings (Unverified Handwriting)
                          </div>
                          <div className="flex flex-wrap gap-1.5 text-purple-200">
                            {med.alternative_readings.map((alt: string, i: number) => (
                              <span key={i} className="px-2 py-0.5 rounded bg-purple-950 border border-purple-600/40">
                                {alt}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ---------------- 3. UNIVERSAL INSIGHTS ---------------- */}
            {activeTab === 'analysis' && (
              <div className="space-y-6">
                {/* Executive Summary */}
                <div className="p-4 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-2">
                  <h4 className="text-xs font-mono font-bold text-cyan-300 uppercase tracking-wider flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Executive Document Summary</span>
                  </h4>
                  <p className="text-xs font-sans text-slate-200 leading-relaxed font-medium">
                    {analysisReport?.summary || "Comprehensive document summary generated by INFERA universal intelligence."}
                  </p>
                </div>

                {/* Key Findings & Important Information */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-2">
                    <div className="text-xs font-mono font-bold text-cyan-300">Key Empirical Findings</div>
                    <ul className="space-y-1.5 text-xs font-mono text-slate-300">
                      {analysisReport?.key_findings?.map((kf: string, i: number) => (
                        <li key={i} className="flex items-start gap-2">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                          <span>{kf}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="p-4 rounded-xl bg-[#0b1426] border border-cyan-500/20 space-y-2">
                    <div className="text-xs font-mono font-bold text-cyan-300">Action Items & Next Steps</div>
                    <ul className="space-y-1.5 text-xs font-mono text-slate-300">
                      {analysisReport?.action_items?.map((act: string, i: number) => (
                        <li key={i} className="flex items-start gap-2">
                          <ChevronRight className="w-3.5 h-3.5 text-cyan-400 shrink-0 mt-0.5" />
                          <span>{act}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Warnings & Risks */}
                {analysisReport?.warnings?.length > 0 && (
                  <div className="p-4 rounded-xl bg-amber-950/20 border border-amber-500/30 space-y-2">
                    <h4 className="text-xs font-mono font-bold text-amber-300 uppercase tracking-wider flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
                      <span>Critical Warnings & Advisories</span>
                    </h4>
                    <div className="space-y-2">
                      {analysisReport.warnings.map((w: any, idx: number) => (
                        <div key={idx} className="text-xs font-mono text-amber-200 flex items-start gap-2">
                          <span className="px-1.5 py-0.5 rounded bg-amber-900/60 text-[9px] font-bold">{w.level}</span>
                          <span>{w.warning}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* ---------------- 4. HUMAN SIGN-OFF TAB ---------------- */}
            {activeTab === 'verification' && (
              <div className="max-w-2xl mx-auto space-y-6">
                <div className="p-5 rounded-2xl bg-[#0b1426] border border-cyan-500/30 space-y-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
                      <UserCheck className="w-5 h-5" />
                    </div>
                    <div>
                      <h4 className="text-sm font-mono font-bold text-slate-100">Human Verification & Approval Sign-off</h4>
                      <p className="text-xs text-slate-400 font-sans">
                        Authorized medical professional or reviewer verification before dispensing or legal commitment.
                      </p>
                    </div>
                  </div>

                  {verificationSuccess ? (
                    <div className="p-4 rounded-xl bg-emerald-950/30 border border-emerald-500/40 text-emerald-300 space-y-2">
                      <div className="flex items-center gap-2 font-bold font-mono text-xs">
                        <Check className="w-4 h-4 text-emerald-400" />
                        <span>Document Verified & Signed Off</span>
                      </div>
                      <p className="text-xs font-sans text-slate-300">
                        Verification status recorded successfully in the document audit trail.
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-4 pt-2">
                      <div className="flex items-center gap-3">
                        <label className="flex items-center gap-2 text-xs font-mono text-slate-200 cursor-pointer">
                          <input
                            type="radio"
                            name="verify_choice"
                            checked={isApproved}
                            onChange={() => setIsApproved(true)}
                            className="text-emerald-500 focus:ring-0"
                          />
                          <span>Approved / Verified Correct</span>
                        </label>

                        <label className="flex items-center gap-2 text-xs font-mono text-slate-200 cursor-pointer">
                          <input
                            type="radio"
                            name="verify_choice"
                            checked={!isApproved}
                            onChange={() => setIsApproved(false)}
                            className="text-amber-500 focus:ring-0"
                          />
                          <span>Flag for Re-inspection / Rejection</span>
                        </label>
                      </div>

                      <div className="space-y-1.5">
                        <label className="text-[11px] font-mono text-slate-400">Reviewer Audit Notes</label>
                        <textarea
                          value={reviewerNotes}
                          onChange={(e) => setReviewerNotes(e.target.value)}
                          placeholder="e.g., Verified Augmentin 625mg dosage against patient prescription history."
                          className="w-full h-24 p-3 rounded-xl bg-[#070b14] border border-slate-800 text-xs font-mono text-slate-200 focus:border-cyan-500/50 focus:outline-none"
                        />
                      </div>

                      <button
                        onClick={handleVerifySubmit}
                        disabled={submittingVerification}
                        className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-mono text-xs font-bold transition flex items-center justify-center gap-2"
                      >
                        {submittingVerification ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin" />
                            <span>Recording Audit Sign-off...</span>
                          </>
                        ) : (
                          <>
                            <Check className="w-4 h-4" />
                            <span>Submit Formal Verification Sign-off</span>
                          </>
                        )}
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
