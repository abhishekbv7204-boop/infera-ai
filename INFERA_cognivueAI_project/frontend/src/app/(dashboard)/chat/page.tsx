'use client';

import React, { useState, useEffect, useRef, useCallback } from "react";
import { 
  Send, 
  Paperclip, 
  Plus, 
  Bot, 
  User as UserIcon, 
  FileText, 
  Image as ImageIcon, 
  ChevronDown, 
  ChevronRight, 
  Copy, 
  Check, 
  Trash2, 
  Edit2, 
  Sparkles, 
  Loader2, 
  X, 
  BookOpen, 
  Layers, 
  FileCheck, 
  AlertCircle,
  HelpCircle,
  RefreshCw,
  ExternalLink,
  Download,
  Palette,
  Maximize2
} from "lucide-react";
import { 
  fetchConversations, 
  createConversation, 
  getConversationMessages, 
  streamMessageToConversation, 
  sendMessageToConversation,
  updateConversationTitle, 
  deleteConversation, 
  attachDocumentsToConversation, 
  detachDocumentFromConversation,
  generateProactiveSummary,
  uploadDocumentsBatch,
  getDocuments,
  getCurrentUser,
  generateAIImage
} from "@/lib/api";

interface Attachment {
  type: "document" | "image" | "file";
  id?: string;
  name: string;
  url?: string;
  size?: number;
}

interface EvidenceItem {
  document_id: string;
  document_name: string;
  page?: number | null;
  section?: string | null;
  chunk_id?: string;
  chunk_content?: string;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  attachments?: any[];
  evidence?: EvidenceItem[];
  suggested_chips?: string[];
  status?: string;
  isStreaming?: boolean;
  isGeneratingImage?: boolean;
  generated_image?: {
    image_url: string;
    prompt: string;
    enhanced_prompt?: string;
    style?: string;
  };
}

interface ConversationItem {
  id: string;
  title?: string;
  document_id?: string | null;
  document_ids?: string[];
  created_at?: string;
  updated_at?: string;
}

// ChatGPT-style natural language intent detector for image generation
function extractImagePrompt(text: string): string | null {
  const trimmed = text.trim();
  if (/^\/image\s*(.*)$/i.test(trimmed)) {
    const m = trimmed.match(/^\/image\s*(.*)$/i);
    return m && m[1] && m[1].trim() ? m[1].trim() : "visual concept";
  }
  const patterns = [
    /^(?:please\s+)?(?:can\s+you\s+)?(?:generate|create|make|draw|paint|render|produce|give\s+me)\s+(?:an?\s+)?(?:image|picture|diagram|photo|illustration|drawing|visual|graphic|artwork)\s+(?:of|for|about|depicting|showing)?\s*(.*)$/i,
    /^(?:draw|sketch|illustrate)\s+(?:me\s+)?(?:an?\s+)?(.*)$/i,
    /^(?:an?\s+)?(?:image|picture|diagram|photo|illustration)\s+(?:of|for|about)\s*(.*)$/i,
    /^generate\s+image\s*[:\-]?\s*(.*)$/i
  ];
  for (const regex of patterns) {
    const match = trimmed.match(regex);
    if (match && match[1] && match[1].trim().length > 1) {
      return match[1].trim();
    }
  }
  return null;
}

export default function ChatWorkspacePage() {
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputContent, setInputContent] = useState("");
  const [stagedFiles, setStagedFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatusText, setUploadStatusText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [availableDocs, setAvailableDocs] = useState<any[]>([]);
  const [linkedDocIds, setLinkedDocIds] = useState<string[]>([]);
  const [expandedEvidence, setExpandedEvidence] = useState<{ [msgId: string]: boolean }>({});
  const [copiedIndex, setCopiedIndex] = useState<string | null>(null);
  const [editingTitleId, setEditingTitleId] = useState<string | null>(null);
  const [newTitleInput, setNewTitleInput] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [fullscreenImage, setFullscreenImage] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Load initial conversations & documents
  const loadInitialData = useCallback(async () => {
    try {
      const [convList, docList] = await Promise.all([
        fetchConversations(),
        getDocuments()
      ]);
      setConversations(convList || []);
      setAvailableDocs(Array.isArray(docList) ? docList : []);

      if (convList && convList.length > 0) {
        selectConversation(convList[0].id);
      } else {
        startNewChat();
      }
    } catch (err) {
      console.error("Failed to load conversations:", err);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // Select an active conversation
  const selectConversation = async (convId: string) => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setActiveConvId(convId);
    setIsStreaming(false);

    const conv = conversations.find((c) => c.id === convId);
    setLinkedDocIds(conv?.document_ids || (conv?.document_id ? [conv.document_id] : []));

    try {
      const rawMsgs = await getConversationMessages(convId);
      const formatted: ChatMessage[] = (rawMsgs || []).map((m: any) => ({
        id: m.id,
        role: m.role,
        content: m.content,
        attachments: m.attachments || []
      }));
      setMessages(formatted);
    } catch (err) {
      console.error("Failed to load messages:", err);
      setMessages([]);
    }
  };

  // Start a fresh conversation
  const startNewChat = async (initialDocIds: string[] = []) => {
    try {
      const newConv = await createConversation(initialDocIds, "New Conversation");
      if (newConv && newConv.id) {
        setConversations((prev) => [newConv, ...prev]);
        setActiveConvId(newConv.id);
        setLinkedDocIds(initialDocIds);
        setMessages([]);
      }
    } catch (err) {
      console.error("Error creating new chat:", err);
    }
  };

  // Handle file staging for upload
  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const filesArray = Array.from(e.target.files);
      setStagedFiles((prev) => [...prev, ...filesArray]);
    }
  };

  const removeStagedFile = (idx: number) => {
    setStagedFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  // Upload staged files, link to conversation, and trigger proactive summary
  const processAndUploadStagedFiles = async (targetConvId: string) => {
    if (stagedFiles.length === 0) return [];
    setIsUploading(true);
    setUploadStatusText(`Uploading ${stagedFiles.length} file(s)...`);

    try {
      const uploadRes = await uploadDocumentsBatch(stagedFiles);
      if (!uploadRes.success && (!uploadRes.documents || uploadRes.documents.length === 0)) {
        throw new Error(uploadRes.errors?.[0]?.error || "Upload failed");
      }

      const uploadedDocs = uploadRes.documents || [];
      const newDocIds = uploadedDocs.map((d: any) => d.id);

      setUploadStatusText("Indexing content & extracting knowledge...");
      // Attach to active conversation
      await attachDocumentsToConversation(targetConvId, newDocIds);
      setLinkedDocIds((prev) => Array.from(new Set([...prev, ...newDocIds])));

      // Refresh available docs list
      getDocuments().then((docs) => setAvailableDocs(Array.isArray(docs) ? docs : []));

      // Trigger automatic proactive summary & suggestion chips
      setUploadStatusText("Synthesizing executive summary & suggestions...");
      const summaryRes = await generateProactiveSummary(targetConvId, newDocIds);
      if (summaryRes && summaryRes.overview) {
        setMessages((prev) => [
          ...prev,
          {
            id: summaryRes.message_id || `asst_init_${Date.now()}`,
            role: "assistant",
            content: summaryRes.overview,
            suggested_chips: summaryRes.suggested_chips || []
          }
        ]);
      }

      setStagedFiles([]);
      setIsUploading(false);
      setUploadStatusText("");
      return uploadedDocs;
    } catch (err: any) {
      console.error("Upload & Ingestion Error:", err);
      setIsUploading(false);
      setUploadStatusText("");
      alert(`File processing error: ${err.message || "Could not process files"}`);
      return [];
    }
  };

  // Send a message and stream the assistant response
  const handleSendMessage = async (customPrompt?: string) => {
    const textToSend = (customPrompt || inputContent).trim();
    if (!textToSend && stagedFiles.length === 0) return;
    if (isStreaming) return;

    let currentConvId: string | null = activeConvId;
    if (!currentConvId) {
      const newConv = await createConversation([], "New Conversation");
      currentConvId = newConv?.id || null;
      if (!currentConvId) return;
      setActiveConvId(currentConvId);
      setConversations((prev) => [newConv, ...prev]);
    }
    const targetConvId: string = currentConvId;

    // Process file attachments first if any are staged
    let attachedMeta: any[] = [];
    if (stagedFiles.length > 0) {
      const uploaded = await processAndUploadStagedFiles(targetConvId);
      attachedMeta = uploaded.map((u: any) => ({
        type: u.mime_type?.startsWith("image") ? "image" : "document",
        id: u.id,
        name: u.name || u.file_name
      }));
    }

    // If user only uploaded files without text, the proactive summary already responded
    if (!textToSend) return;

    // Check if user is asking to generate an image (ChatGPT natural language style)
    const imgPrompt = extractImagePrompt(textToSend);

    if (imgPrompt) {
      const userMsgId = `usr_${Date.now()}`;
      const userMsg: ChatMessage = {
        id: userMsgId,
        role: "user",
        content: textToSend,
        attachments: attachedMeta
      };
      setMessages((prev) => [...prev, userMsg]);
      setInputContent("");

      const asstMsgId = `asst_${Date.now()}`;
      const assistantPlaceholder: ChatMessage = {
        id: asstMsgId,
        role: "assistant",
        content: `Creating image for "${imgPrompt}"...`,
        evidence: [],
        suggested_chips: [],
        isStreaming: true,
        isGeneratingImage: true
      };
      setMessages((prev) => [...prev, assistantPlaceholder]);
      setIsStreaming(true);

      // Detect style from prompt keywords
      let style = "technical_diagram";
      const pLower = imgPrompt.toLowerCase();
      if (pLower.includes("chalk") || pLower.includes("blackboard") || pLower.includes("lecture")) {
        style = "chalkboard";
      } else if (pLower.includes("3d") || pLower.includes("isometric") || pLower.includes("render")) {
        style = "3d_render";
      } else if (pLower.includes("photo") || pLower.includes("portrait") || pLower.includes("realistic")) {
        style = "photorealistic";
      } else if (pLower.includes("vector") || pLower.includes("flat") || pLower.includes("minimal")) {
        style = "minimal_vector";
      }

      try {
        const imgResult = await generateAIImage(imgPrompt, style, 1024, 1024);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === asstMsgId
              ? {
                  ...m,
                  content: `Here is the image depicting **"${imgPrompt}"**:`,
                  generated_image: {
                    image_url: imgResult.image_url,
                    prompt: imgResult.prompt,
                    enhanced_prompt: imgResult.enhanced_prompt,
                    style: imgResult.style
                  },
                  isStreaming: false,
                  isGeneratingImage: false,
                  status: "IMAGE_READY",
                  suggested_chips: [
                    `Explain ${imgPrompt.slice(0, 25)} in detail`,
                    "Generate a chalkboard lecture version",
                    "What are the critical components shown here?"
                  ]
                }
              : m
          )
        );
      } catch (err: any) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === asstMsgId
              ? {
                  ...m,
                  content: `Sorry, I couldn't generate the image: ${err.message || "Service temporarily busy. Please try again."}`,
                  isStreaming: false,
                  isGeneratingImage: false,
                  status: "ERROR"
                }
              : m
          )
        );
      } finally {
        setIsStreaming(false);
      }
      return;
    }

    // Persist user turn in UI
    const userMsgId = `usr_${Date.now()}`;
    const userMsg: ChatMessage = {
      id: userMsgId,
      role: "user",
      content: textToSend,
      attachments: attachedMeta
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputContent("");

    // Prepare assistant streaming placeholder
    const asstMsgId = `asst_${Date.now()}`;
    const assistantPlaceholder: ChatMessage = {
      id: asstMsgId,
      role: "assistant",
      content: "",
      evidence: [],
      suggested_chips: [],
      isStreaming: true
    };
    setMessages((prev) => [...prev, assistantPlaceholder]);
    setIsStreaming(true);

    const abortController = new AbortController();
    abortControllerRef.current = abortController;

    try {
      await streamMessageToConversation(
        targetConvId,
        textToSend,
        attachedMeta,
        (token) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === asstMsgId
                ? { ...m, content: m.content + token, isStreaming: true }
                : m
            )
          );
        },
        (evidence) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === asstMsgId
                ? { ...m, evidence: evidence || [] }
                : m
            )
          );
        },
        (doneData) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === asstMsgId
                ? {
                    ...m,
                    content: doneData.answer || m.content,
                    evidence: doneData.evidence || m.evidence || [],
                    suggested_chips: doneData.suggested_chips || [],
                    status: doneData.status,
                    isStreaming: false
                  }
                : m
            )
          );
          setIsStreaming(false);

          // Update conversation title if it was first message
          if (messages.length <= 1) {
            const shortTitle = textToSend.slice(0, 32) + (textToSend.length > 32 ? "..." : "");
            updateConversationTitle(targetConvId, shortTitle);
            setConversations((prev) =>
              prev.map((c) => (c.id === targetConvId ? { ...c, title: shortTitle } : c))
            );
          }
        },
        (errMsg) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === asstMsgId
                ? {
                    ...m,
                    content: errMsg || "An error occurred while generating response.",
                    status: "ERROR",
                    isStreaming: false
                  }
                : m
            )
          );
          setIsStreaming(false);
        },
        abortController.signal
      );
    } catch (err: any) {
      if (!abortController.signal.aborted) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === asstMsgId
              ? {
                  ...m,
                  content: "Failed to connect to Infera engine. Please verify the backend is running.",
                  status: "ERROR",
                  isStreaming: false
                }
              : m
          )
        );
      }
      setIsStreaming(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(id);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const handleRenameChat = async (convId: string) => {
    if (!newTitleInput.trim()) {
      setEditingTitleId(null);
      return;
    }
    await updateConversationTitle(convId, newTitleInput.trim());
    setConversations((prev) =>
      prev.map((c) => (c.id === convId ? { ...c, title: newTitleInput.trim() } : c))
    );
    setEditingTitleId(null);
  };

  const handleDeleteChat = async (convId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this conversation?")) return;
    await deleteConversation(convId);
    setConversations((prev) => prev.filter((c) => c.id !== convId));
    if (activeConvId === convId) {
      const remaining = conversations.filter((c) => c.id !== convId);
      if (remaining.length > 0) {
        selectConversation(remaining[0].id);
      } else {
        startNewChat();
      }
    }
  };

  // Group conversations by relative time
  const groupConversations = () => {
    const today = new Date();
    const groups: { [key: string]: ConversationItem[] } = {
      Today: [],
      Yesterday: [],
      "Previous 7 Days": [],
      Older: []
    };

    conversations.forEach((conv) => {
      const convDate = conv.created_at ? new Date(conv.created_at) : new Date();
      const diffTime = Math.abs(today.getTime() - convDate.getTime());
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

      if (diffDays <= 1) groups.Today.push(conv);
      else if (diffDays === 2) groups.Yesterday.push(conv);
      else if (diffDays <= 7) groups["Previous 7 Days"].push(conv);
      else groups.Older.push(conv);
    });

    return groups;
  };

  const groupedConvs = groupConversations();

  return (
    <div 
      className="flex h-[calc(100vh-4rem)] w-full overflow-hidden bg-[#070b14] text-slate-100 relative"
      onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files) {
          setStagedFiles((prev) => [...prev, ...Array.from(e.dataTransfer.files)]);
        }
      }}
    >
      {/* Drag & Drop Visual Overlay */}
      {isDragging && (
        <div className="absolute inset-0 z-50 bg-cyan-950/80 backdrop-blur-md flex flex-col items-center justify-center border-4 border-dashed border-cyan-400">
          <Paperclip className="w-16 h-16 text-cyan-300 animate-bounce mb-4" />
          <h2 className="text-2xl font-bold text-white">Drop files or images here</h2>
          <p className="text-cyan-200 mt-2">Supports PDF, DOCX, TXT, CSV, JSON, PNG, JPG, WebP</p>
        </div>
      )}

      {/* 1. Conversational History Sidebar */}
      <div className="w-72 flex-shrink-0 bg-[#0b1322]/90 border-r border-cyan-500/15 flex flex-col h-full z-10">
        <div className="p-4 border-b border-cyan-500/15">
          <button
            onClick={() => startNewChat()}
            className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold px-4 py-2.5 rounded-xl shadow-[0_0_15px_rgba(0,229,255,0.25)] transition-all"
          >
            <Plus className="w-5 h-5" />
            <span>New Chat</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-4">
          {Object.entries(groupedConvs).map(([label, items]) => {
            if (items.length === 0) return null;
            return (
              <div key={label} className="space-y-1">
                <div className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase px-2 mb-1.5">
                  {label}
                </div>
                {items.map((conv) => {
                  const isActive = conv.id === activeConvId;
                  return (
                    <div
                      key={conv.id}
                      onClick={() => selectConversation(conv.id)}
                      className={`group flex items-center justify-between px-3 py-2 rounded-lg cursor-pointer text-sm transition-all ${
                        isActive
                          ? "bg-cyan-500/20 text-cyan-300 font-medium border border-cyan-500/30 shadow-[0_0_10px_rgba(0,229,255,0.15)]"
                          : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
                      }`}
                    >
                      {editingTitleId === conv.id ? (
                        <input
                          type="text"
                          value={newTitleInput}
                          onChange={(e) => setNewTitleInput(e.target.value)}
                          onBlur={() => handleRenameChat(conv.id)}
                          onKeyDown={(e) => e.key === "Enter" && handleRenameChat(conv.id)}
                          autoFocus
                          className="bg-slate-900 border border-cyan-400 text-white text-xs rounded px-1.5 py-0.5 w-full focus:outline-none"
                        />
                      ) : (
                        <div className="flex items-center gap-2 truncate flex-1 pr-2">
                          <FileText className="w-4 h-4 text-cyan-400/70 flex-shrink-0" />
                          <span className="truncate">{conv.title || "New Conversation"}</span>
                        </div>
                      )}

                      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setEditingTitleId(conv.id);
                            setNewTitleInput(conv.title || "");
                          }}
                          className="p-1 hover:text-cyan-300 rounded"
                          title="Rename"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={(e) => handleDeleteChat(conv.id, e)}
                          className="p-1 hover:text-rose-400 rounded"
                          title="Delete"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>

      {/* 2. Main Chat Canvas */}
      <div className="flex-1 flex flex-col h-full bg-[#070d18] relative overflow-hidden">
        {/* Top Active Session Header */}
        <div className="h-14 border-b border-cyan-500/15 bg-[#0b1322]/60 backdrop-blur-md px-6 flex items-center justify-between z-10">
          <div className="flex items-center gap-3">
            <Bot className="w-5 h-5 text-cyan-400" />
            <h1 className="font-semibold text-white truncate max-w-md">
              {conversations.find((c) => c.id === activeConvId)?.title || "Conversational Workspace"}
            </h1>
          </div>

          {/* Active Documents Indicator */}
          <div className="flex items-center gap-2">
            {linkedDocIds.length > 0 ? (
              <div className="flex items-center gap-1.5 bg-cyan-950/60 border border-cyan-500/30 text-cyan-300 text-xs px-3 py-1 rounded-full">
                <Layers className="w-3.5 h-3.5" />
                <span>{linkedDocIds.length} Document(s) Active</span>
              </div>
            ) : (
              <span className="text-xs text-slate-400">All Workspace Documents Active</span>
            )}
          </div>
        </div>

        {/* Message Thread Canvas */}
        <div className="flex-1 overflow-y-auto px-4 md:px-16 py-6 space-y-6">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-12">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-cyan-500 via-blue-600 to-purple-600 flex items-center justify-center shadow-[0_0_30px_rgba(0,229,255,0.35)] mb-6">
                <Sparkles className="w-8 h-8 text-slate-950" />
              </div>
              <h2 className="text-2xl font-bold text-white mb-2">How can Infera help you today?</h2>
              <p className="text-slate-400 text-sm mb-8 leading-relaxed">
                Upload one or multiple documents or images, and ask questions, compare information, generate executive summaries, or create study quizzes.
              </p>

              {/* Starter Prompt Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full">
                {[
                  { title: "Summarize & Extract", desc: "Get executive summaries and actionable insights", prompt: "Summarize the primary principles and findings of the uploaded documents." },
                  { title: "Cross-Document Comparison", desc: "Compare multiple documents for differences", prompt: "Compare the key trade-offs and structural changes between these documents." },
                  { title: "Quiz & Exam Prep", desc: "Generate a 5-question review quiz", prompt: "Generate a 5-question multiple-choice review quiz based on the key concepts." },
                  { title: "Multimodal Architecture", desc: "Explain diagrams, workflows, and metrics", prompt: "Explain the architectural components and data flows depicted in this material." }
                ].map((card, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSendMessage(card.prompt)}
                    className="text-left p-3.5 rounded-xl bg-slate-900/60 hover:bg-cyan-950/40 border border-slate-800 hover:border-cyan-500/40 transition-all group"
                  >
                    <div className="font-semibold text-slate-200 group-hover:text-cyan-300 text-sm mb-1">{card.title}</div>
                    <div className="text-xs text-slate-400">{card.desc}</div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 md:gap-4 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center flex-shrink-0 text-slate-950 font-bold shadow-[0_0_12px_rgba(0,229,255,0.3)]">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}

                  <div className={`max-w-[85%] md:max-w-[75%] space-y-2`}>
                    {/* Message Bubble */}
                    <div
                      className={`p-4 rounded-2xl text-sm leading-relaxed ${
                        isUser
                          ? "bg-gradient-to-r from-blue-600 to-cyan-600 text-white shadow-lg"
                          : "bg-[#0f172a]/90 border border-cyan-500/20 text-slate-200 shadow-md backdrop-blur-md"
                      }`}
                    >
                      {/* Attachments if any */}
                      {msg.attachments && msg.attachments.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 mb-3">
                          {msg.attachments.map((att: any, aIdx: number) => (
                            <div
                              key={aIdx}
                              className="flex items-center gap-1.5 bg-black/30 border border-white/10 text-xs px-2.5 py-1 rounded-md"
                            >
                              {att.type === "image" ? (
                                <ImageIcon className="w-3.5 h-3.5 text-cyan-300" />
                              ) : (
                                <FileText className="w-3.5 h-3.5 text-cyan-300" />
                              )}
                              <span className="truncate max-w-[150px]">{att.name}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Content Body with Markdown formatting */}
                      <div className="whitespace-pre-wrap font-sans text-[14.5px] leading-relaxed">
                        {msg.content}
                        {msg.isStreaming && !msg.isGeneratingImage && (
                          <span className="inline-block w-2 h-4 bg-cyan-400 ml-1 animate-pulse" />
                        )}
                      </div>

                      {/* ChatGPT-style Image Generation Loading Shimmer */}
                      {msg.isGeneratingImage && (
                        <div className="mt-3 rounded-2xl border border-cyan-500/30 bg-[#080e1a] p-5 space-y-3 my-2 overflow-hidden shadow-2xl relative">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400 animate-spin">
                              <Sparkles className="w-4 h-4" />
                            </div>
                            <div>
                              <h4 className="text-xs font-bold text-white tracking-wide">Creating image with FLUX Neural Diffusion...</h4>
                              <p className="text-[11px] text-slate-400">Revising prompt for high visual accuracy &amp; rendering pixels...</p>
                            </div>
                          </div>
                          <div className="w-full h-44 rounded-xl bg-slate-900/60 border border-slate-800 animate-pulse flex flex-col items-center justify-center gap-2">
                            <Palette className="w-7 h-7 text-cyan-500/40 animate-bounce" />
                            <span className="text-[11px] text-slate-500 font-mono">Synthesizing 1024x1024 artwork...</span>
                          </div>
                        </div>
                      )}

                      {/* Generated AI Image Card (ChatGPT DALL-E Style) */}
                      {msg.generated_image && (
                        <div className="mt-3 rounded-2xl overflow-hidden border border-cyan-500/30 bg-[#0a1120] shadow-2xl space-y-3 group/img">
                          {/* Image Display with Zoom Trigger */}
                          <div className="relative overflow-hidden bg-black flex items-center justify-center max-h-[520px]">
                            <img
                              src={msg.generated_image.image_url}
                              alt={msg.generated_image.prompt}
                              className="w-full h-auto max-h-[520px] object-contain cursor-pointer transition-transform duration-300 group-hover/img:scale-[1.01]"
                              onClick={() => setFullscreenImage(msg.generated_image!.image_url)}
                              loading="eager"
                            />
                            {/* Quick Action Overlay */}
                            <div className="absolute top-3 right-3 flex items-center gap-2 opacity-0 group-hover/img:opacity-100 transition-opacity bg-slate-950/85 backdrop-blur-md p-1.5 rounded-xl border border-slate-700 shadow-lg">
                              <button
                                onClick={() => setFullscreenImage(msg.generated_image!.image_url)}
                                className="p-1.5 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-white transition-colors"
                                title="Fullscreen zoom"
                              >
                                <Maximize2 className="w-4 h-4" />
                              </button>
                              <a
                                href={msg.generated_image.image_url}
                                target="_blank"
                                download={`infera_${Date.now()}.jpg`}
                                className="p-1.5 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-white transition-colors"
                                title="Download high resolution"
                              >
                                <Download className="w-4 h-4" />
                              </a>
                            </div>
                          </div>

                          {/* Image Metadata & Prompt Details */}
                          <div className="p-4 pt-1 space-y-2 border-t border-slate-800/80">
                            <div className="flex items-center justify-between text-xs text-slate-400">
                              <span className="font-semibold text-slate-300 flex items-center gap-1.5">
                                <Palette className="w-3.5 h-3.5 text-cyan-400" />
                                FLUX Diffusion • 1024x1024
                              </span>
                              <a
                                href={msg.generated_image.image_url}
                                target="_blank"
                                download={`infera_${Date.now()}.jpg`}
                                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-400/30 text-cyan-300 font-semibold transition-colors"
                              >
                                <Download className="w-3.5 h-3.5" />
                                <span>Download HD</span>
                              </a>
                            </div>

                            {msg.generated_image.enhanced_prompt && (
                              <details className="text-[11px] text-slate-400 group/details cursor-pointer">
                                <summary className="text-slate-500 hover:text-slate-300 transition-colors">
                                  Prompt revision &amp; styling metadata
                                </summary>
                                <p className="mt-1.5 p-2.5 rounded-xl bg-slate-950 border border-slate-800/80 font-mono text-[11px] text-slate-300 leading-relaxed">
                                  {msg.generated_image.enhanced_prompt}
                                </p>
                              </details>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Action buttons for assistant message */}
                      {!isUser && !msg.isStreaming && msg.content && (
                        <div className="flex items-center justify-between pt-3 mt-3 border-t border-slate-700/50 text-xs text-slate-400">
                          <button
                            onClick={() => handleCopy(msg.content, msg.id)}
                            className="flex items-center gap-1 hover:text-cyan-300 transition-colors"
                          >
                            {copiedIndex === msg.id ? (
                              <>
                                <Check className="w-3.5 h-3.5 text-emerald-400" />
                                <span className="text-emerald-400">Copied!</span>
                              </>
                            ) : (
                              <>
                                <Copy className="w-3.5 h-3.5" />
                                <span>Copy</span>
                              </>
                            )}
                          </button>

                          {msg.status && (
                            <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-cyan-950/70 border border-cyan-500/20 text-cyan-300">
                              {msg.status}
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Expandable Source Grounding Evidence */}
                    {!isUser && msg.evidence && msg.evidence.length > 0 && (
                      <div className="rounded-xl bg-[#091120] border border-cyan-500/15 overflow-hidden text-xs">
                        <button
                          onClick={() =>
                            setExpandedEvidence((prev) => ({ ...prev, [msg.id]: !prev[msg.id] }))
                          }
                          className="w-full flex items-center justify-between px-3.5 py-2 text-slate-300 hover:text-cyan-300 bg-slate-900/40 transition-colors"
                        >
                          <div className="flex items-center gap-2">
                            <FileCheck className="w-3.5 h-3.5 text-emerald-400" />
                            <span className="font-medium">
                              Grounding Sources ({msg.evidence.length} citations)
                            </span>
                          </div>
                          {expandedEvidence[msg.id] ? (
                            <ChevronDown className="w-4 h-4" />
                          ) : (
                            <ChevronRight className="w-4 h-4" />
                          )}
                        </button>

                        {expandedEvidence[msg.id] && (
                          <div className="p-3 space-y-2 border-t border-cyan-500/15">
                            {msg.evidence.map((ev, eIdx) => (
                              <div
                                key={eIdx}
                                className="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800"
                              >
                                <div className="flex items-center justify-between font-semibold text-cyan-300 mb-1">
                                  <span>{ev.document_name}</span>
                                  <span className="text-[11px] text-slate-400">
                                    Page {ev.page || "N/A"}{ev.section ? ` • ${ev.section}` : ""}
                                  </span>
                                </div>
                                <p className="text-slate-400 text-xs italic line-clamp-3">
                                  "{ev.chunk_content}"
                                </p>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Clickable Suggestion Chips */}
                    {!isUser && msg.suggested_chips && msg.suggested_chips.length > 0 && (
                      <div className="flex flex-wrap gap-2 pt-1">
                        {msg.suggested_chips.map((chip, cIdx) => (
                          <button
                            key={cIdx}
                            onClick={() => handleSendMessage(chip)}
                            className="text-xs bg-cyan-950/50 hover:bg-cyan-900/60 text-cyan-200 border border-cyan-500/30 hover:border-cyan-400 px-3 py-1.5 rounded-full transition-all flex items-center gap-1.5 shadow-sm"
                          >
                            <Sparkles className="w-3 h-3 text-cyan-400 flex-shrink-0" />
                            <span>{chip}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="w-8 h-8 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center flex-shrink-0 text-slate-300 shadow">
                      <UserIcon className="w-4 h-4" />
                    </div>
                  )}
                </div>
              );
            })
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Staged Upload Files Bar */}
        {stagedFiles.length > 0 && (
          <div className="px-6 py-2 bg-[#091222] border-t border-cyan-500/15 flex items-center gap-2 overflow-x-auto">
            <span className="text-xs text-slate-400 font-medium flex-shrink-0">Staged Attachments:</span>
            {stagedFiles.map((file, idx) => (
              <div
                key={idx}
                className="flex items-center gap-1.5 bg-cyan-950/80 border border-cyan-500/30 text-cyan-200 text-xs px-2.5 py-1 rounded-lg flex-shrink-0"
              >
                {file.type.startsWith("image") ? (
                  <ImageIcon className="w-3.5 h-3.5 text-cyan-400" />
                ) : (
                  <FileText className="w-3.5 h-3.5 text-cyan-400" />
                )}
                <span className="truncate max-w-[140px]">{file.name}</span>
                <button onClick={() => removeStagedFile(idx)} className="hover:text-rose-400">
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Upload Status Banner */}
        {isUploading && (
          <div className="px-6 py-2 bg-blue-950/60 border-t border-blue-500/30 flex items-center gap-2 text-xs text-blue-300 animate-pulse">
            <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
            <span>{uploadStatusText}</span>
          </div>
        )}

        {/* 3. Omni-Input Bar */}
        <div className="p-4 md:p-6 bg-[#070d18] border-t border-cyan-500/15">
          <div className="max-w-4xl mx-auto relative rounded-2xl bg-[#0e172a] border border-cyan-500/25 shadow-[0_0_20px_rgba(0,0,0,0.5)] focus-within:border-cyan-400 transition-all p-2 flex flex-col gap-2">
            <textarea
              ref={textareaRef}
              rows={1}
              value={inputContent}
              onChange={(e) => setInputContent(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything across uploaded documents, compare texts, or upload files..."
              className="w-full bg-transparent text-slate-100 placeholder-slate-400 text-sm px-3 py-2 resize-none focus:outline-none max-h-36 min-h-[44px]"
            />

            <div className="flex items-center justify-between px-2 pt-1 border-t border-slate-800">
              <div className="flex items-center gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.json,.txt,.md,.png,.jpg,.jpeg,.webp"
                  onChange={handleFileSelect}
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-300 bg-slate-900/80 hover:bg-slate-800 px-3 py-1.5 rounded-lg border border-slate-700 transition-colors"
                >
                  <Paperclip className="w-4 h-4" />
                  <span>Attach Document</span>
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setInputContent("/image ");
                    textareaRef.current?.focus();
                  }}
                  className="flex items-center gap-1.5 text-xs text-purple-300 hover:text-purple-200 bg-purple-950/40 hover:bg-purple-900/50 px-3 py-1.5 rounded-lg border border-purple-500/30 transition-colors"
                  title="Generate an AI visual diagram or illustration"
                >
                  <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                  <span>AI Image</span>
                </button>
              </div>

              <button
                type="button"
                disabled={(!inputContent.trim() && stagedFiles.length === 0) || isStreaming || isUploading}
                onClick={() => handleSendMessage()}
                className="w-9 h-9 rounded-xl bg-gradient-to-tr from-cyan-400 to-blue-600 hover:from-cyan-300 hover:to-blue-500 disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center text-slate-950 font-bold shadow-[0_0_15px_rgba(0,229,255,0.3)] transition-all"
              >
                {isStreaming || isUploading ? (
                  <Loader2 className="w-4 h-4 animate-spin text-slate-950" />
                ) : (
                  <Send className="w-4 h-4 text-slate-950" />
                )}
              </button>
            </div>
          </div>
          <div className="text-center text-[11px] text-slate-400 mt-2">
            Infera can analyze multi-page documents and images with verified source citations.
          </div>
        </div>
      </div>

      {/* Fullscreen Lightbox Modal */}
      {fullscreenImage && (
        <div 
          className="fixed inset-0 z-50 bg-slate-950/95 backdrop-blur-xl flex items-center justify-center p-4 cursor-pointer"
          onClick={() => setFullscreenImage(null)}
        >
          <div className="relative max-w-5xl max-h-[92vh]" onClick={(e) => e.stopPropagation()}>
            <img
              src={fullscreenImage}
              alt="Fullscreen Preview"
              className="w-full h-auto max-h-[86vh] object-contain rounded-2xl shadow-[0_0_60px_rgba(0,229,255,0.3)] border border-cyan-500/40"
            />
            <div className="flex items-center justify-between mt-3 text-xs text-slate-400 px-2">
              <span>Click backdrop or press anywhere to close</span>
              <a
                href={fullscreenImage}
                target="_blank"
                download="infera_artwork.jpg"
                className="text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1.5 px-3 py-1 rounded-lg bg-cyan-950/80 border border-cyan-500/30"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Save Image File</span>
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
