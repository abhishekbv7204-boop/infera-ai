'use client';

import React, { useState, useEffect } from "react";
import { 
  UserCheck, 
  Award, 
  HelpCircle, 
  Send, 
  Volume2, 
  VolumeX, 
  RefreshCw, 
  CheckCircle, 
  AlertCircle, 
  BookOpen, 
  FileText, 
  Sparkles,
  ChevronRight,
  TrendingUp,
  Download,
  ArrowRight
} from "lucide-react";
import { getDocuments, startVivaSession, evaluateVivaRound, finishVivaSession } from "@/lib/api";

interface RoundResult {
  round: number;
  question: string;
  user_answer: string;
  score: number;
  verdict: string;
  feedback: string;
  strengths: string[];
  missing_points: string[];
  source_citation?: any;
}

export default function VivaSimulatorPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>("");
  const [difficulty, setDifficulty] = useState<string>("external_examiner");
  const [totalRounds, setTotalRounds] = useState<number>(5);
  
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [currentRound, setCurrentRound] = useState<number>(1);
  const [currentQuestion, setCurrentQuestion] = useState<string>("");
  const [examinerName, setExaminerName] = useState<string>("Dr. Arthur Vance (External Examiner)");
  const [docName, setDocName] = useState<string>("");
  
  const [userAnswer, setUserAnswer] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [lastEvaluation, setLastEvaluation] = useState<RoundResult | null>(null);
  const [vivaHistory, setVivaHistory] = useState<RoundResult[]>([]);
  const [isFinished, setIsFinished] = useState<boolean>(false);
  const [scorecard, setScorecard] = useState<any | null>(null);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);

  useEffect(() => {
    async function loadDocs() {
      try {
        const docs = await getDocuments();
        setDocuments(docs || []);
        if (docs && docs.length > 0) {
          setSelectedDocId(docs[0].id);
        }
      } catch (e) {
        console.error("Failed to load documents", e);
      }
    }
    loadDocs();
  }, []);

  const speakText = (text: string) => {
    if (typeof window === "undefined" || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    if (isSpeaking) {
      setIsSpeaking(false);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const handleStartViva = async () => {
    if (!selectedDocId) return;
    setIsLoading(true);
    setScorecard(null);
    setVivaHistory([]);
    setLastEvaluation(null);
    setIsFinished(false);

    try {
      const res = await startVivaSession(selectedDocId, difficulty, totalRounds);
      setSessionId(res.session_id);
      setCurrentRound(res.round);
      setCurrentQuestion(res.question);
      setExaminerName(res.examiner_name);
      setDocName(res.document_name);
      speakText(res.question);
    } catch (err: any) {
      alert(err.message || "Failed to start viva session");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmitAnswer = async () => {
    if (!userAnswer.trim() || !sessionId) return;
    setIsLoading(true);

    try {
      const res = await evaluateVivaRound(sessionId, currentRound, userAnswer);
      const evalData: RoundResult = {
        round: res.round,
        question: currentQuestion,
        user_answer: userAnswer,
        score: res.score,
        verdict: res.verdict,
        feedback: res.feedback,
        strengths: res.strengths,
        missing_points: res.missing_points,
        source_citation: res.source_citation
      };

      setLastEvaluation(evalData);
      setVivaHistory(prev => [...prev, evalData]);
      setUserAnswer("");

      if (res.is_finished) {
        setIsFinished(true);
        const card = await finishVivaSession(sessionId);
        setScorecard(card);
      } else if (res.next_question) {
        setCurrentRound(res.round + 1);
        setCurrentQuestion(res.next_question);
        speakText(res.next_question);
      }
    } catch (err: any) {
      alert(err.message || "Failed to evaluate answer");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#070d18] text-slate-100 p-6 md:p-10">
      <div className="max-w-5xl mx-auto space-y-8">
        
        {/* Header Banner */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-6 rounded-2xl bg-gradient-to-r from-cyan-950/40 via-slate-900/60 to-purple-950/40 border border-cyan-500/20 shadow-2xl backdrop-blur-xl">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-cyan-400 font-semibold tracking-wide text-xs uppercase">
              <Award className="w-4 h-4 text-cyan-400" />
              <span>Infera Academic Defense Suite</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">AI Viva &amp; Oral Exam Simulator</h1>
            <p className="text-slate-400 text-sm max-w-xl">
              Simulate rigorous university viva voce defenses. Experience realistic external examiner questioning, instant grading, missed point analysis, and source-grounded citations.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="px-3.5 py-1.5 rounded-full bg-cyan-500/10 border border-cyan-400/30 text-cyan-300 text-xs font-semibold">
              🎓 Viva Readiness Standard
            </span>
          </div>
        </div>

        {/* Configuration Step (When session not active) */}
        {!sessionId && (
          <div className="p-8 rounded-2xl bg-slate-900/60 border border-slate-800 shadow-xl space-y-6">
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <UserCheck className="w-5 h-5 text-cyan-400" />
              <span>Configure Your Viva Examination</span>
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Document Select */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">Target Document / Notes</label>
                <select 
                  value={selectedDocId} 
                  onChange={(e) => setSelectedDocId(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-slate-800/80 border border-slate-700 text-white text-sm focus:outline-none focus:border-cyan-400"
                >
                  {documents.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name} ({d.page_count} pages)
                    </option>
                  ))}
                </select>
              </div>

              {/* Examiner Rigor */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">Examiner Persona &amp; Rigor</label>
                <select 
                  value={difficulty} 
                  onChange={(e) => setDifficulty(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-slate-800/80 border border-slate-700 text-white text-sm focus:outline-none focus:border-cyan-400"
                >
                  <option value="external_examiner">Strict University External Examiner (Demanding)</option>
                  <option value="rigorous">Technical Lead / Academic Professor</option>
                  <option value="standard">Standard Course Reviewer</option>
                </select>
              </div>

              {/* Total Questions */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">Questions Count</label>
                <select 
                  value={totalRounds} 
                  onChange={(e) => setTotalRounds(Number(e.target.value))}
                  className="w-full px-4 py-2.5 rounded-xl bg-slate-800/80 border border-slate-700 text-white text-sm focus:outline-none focus:border-cyan-400"
                >
                  <option value={3}>3 Questions (Quick Oral Drill)</option>
                  <option value={5}>5 Questions (Standard Defense)</option>
                  <option value={8}>8 Questions (Comprehensive Exam)</option>
                </select>
              </div>
            </div>

            <div className="pt-4 flex justify-end">
              <button
                onClick={handleStartViva}
                disabled={isLoading || !selectedDocId}
                className="px-6 py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-sm flex items-center gap-2 shadow-[0_0_20px_rgba(0,229,255,0.4)] transition-all duration-300 disabled:opacity-50"
              >
                {isLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                <span>Enter Examination Room</span>
              </button>
            </div>
          </div>
        )}

        {/* Live Examination Room */}
        {sessionId && !isFinished && (
          <div className="space-y-6">
            {/* Examiner Question Card */}
            <div className="p-8 rounded-2xl bg-gradient-to-br from-slate-900/90 via-[#0a1424] to-slate-900/90 border border-cyan-500/30 shadow-2xl space-y-5 relative">
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-cyan-500/20 border border-cyan-400/40 flex items-center justify-center text-cyan-300 font-bold">
                    🎓
                  </div>
                  <div>
                    <h3 className="text-white font-bold text-base">{examinerName}</h3>
                    <p className="text-xs text-slate-400">Oral Defense • {docName}</p>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span className="px-3 py-1 rounded-lg bg-cyan-500/10 border border-cyan-400/30 text-cyan-300 text-xs font-semibold">
                    Question {currentRound} of {totalRounds}
                  </span>
                  <button 
                    onClick={() => speakText(currentQuestion)}
                    className="p-2 rounded-lg bg-slate-800 text-slate-300 hover:text-white transition"
                    title={isSpeaking ? "Mute audio" : "Read question aloud"}
                  >
                    {isSpeaking ? <VolumeX className="w-4 h-4 text-cyan-400" /> : <Volume2 className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* The Question */}
              <div className="py-2">
                <p className="text-xl md:text-2xl font-semibold text-slate-100 leading-relaxed">
                  "{currentQuestion}"
                </p>
              </div>

              {/* Candidate Response Area */}
              <div className="space-y-3 pt-4 border-t border-slate-800/80">
                <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center justify-between">
                  <span>Your Verbal / Technical Response:</span>
                  <span className="text-cyan-400 text-[11px]">Be precise with mechanisms and bit fields</span>
                </label>
                <textarea
                  value={userAnswer}
                  onChange={(e) => setUserAnswer(e.target.value)}
                  placeholder="State your answer clearly (e.g. explain the protocol steps, formula variables, or architectural rules)..."
                  rows={4}
                  className="w-full p-4 rounded-xl bg-slate-950/70 border border-slate-700 text-slate-100 text-sm focus:outline-none focus:border-cyan-400 placeholder:text-slate-600 transition"
                />

                <div className="flex justify-between items-center pt-2">
                  <button
                    onClick={() => {
                      if (confirm("Reset current viva session?")) {
                        setSessionId(null);
                      }
                    }}
                    className="text-xs text-slate-500 hover:text-red-400 transition"
                  >
                    Cancel Session
                  </button>

                  <button
                    onClick={handleSubmitAnswer}
                    disabled={isLoading || !userAnswer.trim()}
                    className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-sm flex items-center gap-2 shadow-[0_0_15px_rgba(0,229,255,0.3)] transition disabled:opacity-40"
                  >
                    {isLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                    <span>Submit Answer to Examiner</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Last Round Critique Box */}
            {lastEvaluation && (
              <div className="p-6 rounded-2xl bg-slate-900/70 border border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <CheckCircle className="w-4 h-4 text-emerald-400" />
                    <span>Examiner's Assessment on Question {lastEvaluation.round}</span>
                  </h4>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-slate-400">Score:</span>
                    <span className={`px-2.5 py-1 rounded-md text-xs font-bold ${
                      lastEvaluation.score >= 8.0 ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' :
                      lastEvaluation.score >= 6.0 ? 'bg-yellow-500/20 text-yellow-300 border border-yellow-500/40' :
                      'bg-red-500/20 text-red-300 border border-red-500/40'
                    }`}>
                      {lastEvaluation.score} / 10.0 • {lastEvaluation.verdict}
                    </span>
                  </div>
                </div>

                <p className="text-sm text-slate-300 italic bg-slate-950/40 p-3 rounded-lg border border-slate-800">
                  "{lastEvaluation.feedback}"
                </p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  {lastEvaluation.strengths.length > 0 && (
                    <div className="p-3 rounded-lg bg-emerald-950/20 border border-emerald-500/20 space-y-1">
                      <span className="font-bold text-emerald-400">✓ Strong Elements Mentioned:</span>
                      <ul className="list-disc pl-4 space-y-1 text-slate-300">
                        {lastEvaluation.strengths.map((s, idx) => <li key={idx}>{s}</li>)}
                      </ul>
                    </div>
                  )}

                  {lastEvaluation.missing_points.length > 0 && (
                    <div className="p-3 rounded-lg bg-yellow-950/20 border border-yellow-500/20 space-y-1">
                      <span className="font-bold text-yellow-400">⚠ Points Omitted / Missing:</span>
                      <ul className="list-disc pl-4 space-y-1 text-slate-300">
                        {lastEvaluation.missing_points.map((m, idx) => <li key={idx}>{m}</li>)}
                      </ul>
                    </div>
                  )}
                </div>

                {lastEvaluation.source_citation && (
                  <div className="pt-2 text-xs text-slate-400 flex items-center gap-2">
                    <BookOpen className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Verified against lecture notes: <strong>Page {lastEvaluation.source_citation.page} ({lastEvaluation.source_citation.section})</strong></span>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Final Viva Scorecard & Defense Certificate */}
        {scorecard && (
          <div className="p-8 rounded-2xl bg-gradient-to-br from-slate-900 via-[#0a1628] to-slate-900 border border-cyan-400/40 shadow-[0_0_35px_rgba(0,229,255,0.2)] space-y-8">
            <div className="text-center space-y-2 border-b border-slate-800 pb-6">
              <span className="text-cyan-400 text-xs font-bold uppercase tracking-widest">Official Oral Examination Scorecard</span>
              <h2 className="text-3xl font-extrabold text-white">Defense Evaluation Summary</h2>
              <p className="text-sm text-slate-400">Document: {scorecard.document_name}</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-center">
              <div className="p-5 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1">
                <span className="text-xs text-slate-400 uppercase font-semibold">Total Viva Score</span>
                <p className="text-3xl font-extrabold text-cyan-400">{scorecard.total_score}</p>
                <span className="text-[11px] text-slate-500">out of {scorecard.rounds_breakdown.length * 10}</span>
              </div>

              <div className="p-5 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1">
                <span className="text-xs text-slate-400 uppercase font-semibold">Mastery Percentage</span>
                <p className="text-3xl font-extrabold text-emerald-400">{scorecard.percentage}%</p>
                <span className="text-[11px] text-slate-500">Technical Rigor Index</span>
              </div>

              <div className="p-5 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1">
                <span className="text-xs text-slate-400 uppercase font-semibold">Overall Grade</span>
                <p className="text-2xl font-extrabold text-yellow-300">{scorecard.final_grade.split(' ')[0]}</p>
                <span className="text-[11px] text-slate-500">{scorecard.final_grade.split('(')[1]?.replace(')', '') || 'Honors'}</span>
              </div>
            </div>

            {/* Official Examiner Verdict */}
            <div className="p-6 rounded-xl bg-slate-950/80 border border-cyan-500/20 space-y-2">
              <h4 className="text-sm font-bold text-cyan-300 uppercase tracking-wide">Examiner's Official Statement</h4>
              <p className="text-slate-200 text-sm leading-relaxed italic">
                "{scorecard.examiner_verdict}"
              </p>
            </div>

            {/* Strengths & Revision Advice */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="p-5 rounded-xl bg-emerald-950/20 border border-emerald-500/30 space-y-3">
                <h4 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                  <CheckCircle className="w-4 h-4" />
                  <span>Key Technical Strengths:</span>
                </h4>
                <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                  {scorecard.strengths_summary.map((st: string, idx: number) => <li key={idx}>{st}</li>)}
                </ul>
              </div>

              <div className="p-5 rounded-xl bg-yellow-950/20 border border-yellow-500/30 space-y-3">
                <h4 className="text-sm font-bold text-yellow-400 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4" />
                  <span>Topics to Revise Before Finals:</span>
                </h4>
                <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                  {scorecard.areas_to_revise.map((ar: string, idx: number) => <li key={idx}>{ar}</li>)}
                </ul>
              </div>
            </div>

            {/* Restart Button */}
            <div className="flex justify-end gap-4 pt-4 border-t border-slate-800">
              <button
                onClick={() => {
                  setSessionId(null);
                  setScorecard(null);
                }}
                className="px-6 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-semibold text-sm transition"
              >
                Start Another Viva Defense
              </button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}

