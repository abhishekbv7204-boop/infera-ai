'use client';

import React, { useState, useEffect } from 'react';
import { 
  GraduationCap, 
  Sparkles, 
  BookOpen, 
  CheckCircle2, 
  XCircle, 
  BrainCircuit, 
  Layers, 
  Loader2, 
  ArrowRight, 
  RotateCcw,
  Lightbulb,
  FileText,
  Award,
  ChevronRight
} from 'lucide-react';
import { 
  getDocuments, 
  createLearningSession, 
  getLearningSessions, 
  submitQuizAnswer,
  LearningSessionData,
  QuizQuestion 
} from '@/lib/api';

export default function LearnPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [customText, setCustomText] = useState<string>('');
  const [isCustomMode, setIsCustomMode] = useState<boolean>(false);
  const [difficulty, setDifficulty] = useState<string>('intermediate');
  const [loading, setLoading] = useState<boolean>(false);
  const [sessions, setSessions] = useState<LearningSessionData[]>([]);
  const [activeSession, setActiveSession] = useState<LearningSessionData | null>(null);
  
  // Quiz state
  const [quizAnswers, setQuizAnswers] = useState<Record<string, { selected: number; correct: boolean; explanation?: string }>>({});
  const [quizSubmitting, setQuizSubmitting] = useState<string | null>(null);

  useEffect(() => {
    getDocuments().then((docs) => {
      setDocuments(docs || []);
      if (docs && docs.length > 0) {
        setSelectedDocId(docs[0].id);
      }
    });
    loadSessions();
  }, []);

  const loadSessions = async () => {
    const list = await getLearningSessions();
    setSessions(list || []);
    if (list && list.length > 0 && !activeSession) {
      setActiveSession(list[0]);
    }
  };

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const payload: any = { difficulty };
      if (isCustomMode) {
        payload.custom_text = customText;
        payload.topic_hint = customText.slice(0, 40);
      } else {
        payload.document_id = selectedDocId;
      }
      const newSession = await createLearningSession(payload);
      if (newSession) {
        setActiveSession(newSession);
        setSessions(prev => [newSession, ...prev]);
        setQuizAnswers({});
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerQuiz = async (quizId: string, optionIndex: number) => {
    if (!activeSession || quizAnswers[quizId]) return;
    setQuizSubmitting(quizId);
    try {
      const res = await submitQuizAnswer(activeSession.id, quizId, optionIndex);
      if (res) {
        setQuizAnswers(prev => ({
          ...prev,
          [quizId]: {
            selected: optionIndex,
            correct: res.is_correct,
            explanation: res.explanation
          }
        }));
      }
    } catch (err) {
      console.error(err);
    } finally {
      setQuizSubmitting(null);
    }
  };

  const quizScore = Object.values(quizAnswers).filter(a => a.correct).length;
  const totalQuizzes = activeSession?.quizzes?.length || 0;

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-8 bg-[#070b12] text-slate-100 font-sans min-h-screen">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* Header Banner */}
        <div className="relative overflow-hidden rounded-2xl border border-cyan-500/20 bg-gradient-to-r from-[#0b101d] via-[#0d1627] to-[#0b101d] p-6 md:p-8 backdrop-blur-xl shadow-2xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative z-10">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono tracking-wider uppercase">
                <GraduationCap className="w-4 h-4" />
                <span>Pedagogical Intelligence Suite</span>
              </div>
              <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-white">
                Interactive Learning Studio
              </h1>
              <p className="text-sm text-slate-400 max-w-2xl">
                Transform complex enterprise documents and research specifications into structured curricula, intuitive beginner breakdowns, step-by-step masteries, and grounded assessment quizzes.
              </p>
            </div>

            {/* Quick Generator Controls */}
            <div className="bg-[#050811]/80 border border-slate-800 rounded-xl p-4 flex flex-col gap-3 min-w-[320px]">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Select Source:</span>
                <button 
                  onClick={() => setIsCustomMode(!isCustomMode)}
                  className="text-cyan-400 hover:text-cyan-300 transition underline text-[11px]"
                >
                  {isCustomMode ? "Use Ingested Document" : "Enter Custom Topic"}
                </button>
              </div>

              {!isCustomMode ? (
                <select 
                  value={selectedDocId} 
                  onChange={(e) => setSelectedDocId(e.target.value)}
                  className="bg-slate-900/90 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500"
                >
                  {documents.map((d) => (
                    <option key={d.id} value={d.id}>{d.name} ({d.file_name})</option>
                  ))}
                  {documents.length === 0 && <option value="">No documents found</option>}
                </select>
              ) : (
                <textarea 
                  value={customText}
                  onChange={(e) => setCustomText(e.target.value)}
                  placeholder="Paste educational text, prompt, or topic..."
                  rows={2}
                  className="bg-slate-900/90 border border-slate-700/80 rounded-lg p-2 text-xs text-white focus:outline-none focus:border-cyan-500 resize-none"
                />
              )}

              <div className="flex items-center justify-between gap-2">
                <select 
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                  className="bg-slate-900 border border-slate-700/60 rounded-lg px-2.5 py-1.5 text-xs text-slate-300"
                >
                  <option value="beginner">Beginner (ELI5)</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced (Deep Dive)</option>
                </select>

                <button
                  onClick={handleGenerate}
                  disabled={loading || (!selectedDocId && !customText)}
                  className="flex-1 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50 text-slate-950 font-bold px-4 py-1.5 rounded-lg text-xs transition flex items-center justify-center gap-2 shadow-[0_0_15px_rgba(6,182,212,0.3)]"
                >
                  {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  <span>Generate Curriculum</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Main Content Area */}
        {activeSession ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            
            {/* Left 2 Cols: Curriculum, Explanations, Flashcards */}
            <div className="lg:col-span-2 space-y-6">
              
              {/* Module Title Card */}
              <div className="bg-[#0b101d]/90 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                <div className="flex items-center justify-between gap-4 mb-3">
                  <span className="px-2.5 py-1 rounded-md text-[11px] font-mono tracking-wider uppercase bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
                    {activeSession.difficulty} Track
                  </span>
                  <span className="text-xs text-slate-500">
                    {activeSession.created_at ? new Date(activeSession.created_at).toLocaleDateString() : ""}
                  </span>
                </div>
                <h2 className="text-xl font-bold text-white mb-2">{activeSession.title}</h2>
                <p className="text-sm text-slate-300 leading-relaxed">{activeSession.summary}</p>
              </div>

              {/* Dual Perspective: ELI5 vs Deep-Dive */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-[#0b101d]/70 border border-amber-500/20 rounded-xl p-5 space-y-3">
                  <div className="flex items-center gap-2 text-amber-400 text-xs font-semibold">
                    <Lightbulb className="w-4 h-4" />
                    <span>Intuitive Explanation (ELI5)</span>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-line">
                    {activeSession.simple_explanation || "Simple breakdown not generated."}
                  </p>
                </div>

                <div className="bg-[#0b101d]/70 border border-indigo-500/20 rounded-xl p-5 space-y-3">
                  <div className="flex items-center gap-2 text-indigo-400 text-xs font-semibold">
                    <BrainCircuit className="w-4 h-4" />
                    <span>Technical Architecture & Mechanisms</span>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-line">
                    {activeSession.deep_dive || "Technical deep dive not generated."}
                  </p>
                </div>
              </div>

              {/* Key Terminology Deck */}
              {activeSession.key_terms && activeSession.key_terms.length > 0 && (
                <div className="bg-[#0b101d]/80 border border-slate-800 rounded-xl p-6 space-y-4">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-cyan-400" />
                    <span>Essential Concepts & Vocabulary</span>
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {activeSession.key_terms.map((item, idx) => (
                      <div key={idx} className="p-3.5 rounded-lg bg-slate-900/60 border border-slate-800/80 hover:border-cyan-500/30 transition">
                        <div className="font-semibold text-xs text-cyan-300 mb-1">{item.term}</div>
                        <div className="text-[11px] text-slate-400 leading-relaxed">{item.definition}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Learning Sequence & Roadmap */}
              {activeSession.learning_sequence && activeSession.learning_sequence.length > 0 && (
                <div className="bg-[#0b101d]/80 border border-slate-800 rounded-xl p-6 space-y-3">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Layers className="w-4 h-4 text-purple-400" />
                    <span>Optimal Learning Progression</span>
                  </h3>
                  <div className="space-y-2">
                    {activeSession.learning_sequence.map((step, idx) => (
                      <div key={idx} className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/40 border border-slate-800 text-xs text-slate-300">
                        <div className="w-5 h-5 rounded-full bg-purple-500/20 text-purple-300 flex items-center justify-center text-[10px] font-bold shrink-0 mt-0.5">
                          {idx + 1}
                        </div>
                        <span>{step}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Right 1 Col: Interactive Quiz Arena & Session History */}
            <div className="space-y-6">
              
              {/* Quiz Arena Card */}
              <div className="bg-[#0b101d] border border-cyan-500/30 rounded-xl p-6 space-y-5 shadow-xl">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2 text-sm font-bold text-white">
                    <Award className="w-4 h-4 text-cyan-400" />
                    <span>Knowledge Check & Quizzes</span>
                  </div>
                  {totalQuizzes > 0 && (
                    <span className="text-xs font-mono text-cyan-400 bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-500/20">
                      Score: {quizScore} / {totalQuizzes}
                    </span>
                  )}
                </div>

                {activeSession.quizzes && activeSession.quizzes.length > 0 ? (
                  <div className="space-y-6">
                    {activeSession.quizzes.map((q, qIdx) => {
                      const answerState = quizAnswers[q.id];
                      return (
                        <div key={q.id} className="space-y-3 p-4 rounded-xl bg-slate-900/50 border border-slate-800">
                          <p className="text-xs font-semibold text-slate-200">
                            <span className="text-cyan-400 mr-1.5">Q{qIdx + 1}.</span>
                            {q.question}
                          </p>

                          <div className="space-y-2">
                            {q.options.map((opt, optIdx) => {
                              const isSelected = answerState?.selected === optIdx;
                              const isCorrect = optIdx === q.correct_index;
                              
                              let btnStyle = "bg-slate-900 border-slate-800 text-slate-300 hover:border-slate-700";
                              if (answerState) {
                                if (isCorrect) {
                                  btnStyle = "bg-emerald-950/40 border-emerald-500/50 text-emerald-300";
                                } else if (isSelected && !answerState.correct) {
                                  btnStyle = "bg-rose-950/40 border-rose-500/50 text-rose-300";
                                }
                              }

                              return (
                                <button
                                  key={optIdx}
                                  onClick={() => handleAnswerQuiz(q.id, optIdx)}
                                  disabled={Boolean(answerState) || quizSubmitting === q.id}
                                  className={`w-full text-left p-2.5 rounded-lg border text-xs transition flex items-center justify-between ${btnStyle}`}
                                >
                                  <span>{opt}</span>
                                  {answerState && isCorrect && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />}
                                  {answerState && isSelected && !answerState.correct && <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />}
                                </button>
                              );
                            })}
                          </div>

                          {answerState && (
                            <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 text-[11px] text-slate-400 leading-relaxed">
                              <span className="font-semibold text-slate-300">Explanation: </span>
                              {answerState.explanation || q.explanation}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">No quizzes available for this module.</p>
                )}
              </div>

              {/* Past Learning Sessions */}
              {sessions.length > 1 && (
                <div className="bg-[#0b101d]/60 border border-slate-800 rounded-xl p-4 space-y-3">
                  <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Recent Modules
                  </h4>
                  <div className="space-y-1.5 max-h-60 overflow-y-auto">
                    {sessions.map((s) => (
                      <button
                        key={s.id}
                        onClick={() => {
                          setActiveSession(s);
                          setQuizAnswers({});
                        }}
                        className={`w-full text-left px-3 py-2 rounded-lg text-xs transition flex items-center justify-between ${
                          activeSession?.id === s.id ? 'bg-cyan-500/10 border border-cyan-500/30 text-cyan-300' : 'text-slate-400 hover:bg-slate-900/60'
                        }`}
                      >
                        <span className="truncate pr-2">{s.title}</span>
                        <ChevronRight className="w-3 h-3 shrink-0 opacity-50" />
                      </button>
                    ))}
                  </div>
                </div>
              )}

            </div>
          </div>
        ) : (
          <div className="text-center py-20 bg-[#0b101d]/40 border border-dashed border-slate-800 rounded-2xl">
            <GraduationCap className="w-12 h-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-base font-semibold text-slate-300 mb-1">No Learning Session Active</h3>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Select an ingested document or enter a custom concept above to generate your first interactive educational module.
            </p>
          </div>
        )}

      </div>
    </div>
  );
}
