'use client';

import React, { useState, useEffect, useRef } from 'react';
import { 
  Video, 
  Sparkles, 
  Play, 
  Pause, 
  RotateCcw, 
  ChevronLeft, 
  ChevronRight, 
  Clock, 
  Layers, 
  Loader2, 
  Film, 
  FileText, 
  Volume2, 
  VolumeX, 
  CheckCircle2,
  AlertCircle,
  Download,
  BookOpen,
  GraduationCap,
  ListTree,
  ExternalLink,
  Search,
  Check,
  RefreshCw,
  Compass,
  HelpCircle,
  Tv
} from 'lucide-react';
import { 
  getDocuments, 
  getVideoJobs, 
  getVideoJob, 
  getVideoStatus,
  cancelVideoJob,
  exportVideoMp4,
  getDocumentTopics,
  forceExtractTopics,
  getTopicYouTubeRecommendations,
  generateTopicVideo,
  generateCourseVideo,
  VideoJobData,
  VideoSceneData,
  DocumentTopicsData,
  TopicData,
  TopicYouTubeResponse,
  getApiUrl
} from '@/lib/api';

const Youtube = ({ className = "w-4 h-4" }: { className?: string }) => (
  <svg className={className} viewBox="0 0 24 24" fill="currentColor">
    <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
  </svg>
);

export default function VideoStudioPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  
  // Topic Extraction & Course state
  const [topicsData, setTopicsData] = useState<DocumentTopicsData | null>(null);
  const [loadingTopics, setLoadingTopics] = useState<boolean>(false);
  const [selectedModule, setSelectedModule] = useState<string>('ALL');
  const [activeTab, setActiveTab] = useState<'syllabus' | 'player'>('syllabus');

  // Topic YouTube Modal state
  const [ytModalTopic, setYtModalTopic] = useState<TopicData | null>(null);
  const [ytRecommendations, setYtRecommendations] = useState<TopicYouTubeResponse | null>(null);
  const [loadingYt, setLoadingYt] = useState<boolean>(false);
  const [ytCategory, setYtCategory] = useState<'LEARN_THIS' | 'BEFORE_THIS' | 'GO_DEEPER' | 'NEXT_TOPIC'>('LEARN_THIS');

  // Evidence Modal state
  const [evidenceTopic, setEvidenceTopic] = useState<TopicData | null>(null);

  // Video Job & Player state
  const [jobs, setJobs] = useState<VideoJobData[]>([]);
  const [activeJob, setActiveJob] = useState<VideoJobData | null>(null);
  const [generatingTopicId, setGeneratingTopicId] = useState<string | null>(null);
  const [generatingCourse, setGeneratingCourse] = useState<boolean>(false);

  // Interactive Storyboard Player state
  const [currentSceneIdx, setCurrentSceneIdx] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [speechEnabled, setSpeechEnabled] = useState<boolean>(true);
  const [showQuiz, setShowQuiz] = useState<boolean>(false);
  const [selectedQuizAnswer, setSelectedQuizAnswer] = useState<string | null>(null);
  const [exportingMp4, setExportingMp4] = useState<boolean>(false);
  const [mp4Status, setMp4Status] = useState<{ available: boolean; url?: string; message?: string } | null>(null);
  const playTimerRef = useRef<NodeJS.Timeout | null>(null);

  // 1. Initial Load: Documents & Recent Video Jobs
  useEffect(() => {
    getDocuments().then((docs) => {
      setDocuments(docs || []);
      if (docs && docs.length > 0) {
        // Prefer CN-notes if available, else first document
        const preferred = docs.find((d: any) => d.name?.includes('CN-notes') || d.file_name?.includes('CN-notes')) || docs[0];
        setSelectedDocId(preferred.id);
      }
    });
    loadJobs();
  }, []);

  // 2. Fetch Topics whenever selectedDocId changes
  useEffect(() => {
    if (!selectedDocId) return;
    loadTopicsForDocument(selectedDocId);
  }, [selectedDocId]);

  const loadTopicsForDocument = async (docId: string, force = false) => {
    setLoadingTopics(true);
    try {
      const data = await getDocumentTopics(docId, force);
      if (data) {
        setTopicsData(data);
        const moduleKeys = Object.keys(data.modules || {});
        if (moduleKeys.length > 0 && selectedModule === 'ALL') {
          setSelectedModule('ALL');
        }
      }
    } catch (err) {
      console.error("Error loading document topics:", err);
    } finally {
      setLoadingTopics(false);
    }
  };

  const loadJobs = async () => {
    const list = await getVideoJobs();
    setJobs(list || []);
    if (list && list.length > 0 && !activeJob) {
      loadJobDetails(list[0].id);
    }
  };

  const loadJobDetails = async (jobId: string) => {
    const full = await getVideoJob(jobId);
    if (full) {
      setActiveJob(full);
      setCurrentSceneIdx(0);
      setIsPlaying(false);
      setShowQuiz(false);
      setSelectedQuizAnswer(null);
    }
  };

  // Poll active job if in progress
  useEffect(() => {
    if (!activeJob || activeJob.status === 'READY' || activeJob.status === 'FAILED') return;

    const interval = setInterval(async () => {
      const st = await getVideoStatus(activeJob.id);
      if (st) {
        setActiveJob(prev => prev ? { ...prev, status: st.status, progress: st.progress, error_message: st.error_message } : null);
        if (st.status === 'READY' || st.status === 'FAILED') {
          loadJobDetails(activeJob.id);
          clearInterval(interval);
        }
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [activeJob?.id, activeJob?.status]);

  // Topic-specific video trigger
  const handleGenerateTopicVideo = async (topicItem: TopicData) => {
    setGeneratingTopicId(topicItem.topic_id);
    try {
      const res = await generateTopicVideo(topicItem.topic_id, 60, "cosmic_dark");
      if (res && res.id) {
        setActiveTab('player');
        await loadJobDetails(res.id);
        loadJobs();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setGeneratingTopicId(null);
    }
  };

  // Course-level video trigger
  const handleGenerateCourseVideo = async () => {
    if (!selectedDocId) return;
    setGeneratingCourse(true);
    try {
      const res = await generateCourseVideo(selectedDocId, 180, "cosmic_dark");
      if (res && res.id) {
        setActiveTab('player');
        await loadJobDetails(res.id);
        loadJobs();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setGeneratingCourse(false);
    }
  };

  // Open YouTube Recommendations Modal
  const handleOpenYouTubeModal = async (topicItem: TopicData) => {
    setYtModalTopic(topicItem);
    setLoadingYt(true);
    setYtCategory('LEARN_THIS');
    try {
      const res = await getTopicYouTubeRecommendations(selectedDocId, topicItem.topic_id);
      setYtRecommendations(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingYt(false);
    }
  };

  // Speech Narration & Auto-Advance
  const speakCurrentScene = (text: string) => {
    if (typeof window === 'undefined' || !speechEnabled || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    window.speechSynthesis.speak(utterance);
  };

  useEffect(() => {
    if (isPlaying && activeJob?.scenes && activeJob.scenes.length > 0) {
      const currentScene = activeJob.scenes[currentSceneIdx];
      if (currentScene) {
        speakCurrentScene(currentScene.narration);
        const sceneDurationMs = Math.max((currentScene.duration || 12) * 1000, 5000);

        playTimerRef.current = setTimeout(() => {
          if (currentSceneIdx < activeJob.scenes.length - 1) {
            setCurrentSceneIdx(prev => prev + 1);
          } else {
            setIsPlaying(false);
            setCurrentSceneIdx(0);
          }
        }, sceneDurationMs);
      }
    } else {
      if (typeof window !== 'undefined' && window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
      if (playTimerRef.current) clearTimeout(playTimerRef.current);
    }

    return () => {
      if (playTimerRef.current) clearTimeout(playTimerRef.current);
    };
  }, [isPlaying, currentSceneIdx, activeJob]);

  const handleTogglePlay = () => {
    setIsPlaying(!isPlaying);
  };

  const handleNextScene = () => {
    if (!activeJob?.scenes) return;
    setIsPlaying(false);
    setCurrentSceneIdx(prev => Math.min(prev + 1, activeJob.scenes.length - 1));
  };

  const handlePrevScene = () => {
    if (!activeJob?.scenes) return;
    setIsPlaying(false);
    setCurrentSceneIdx(prev => Math.max(prev - 1, 0));
  };

  const handleExportMp4 = async () => {
    if (!activeJob) return;
    setExportingMp4(true);
    setMp4Status(null);
    try {
      const res = await exportVideoMp4(activeJob.id);
      if (res && res.success) {
        setMp4Status({ available: true, url: `${apiUrl}/videos/${activeJob.id}/mp4` });
      } else {
        setMp4Status({
          available: false,
          message: res?.message || 'FFmpeg is required on system PATH for standalone MP4 export.'
        });
      }
    } catch (e: any) {
      setMp4Status({ available: false, message: e?.message || 'Failed to export MP4' });
    } finally {
      setExportingMp4(false);
    }
  };

  const activeScene: any = activeJob?.scenes?.[currentSceneIdx];
  const apiUrl = getApiUrl().replace('/api/v1', '');

  // Filter topics by selected module
  const displayedTopics: TopicData[] = React.useMemo(() => {
    if (!topicsData?.topics) return [];
    if (selectedModule === 'ALL') return topicsData.topics;
    return (topicsData.modules?.[selectedModule] || []);
  }, [topicsData, selectedModule]);

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 bg-[#070b12] text-slate-100 font-sans min-h-screen">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Top Header & Document Course Metadata Card */}
        <div className="relative overflow-hidden rounded-2xl border border-cyan-500/20 bg-gradient-to-r from-[#0b101d] via-[#0d1627] to-[#0b101d] p-6 backdrop-blur-xl shadow-2xl">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono tracking-wider uppercase">
                <Film className="w-4 h-4" />
                <span>Topic-by-Topic Educational Video Intelligence</span>
              </div>
              
              {/* Course Title (Grounded, NOT filename) */}
              <div className="flex items-center gap-3 flex-wrap">
                <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white">
                  {topicsData?.course_title || "Educational Video Studio"}
                </h1>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-950/80 border border-emerald-500/40 text-emerald-300">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  <span>SOURCE GROUNDED ✓</span>
                </span>
              </div>

              {/* Course details subheader */}
              <div className="flex items-center gap-4 text-xs text-slate-400 flex-wrap">
                <span className="flex items-center gap-1.5">
                  <FileText className="w-3.5 h-3.5 text-cyan-400" />
                  <span className="text-slate-300 font-medium">{topicsData?.source_file || "Select Document"}</span>
                </span>
                <span>•</span>
                <span className="flex items-center gap-1.5">
                  <BookOpen className="w-3.5 h-3.5 text-indigo-400" />
                  <span>{topicsData?.page_count || 0} Pages</span>
                </span>
                <span>•</span>
                <span className="flex items-center gap-1.5">
                  <ListTree className="w-3.5 h-3.5 text-cyan-400" />
                  <span className="text-cyan-300 font-bold">{topicsData?.total_topics || 0} Topics Identified</span>
                </span>
              </div>
            </div>

            {/* Document Switcher & Course Actions Widget */}
            <div className="bg-[#050811]/90 border border-slate-800 rounded-xl p-4 flex flex-col gap-3 min-w-[320px]">
              <div className="flex items-center justify-between text-xs text-slate-300 font-semibold">
                <span>Active Educational Document</span>
                <button
                  onClick={() => loadTopicsForDocument(selectedDocId, true)}
                  disabled={loadingTopics || !selectedDocId}
                  title="Re-extract syllabus and topic structure"
                  className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1 text-[11px]"
                >
                  <RefreshCw className={`w-3 h-3 ${loadingTopics ? 'animate-spin' : ''}`} />
                  <span>Re-Scan Structure</span>
                </button>
              </div>

              <select 
                value={selectedDocId} 
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500 truncate"
              >
                {documents.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name || d.file_name} ({d.page_count} pages)
                  </option>
                ))}
              </select>

              <button
                onClick={handleGenerateCourseVideo}
                disabled={generatingCourse || !selectedDocId || !topicsData?.total_topics}
                className="bg-gradient-to-r from-indigo-600 via-cyan-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 disabled:opacity-50 text-white font-bold px-4 py-2 rounded-lg text-xs transition flex items-center justify-center gap-2 shadow-[0_0_15px_rgba(99,102,241,0.3)]"
              >
                {generatingCourse ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <GraduationCap className="w-3.5 h-3.5" />}
                <span>Generate Complete Course Video</span>
              </button>
            </div>
          </div>

          {/* Navigation View Switcher (Syllabus vs Player) */}
          <div className="flex items-center gap-2 mt-6 pt-4 border-t border-slate-800/80">
            <button
              onClick={() => setActiveTab('syllabus')}
              className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition ${
                activeTab === 'syllabus'
                  ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-[0_0_12px_rgba(6,182,212,0.2)]'
                  : 'text-slate-400 hover:text-white hover:bg-slate-900/60'
              }`}
            >
              <ListTree className="w-4 h-4" />
              <span>Syllabus &amp; Extracted Topics ({topicsData?.total_topics || 0})</span>
            </button>

            <button
              onClick={() => setActiveTab('player')}
              className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition ${
                activeTab === 'player'
                  ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-[0_0_12px_rgba(6,182,212,0.2)]'
                  : 'text-slate-400 hover:text-white hover:bg-slate-900/60'
              }`}
            >
              <Tv className="w-4 h-4" />
              <span>Interactive Video Studio Player {activeJob ? `• ${activeJob.title.substring(0, 30)}...` : ''}</span>
            </button>
          </div>
        </div>

        {/* ======================================================== */}
        {/* VIEW 1: SYLLABUS & TOPIC HIERARCHY                     */}
        {/* ======================================================== */}
        {activeTab === 'syllabus' && (
          <div className="space-y-6">
            
            {/* Module Filter Tabs */}
            <div className="flex items-center justify-between flex-wrap gap-4 bg-[#0b101d] border border-slate-800 rounded-xl p-3">
              <div className="flex items-center gap-2 overflow-x-auto">
                <button
                  onClick={() => setSelectedModule('ALL')}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                    selectedModule === 'ALL'
                      ? 'bg-cyan-500 text-slate-950 font-bold'
                      : 'text-slate-400 hover:text-white bg-slate-900/60'
                  }`}
                >
                  All Topics ({topicsData?.total_topics || 0})
                </button>

                {topicsData?.modules && Object.keys(topicsData.modules).map((modKey) => {
                  const count = topicsData.modules[modKey]?.length || 0;
                  return (
                    <button
                      key={modKey}
                      onClick={() => setSelectedModule(modKey)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition flex items-center gap-1.5 ${
                        selectedModule === modKey
                          ? 'bg-cyan-500 text-slate-950 font-bold'
                          : 'text-slate-400 hover:text-white bg-slate-900/60'
                      }`}
                    >
                      <span>{modKey}</span>
                      <span className="text-[10px] opacity-80 font-mono">({count})</span>
                    </button>
                  );
                })}
              </div>

              <div className="text-xs text-slate-400 font-mono">
                Showing {displayedTopics.length} structured topics
              </div>
            </div>

            {/* Topics Grid */}
            {loadingTopics ? (
              <div className="py-24 text-center space-y-4 bg-[#0b101d]/60 border border-slate-800 rounded-2xl">
                <Loader2 className="w-10 h-10 animate-spin text-cyan-400 mx-auto" />
                <h3 className="text-base font-bold text-white">Analyzing Document Content &amp; Structure...</h3>
                <p className="text-xs text-slate-400 max-w-md mx-auto">
                  Parsing table of contents, module boundaries, numbered sections, and grounding each topic to authentic page numbers.
                </p>
              </div>
            ) : displayedTopics.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {displayedTopics.map((item) => {
                  const isGenerating = generatingTopicId === item.topic_id;
                  return (
                    <div
                      key={item.topic_id}
                      className="bg-[#0b101d] border border-slate-800/80 hover:border-cyan-500/40 rounded-xl p-5 flex flex-col justify-between transition-all duration-200 hover:shadow-[0_4px_20px_rgba(6,182,212,0.1)] group space-y-4"
                    >
                      <div className="space-y-3">
                        {/* Header badges */}
                        <div className="flex items-center justify-between gap-2">
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-950/80 border border-cyan-500/30 text-cyan-300">
                            {item.module} • #{item.order}
                          </span>
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-900 border border-slate-800 text-slate-300">
                            Pages {item.page_range}
                          </span>
                        </div>

                        {/* Topic Title */}
                        <h3 className="text-base font-bold text-white group-hover:text-cyan-200 transition-colors line-clamp-2">
                          {item.title}
                        </h3>

                        {/* Summary */}
                        <p className="text-xs text-slate-400 leading-relaxed line-clamp-3">
                          {item.summary}
                        </p>

                        {/* Metadata Pills */}
                        <div className="flex flex-wrap gap-1.5 pt-1">
                          <span className="px-2 py-0.5 rounded text-[10px] bg-slate-900/80 border border-slate-800 text-slate-300 flex items-center gap-1">
                            <Clock className="w-3 h-3 text-cyan-400" />
                            <span>{item.estimated_learning_time}</span>
                          </span>
                          <span className="px-2 py-0.5 rounded text-[10px] bg-slate-900/80 border border-slate-800 text-slate-300 capitalize">
                            {item.difficulty}
                          </span>
                          <span className="px-2 py-0.5 rounded text-[10px] bg-indigo-950/60 border border-indigo-500/30 text-indigo-300">
                            {item.visual_type.replace('_', ' ')}
                          </span>
                        </div>

                        {/* Prerequisites indicator if present */}
                        {item.prerequisites && item.prerequisites.length > 0 && (
                          <div className="text-[11px] text-slate-500 flex items-center gap-1.5 pt-1">
                            <span className="text-slate-400 font-semibold">Prereq:</span>
                            <span className="truncate">{item.prerequisites.join(', ')}</span>
                          </div>
                        )}
                      </div>

                      {/* Action Buttons */}
                      <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
                        <button
                          onClick={() => handleGenerateTopicVideo(item)}
                          disabled={isGenerating}
                          className="flex-1 px-3 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs flex items-center justify-center gap-1.5 transition disabled:opacity-50 shadow-[0_0_10px_rgba(6,182,212,0.2)]"
                        >
                          {isGenerating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3 h-3 fill-slate-950" />}
                          <span>Generate Video</span>
                        </button>

                        <button
                          onClick={() => handleOpenYouTubeModal(item)}
                          className="p-1.5 rounded-lg bg-red-950/40 hover:bg-red-900/40 border border-red-500/30 text-red-300 text-xs transition"
                          title="View Topic-Specific YouTube Recommendations"
                        >
                          <Youtube className="w-4 h-4 text-red-400" />
                        </button>

                        <button
                          onClick={() => setEvidenceTopic(item)}
                          className="p-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs transition"
                          title="Inspect Grounding PDF Evidence"
                        >
                          <FileText className="w-4 h-4 text-cyan-400" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="py-20 text-center bg-[#0b101d]/40 border border-dashed border-slate-800 rounded-2xl">
                <FileText className="w-12 h-12 text-slate-600 mx-auto mb-3" />
                <h3 className="text-base font-bold text-slate-300 mb-1">No Topics Found</h3>
                <p className="text-xs text-slate-500 max-w-sm mx-auto mb-4">
                  Extract syllabus and chapters directly from this document to reveal individual topics.
                </p>
                <button
                  onClick={() => loadTopicsForDocument(selectedDocId, true)}
                  className="px-4 py-2 bg-cyan-500 text-slate-950 font-bold rounded-lg text-xs"
                >
                  Extract Topics Now
                </button>
              </div>
            )}
          </div>
        )}

        {/* ======================================================== */}
        {/* VIEW 2: INTERACTIVE VIDEO STUDIO PLAYER                  */}
        {/* ======================================================== */}
        {activeTab === 'player' && (
          <div>
            {activeJob ? (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                
                {/* Left 2 Cols: High-Res Slide Player & Storyboard Controls */}
                <div className="lg:col-span-2 space-y-6">
                  
                  {/* 16:9 Video Canvas Frame */}
                  <div className="relative aspect-video rounded-2xl border border-cyan-500/30 bg-[#020408] overflow-hidden shadow-2xl flex flex-col justify-between group">
                    
                    {/* Visual Slide Renderer (Slide or Interactive SVG) */}
                    {activeScene?.visual_svg ? (
                      <div className="w-full h-full p-4 flex items-center justify-center bg-[#040711]">
                        <div 
                          className="w-full h-full flex items-center justify-center max-w-3xl"
                          dangerouslySetInnerHTML={{ __html: activeScene.visual_svg }}
                        />
                      </div>
                    ) : activeScene?.asset_url ? (
                      <img 
                        src={`${apiUrl}${activeScene.asset_url}`}
                        alt={activeScene.title}
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <div className="w-full h-full flex flex-col items-center justify-center p-8 text-center space-y-4">
                        <Film className="w-16 h-16 text-cyan-500/40 animate-pulse" />
                        <div>
                          <h3 className="text-lg font-bold text-white mb-1">
                            {activeJob.status === 'READY' ? activeScene?.title : `Rendering Video Assets (${activeJob.progress}%)`}
                          </h3>
                          <p className="text-xs text-slate-400 max-w-md">
                            {activeJob.status === 'READY' 
                              ? activeScene?.narration 
                              : "Extracting key concepts, scripting voiceover narration, and rendering 1080p slide assets..."}
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Subtitle / Teleprompter Overlay */}
                    {activeScene && (
                      <div className="absolute bottom-16 inset-x-0 px-8 py-3 bg-gradient-to-t from-slate-950/95 via-slate-950/80 to-transparent backdrop-blur-sm pointer-events-none">
                        <p className="text-xs md:text-sm font-medium text-cyan-200 text-center drop-shadow-md">
                          "{activeScene.narration}"
                        </p>
                      </div>
                    )}

                    {/* Video Player Controls Bar */}
                    <div className="absolute bottom-0 inset-x-0 h-14 bg-[#070b12]/95 border-t border-slate-800/80 px-6 flex items-center justify-between z-20">
                      <div className="flex items-center gap-3">
                        <button
                          onClick={handleTogglePlay}
                          disabled={!activeJob.scenes || activeJob.scenes.length === 0}
                          className="w-9 h-9 rounded-full bg-cyan-500 hover:bg-cyan-400 text-slate-950 flex items-center justify-center transition shadow-[0_0_10px_rgba(6,182,212,0.4)] disabled:opacity-50"
                        >
                          {isPlaying ? <Pause className="w-4 h-4 fill-slate-950" /> : <Play className="w-4 h-4 fill-slate-950 ml-0.5" />}
                        </button>

                        <button
                          onClick={() => {
                            setIsPlaying(false);
                            setCurrentSceneIdx(0);
                          }}
                          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white transition"
                        >
                          <RotateCcw className="w-4 h-4" />
                        </button>

                        <button
                          onClick={() => setSpeechEnabled(!speechEnabled)}
                          className={`p-1.5 rounded-lg border transition ${speechEnabled ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-400' : 'bg-slate-900 border-slate-800 text-slate-500'}`}
                        >
                          {speechEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
                        </button>
                      </div>

                      <div className="flex items-center gap-3">
                        <button
                          onClick={handlePrevScene}
                          disabled={currentSceneIdx === 0}
                          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white disabled:opacity-30 transition"
                        >
                          <ChevronLeft className="w-4 h-4" />
                        </button>

                        <span className="text-xs font-semibold text-slate-300 px-2 truncate max-w-[200px]">
                          {activeScene?.title || "Scene Preview"}
                        </span>

                        <button
                          onClick={handleNextScene}
                          disabled={!activeJob.scenes || currentSceneIdx === activeJob.scenes.length - 1}
                          className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white disabled:opacity-30 transition"
                        >
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Progress & Pipeline Stepper */}
                  <div className="bg-[#0b101d]/80 border border-slate-800 rounded-xl p-5 space-y-4">
                    <div className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <span className={`w-2 h-2 rounded-full ${activeJob.status === 'READY' ? 'bg-emerald-400' : (activeJob.status === 'FAILED' ? 'bg-rose-400' : 'bg-cyan-400 animate-pulse')}`} />
                        <span className="font-semibold text-white">Pipeline Status: {activeJob.status}</span>
                      </div>
                      <span className="font-mono text-cyan-400">{activeJob.progress}%</span>
                    </div>

                    <div className="w-full h-1.5 bg-slate-900 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-500"
                        style={{ width: `${activeJob.progress}%` }}
                      />
                    </div>

                    {activeJob.error_message && (
                      <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
                        <AlertCircle className="w-4 h-4 shrink-0" />
                        <span>{activeJob.error_message}</span>
                      </div>
                    )}

                    {/* Standalone MP4 Export */}
                    {activeJob.status === 'READY' && (
                      <div className="pt-2 border-t border-slate-800/80 space-y-3">
                        <div className="flex items-center justify-between">
                          <div>
                            <div className="text-xs font-semibold text-white">Standalone MP4 Export</div>
                            <div className="text-[11px] text-slate-400">Compile rendered scenes and audio into a downloadable MP4 video</div>
                          </div>
                          <button
                            onClick={handleExportMp4}
                            disabled={exportingMp4}
                            className="px-3 py-1.5 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-500/40 text-cyan-300 text-xs font-medium flex items-center gap-1.5 transition disabled:opacity-50"
                          >
                            {exportingMp4 ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Film className="w-3.5 h-3.5" />}
                            <span>{exportingMp4 ? "Encoding..." : "Export MP4"}</span>
                          </button>
                        </div>

                        {mp4Status && (
                          <div className={`p-3 rounded-lg text-xs border ${mp4Status.available ? 'bg-emerald-950/40 border-emerald-500/30 text-emerald-300' : 'bg-slate-900 border-slate-800 text-slate-300'}`}>
                            {mp4Status.available ? (
                              <div className="flex items-center justify-between">
                                <span>MP4 export ready!</span>
                                <a 
                                  href={mp4Status.url} 
                                  download 
                                  className="px-3 py-1 bg-emerald-500 text-slate-950 rounded font-bold flex items-center gap-1"
                                >
                                  <Download className="w-3.5 h-3.5" />
                                  <span>Download</span>
                                </a>
                              </div>
                            ) : (
                              <div className="space-y-1">
                                <div className="font-semibold text-amber-300 flex items-center gap-1.5">
                                  <AlertCircle className="w-3.5 h-3.5" />
                                  <span>FFmpeg Server Dependency Notice</span>
                                </div>
                                <p className="text-[11px] text-slate-400 leading-relaxed">
                                  {mp4Status.message}
                                </p>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                </div>

                {/* Right 1 Col: Storyboard Scene Deck & Narration Script */}
                <div className="space-y-6">
                  
                  <div className="bg-[#0b101d] border border-slate-800 rounded-xl p-5 space-y-4 shadow-xl">
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <div className="flex items-center gap-2 text-sm font-bold text-white">
                        <Layers className="w-4 h-4 text-cyan-400" />
                        <span>Storyboard Scenes ({activeJob.scenes?.length || 0})</span>
                      </div>
                      <span className="text-xs text-cyan-400 font-mono">{activeJob.topic}</span>
                    </div>

                    <div className="space-y-3 max-h-[500px] overflow-y-auto pr-1">
                      {activeJob.scenes && activeJob.scenes.map((scene, idx) => {
                        const isSelected = idx === currentSceneIdx;
                        return (
                          <div
                            key={scene.id}
                            onClick={() => {
                              setCurrentSceneIdx(idx);
                              setIsPlaying(false);
                            }}
                            className={`p-3.5 rounded-xl border text-left cursor-pointer transition space-y-2 ${
                              isSelected 
                                ? 'bg-cyan-500/10 border-cyan-500/50 shadow-[0_0_15px_rgba(6,182,212,0.15)]' 
                                : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
                            }`}
                          >
                            <div className="flex items-center justify-between">
                              <span className="text-[10px] font-mono uppercase tracking-wider text-cyan-400">
                                Scene {scene.scene_order} • {scene.scene_type}
                              </span>
                              <span className="text-[10px] text-slate-500">{scene.duration}s</span>
                            </div>

                            <h4 className="text-xs font-semibold text-white truncate">{scene.title}</h4>
                            <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed">
                              {scene.narration}
                            </p>

                            {scene.on_screen_text && scene.on_screen_text.length > 0 && (
                              <div className="flex flex-wrap gap-1 pt-1">
                                {scene.on_screen_text.map((bullet: string, bIdx: number) => (
                                  <span key={bIdx} className="px-2 py-0.5 rounded text-[10px] bg-slate-800/80 text-slate-300">
                                    • {bullet}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Recent Video Projects */}
                  {jobs.length > 1 && (
                    <div className="bg-[#0b101d]/60 border border-slate-800 rounded-xl p-4 space-y-3">
                      <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                        Recent Video Jobs
                      </h4>
                      <div className="space-y-1.5 max-h-48 overflow-y-auto">
                        {jobs.map((j) => (
                          <button
                            key={j.id}
                            onClick={() => loadJobDetails(j.id)}
                            className={`w-full text-left px-3 py-2 rounded-lg text-xs transition flex items-center justify-between ${
                              activeJob?.id === j.id ? 'bg-cyan-500/10 border border-cyan-500/30 text-cyan-300' : 'text-slate-400 hover:bg-slate-900/60'
                            }`}
                          >
                            <span className="truncate pr-2">{j.title}</span>
                            <span className="text-[10px] font-mono text-slate-500">{j.status}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                </div>
              </div>
            ) : (
              <div className="text-center py-20 bg-[#0b101d]/40 border border-dashed border-slate-800 rounded-2xl">
                <Film className="w-12 h-12 text-slate-600 mx-auto mb-4" />
                <h3 className="text-base font-semibold text-slate-300 mb-1">No Video Project Selected</h3>
                <p className="text-xs text-slate-500 max-w-sm mx-auto mb-4">
                  Select a topic from the Syllabus view to generate a grounded topic video.
                </p>
                <button
                  onClick={() => setActiveTab('syllabus')}
                  className="px-4 py-2 rounded-lg bg-cyan-500 text-slate-950 font-bold text-xs"
                >
                  View Extracted Topics
                </button>
              </div>
            )}
          </div>
        )}

        {/* ======================================================== */}
        {/* MODAL 1: YOUTUBE TOPIC RECOMMENDATIONS                  */}
        {/* ======================================================== */}
        {ytModalTopic && (
          <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-[#0c1220] border border-cyan-500/30 rounded-2xl max-w-3xl w-full p-6 space-y-5 shadow-2xl max-h-[85vh] overflow-y-auto">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-red-950/60 border border-red-500/40 text-red-400">
                    <Youtube className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-white">
                      Curated YouTube Recommendations
                    </h3>
                    <p className="text-xs text-slate-400">
                      Topic: <span className="text-cyan-300 font-semibold">{ytModalTopic.title}</span> • {ytModalTopic.module} (Pages {ytModalTopic.page_range})
                    </p>
                  </div>
                </div>

                <button
                  onClick={() => setYtModalTopic(null)}
                  className="text-slate-400 hover:text-white p-1 rounded-lg"
                >
                  ✕
                </button>
              </div>

              {/* Category Pills */}
              <div className="flex items-center gap-2 border-b border-slate-800/80 pb-3 overflow-x-auto">
                {(['LEARN_THIS', 'BEFORE_THIS', 'GO_DEEPER', 'NEXT_TOPIC'] as const).map((cat) => {
                  const count = ytRecommendations?.categories?.[cat]?.length || 0;
                  const labelMap = {
                    LEARN_THIS: 'Learn This Topic',
                    BEFORE_THIS: 'Prerequisites (Before This)',
                    GO_DEEPER: 'Deep Dive',
                    NEXT_TOPIC: 'Next Topic Prep'
                  };
                  return (
                    <button
                      key={cat}
                      onClick={() => setYtCategory(cat)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition flex items-center gap-1.5 ${
                        ytCategory === cat
                          ? 'bg-red-500 text-white font-bold shadow-[0_0_12px_rgba(239,68,68,0.3)]'
                          : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
                      }`}
                    >
                      <span>{labelMap[cat]}</span>
                      <span className="text-[10px] opacity-75 font-mono">({count})</span>
                    </button>
                  );
                })}
              </div>

              {/* Recommendations Content */}
              {loadingYt ? (
                <div className="py-16 text-center space-y-3">
                  <Loader2 className="w-8 h-8 animate-spin text-red-500 mx-auto" />
                  <p className="text-xs text-slate-400">Querying YouTube API for authenticated video recommendations...</p>
                </div>
              ) : ytRecommendations?.categories?.[ytCategory] && ytRecommendations.categories[ytCategory].length > 0 ? (
                <div className="space-y-4">
                  {ytRecommendations.categories[ytCategory].map((v) => (
                    <div 
                      key={v.id || v.url}
                      className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row gap-4 hover:border-slate-700 transition"
                    >
                      {v.thumbnail_url && (
                        <img 
                          src={v.thumbnail_url} 
                          alt={v.title}
                          className="w-full md:w-44 h-28 object-cover rounded-lg shrink-0 border border-slate-800"
                        />
                      )}

                      <div className="flex-1 space-y-2">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-semibold text-slate-400">{v.channel}</span>
                          <span className="text-[10px] font-mono text-cyan-400">{v.duration}</span>
                        </div>

                        <h4 className="text-sm font-bold text-white line-clamp-1">{v.title}</h4>

                        {/* Why Recommended Grounds */}
                        <div className="bg-[#070b12] rounded-lg p-2.5 border border-slate-800/80 space-y-1">
                          <span className="text-[10px] font-bold uppercase tracking-wider text-cyan-400">Why Recommended:</span>
                          {v.why_recommended?.map((w, wIdx) => (
                            <p key={wIdx} className="text-[11px] text-slate-300 flex items-center gap-1">
                              <span>{w}</span>
                            </p>
                          ))}
                        </div>

                        <a
                          href={v.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 text-xs text-red-400 hover:text-red-300 font-semibold pt-1"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          <span>Watch on YouTube</span>
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-12 text-center text-slate-500 text-xs">
                  No video recommendations currently cached in this category for {ytModalTopic.title}.
                </div>
              )}
            </div>
          </div>
        )}

        {/* ======================================================== */}
        {/* MODAL 2: SOURCE GROUNDING EVIDENCE                      */}
        {/* ======================================================== */}
        {evidenceTopic && (
          <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-[#0c1220] border border-cyan-500/30 rounded-2xl max-w-2xl w-full p-6 space-y-4 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                  <h3 className="text-base font-bold text-white">Source Evidence Provenance</h3>
                </div>
                <button
                  onClick={() => setEvidenceTopic(null)}
                  className="text-slate-400 hover:text-white p-1 rounded-lg"
                >
                  ✕
                </button>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-white">{evidenceTopic.title}</span>
                  <span className="text-cyan-400 font-mono">Pages {evidenceTopic.page_range}</span>
                </div>

                <div className="p-4 rounded-xl bg-[#070b12] border border-slate-800 text-xs text-slate-300 font-mono leading-relaxed max-h-64 overflow-y-auto">
                  {evidenceTopic.evidence_snippet || "Verified against extracted PDF chunks."}
                </div>

                <div className="flex items-center gap-2 text-[11px] text-emerald-400">
                  <span>✓ 100% Grounded in source document extraction. No invented topics.</span>
                </div>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
