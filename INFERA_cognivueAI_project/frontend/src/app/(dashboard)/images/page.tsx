'use client';

import React, { useState } from "react";
import { 
  Palette, 
  Sparkles, 
  Download, 
  Copy, 
  Check, 
  Maximize2, 
  RefreshCw, 
  Sliders, 
  Image as ImageIcon,
  ExternalLink,
  Layers,
  Wand2,
  Info,
  CheckCircle2
} from "lucide-react";
import { generateAIImage } from "@/lib/api";

interface GeneratedImage {
  id: string;
  image_url: string;
  prompt: string;
  enhanced_prompt: string;
  style: string;
  timestamp: string;
  width: number;
  height: number;
}

const STYLE_OPTIONS = [
  {
    id: "technical_diagram",
    name: "Technical Diagram",
    desc: "Crisp vector architecture & flowcharts",
    icon: Layers,
    badge: "Engineering"
  },
  {
    id: "chalkboard",
    name: "Lecture Blackboard",
    desc: "Green slate with chalk equations & formulas",
    icon: Sparkles,
    badge: "Academic"
  },
  {
    id: "3d_render",
    name: "3D Isometric",
    desc: "Futuristic isometric render with lighting",
    icon: Sliders,
    badge: "Modern"
  },
  {
    id: "photorealistic",
    name: "Photorealistic",
    desc: "Cinematic lighting & 8K studio clarity",
    icon: ImageIcon,
    badge: "Realistic"
  },
  {
    id: "minimal_vector",
    name: "Minimal Vector",
    desc: "Flat minimalist line art & clean palettes",
    icon: Palette,
    badge: "Minimal"
  }
];

const ASPECT_RATIOS = [
  { label: "Square (1:1)", width: 1024, height: 1024 },
  { label: "Slide Landscape (16:9)", width: 1280, height: 720 },
  { label: "Portrait (9:16)", width: 720, height: 1280 }
];

const PRESET_PROMPTS = [
  "OSI 7-Layer Architecture with data encapsulation and protocol headers",
  "HDLC Frame format with bit synchronization flag and CRC error detection",
  "Pure ALOHA vs Slotted ALOHA collision timeline and vulnerable period",
  "Computer network packet switching with routers and routing tables",
  "Microprocessor architecture bus system and ALU execution cycles"
];

export default function ImageStudioPage() {
  const [prompt, setPrompt] = useState<string>("");
  const [selectedStyle, setSelectedStyle] = useState<string>("technical_diagram");
  const [aspectRatio, setAspectRatio] = useState(ASPECT_RATIOS[0]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [currentImage, setCurrentImage] = useState<GeneratedImage | null>(null);
  const [history, setHistory] = useState<GeneratedImage[]>([]);
  const [copiedLink, setCopiedLink] = useState<boolean>(false);
  const [modalImage, setModalImage] = useState<string | null>(null);

  const handleGenerate = async (customPrompt?: string) => {
    const textToGen = customPrompt || prompt;
    if (!textToGen || textToGen.trim().length < 2) return;

    setIsLoading(true);
    try {
      const res = await generateAIImage(
        textToGen, 
        selectedStyle, 
        aspectRatio.width, 
        aspectRatio.height
      );

      const newImg: GeneratedImage = {
        id: `img_${Date.now()}`,
        image_url: res.image_url,
        prompt: res.prompt,
        enhanced_prompt: res.enhanced_prompt,
        style: res.style,
        timestamp: new Date().toLocaleTimeString(),
        width: aspectRatio.width,
        height: aspectRatio.height
      };

      setCurrentImage(newImg);
      setHistory(prev => [newImg, ...prev]);
    } catch (err: any) {
      console.error("Failed to generate image:", err);
      alert(err.message || "Image generation failed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const copyUrl = (url: string) => {
    navigator.clipboard.writeText(url);
    setCopiedLink(true);
    setTimeout(() => setCopiedLink(false), 2000);
  };

  const downloadImage = async (img: GeneratedImage) => {
    try {
      const response = await fetch(img.image_url);
      const blob = await response.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = blobUrl;
      link.download = `infera_${img.style}_${Date.now()}.jpg`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(blobUrl);
    } catch (e) {
      // Direct window open fallback
      window.open(img.image_url, "_blank");
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 space-y-8 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-cyan-500/20 pb-6">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 text-xs font-semibold mb-2">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>AI Multimodal Studio • FLUX & Gemini Engine</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white flex items-center gap-3">
            <Palette className="w-8 h-8 text-cyan-400" />
            Infera AI Image Studio
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Generate high-resolution technical diagrams, blackboard lecture notes, and visual concept art directly from your study prompts.
          </p>
        </div>

        {currentImage && (
          <div className="flex items-center gap-3">
            <button
              onClick={() => copyUrl(currentImage.image_url)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium bg-slate-800/80 hover:bg-slate-700/80 text-slate-200 border border-slate-700 transition-all"
            >
              {copiedLink ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4 text-slate-400" />}
              {copiedLink ? "Copied Link!" : "Copy Link"}
            </button>
            <button
              onClick={() => downloadImage(currentImage)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 transition-all shadow-[0_0_15px_rgba(0,229,255,0.4)]"
            >
              <Download className="w-4 h-4 text-slate-950" />
              Download Full HD
            </button>
          </div>
        )}
      </div>

      {/* Main Studio Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Prompting & Configuration */}
        <div className="lg:col-span-5 space-y-6">
          {/* Prompt Input Card */}
          <div className="bg-slate-900/60 backdrop-blur-md border border-cyan-500/20 rounded-2xl p-5 shadow-xl space-y-4">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Wand2 className="w-4 h-4 text-cyan-400" />
                Describe your image or concept
              </span>
              <span className="text-[10px] text-slate-500">English prompt</span>
            </label>

            <textarea
              rows={4}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g., OSI 7-Layer Protocol Architecture diagram with physical, data link, and network layers..."
              className="w-full bg-slate-950/80 border border-slate-700/80 focus:border-cyan-400 rounded-xl p-3.5 text-sm text-slate-200 outline-none transition-colors resize-none leading-relaxed"
            />

            {/* Quick Presets */}
            <div>
              <span className="text-xs font-semibold text-slate-400 block mb-2">
                Quick Academic Presets:
              </span>
              <div className="flex flex-wrap gap-1.5">
                {PRESET_PROMPTS.map((p, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      setPrompt(p);
                      handleGenerate(p);
                    }}
                    className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-800/80 hover:bg-cyan-950/60 hover:text-cyan-300 hover:border-cyan-800 border border-slate-700/60 text-slate-300 text-left transition-all"
                  >
                    {p.length > 38 ? p.slice(0, 38) + "..." : p}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Style Selection Card */}
          <div className="bg-slate-900/60 backdrop-blur-md border border-cyan-500/20 rounded-2xl p-5 shadow-xl space-y-3">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Palette className="w-4 h-4 text-purple-400" />
              Visual Artistic Style
            </label>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {STYLE_OPTIONS.map((style) => {
                const isSelected = selectedStyle === style.id;
                const Icon = style.icon;
                return (
                  <button
                    key={style.id}
                    onClick={() => setSelectedStyle(style.id)}
                    className={`p-3 rounded-xl border text-left transition-all relative ${
                      isSelected 
                        ? "bg-cyan-950/40 border-cyan-400 shadow-[0_0_15px_rgba(0,229,255,0.25)]" 
                        : "bg-slate-950/60 border-slate-800 hover:border-slate-700"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <Icon className={`w-4 h-4 ${isSelected ? "text-cyan-400" : "text-slate-400"}`} />
                        <span className={`text-xs font-bold ${isSelected ? "text-cyan-300" : "text-slate-200"}`}>
                          {style.name}
                        </span>
                      </div>
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                        {style.badge}
                      </span>
                    </div>
                    <p className="text-[10px] text-slate-400 line-clamp-1">
                      {style.desc}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Aspect Ratio & Resolution */}
          <div className="bg-slate-900/60 backdrop-blur-md border border-cyan-500/20 rounded-2xl p-5 shadow-xl space-y-3">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Sliders className="w-4 h-4 text-emerald-400" />
              Aspect Ratio & Dimensions
            </label>

            <div className="grid grid-cols-3 gap-2">
              {ASPECT_RATIOS.map((ratio) => {
                const isSelected = aspectRatio.label === ratio.label;
                return (
                  <button
                    key={ratio.label}
                    onClick={() => setAspectRatio(ratio)}
                    className={`py-2 px-3 rounded-xl border text-center text-xs font-medium transition-all ${
                      isSelected 
                        ? "bg-emerald-950/40 border-emerald-400 text-emerald-300 shadow-[0_0_15px_rgba(16,185,129,0.2)]" 
                        : "bg-slate-950/60 border-slate-800 text-slate-400 hover:border-slate-700"
                    }`}
                  >
                    {ratio.label}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Generate Button */}
          <button
            onClick={() => handleGenerate()}
            disabled={isLoading || !prompt.trim()}
            className="w-full h-12 inline-flex items-center justify-center gap-2 px-6 rounded-2xl font-bold text-base bg-gradient-to-r from-cyan-500 via-blue-500 to-purple-600 hover:opacity-90 text-slate-950 transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-[0_0_25px_rgba(0,229,255,0.4)]"
          >
            {isLoading ? (
              <>
                <RefreshCw className="w-5 h-5 animate-spin text-slate-950" />
                Synthesizing AI Visual...
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5 text-slate-950" />
                Generate AI Visual
              </>
            )}
          </button>
        </div>

        {/* Right Column: Interactive Canvas & Gallery */}
        <div className="lg:col-span-7 space-y-6">
          {/* Main Visual Display */}
          <div className="bg-slate-900/60 backdrop-blur-md border border-cyan-500/20 rounded-2xl p-6 shadow-2xl min-h-[480px] flex flex-col justify-between relative overflow-hidden">
            {isLoading ? (
              <div className="flex-1 flex flex-col items-center justify-center space-y-4 py-20">
                <div className="w-16 h-16 rounded-full border-4 border-cyan-500/20 border-t-cyan-400 animate-spin shadow-[0_0_25px_rgba(0,229,255,0.5)]" />
                <div className="text-center">
                  <h3 className="text-base font-bold text-white">Synthesizing Visual Concept...</h3>
                  <p className="text-xs text-slate-400 mt-1 max-w-sm">
                    FLUX Neural Diffusion engine is rendering your prompt with {selectedStyle.replace('_', ' ')} aesthetics.
                  </p>
                </div>
              </div>
            ) : currentImage ? (
              <div className="space-y-4">
                {/* Image Container */}
                <div className="relative group rounded-xl overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
                  <img
                    src={currentImage.image_url}
                    alt={currentImage.prompt}
                    className="w-full h-auto max-h-[550px] object-contain rounded-xl shadow-2xl transition-transform duration-300 group-hover:scale-[1.01]"
                    loading="lazy"
                  />

                  {/* Overlay Action Buttons */}
                  <div className="absolute top-3 right-3 flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity bg-slate-950/80 backdrop-blur-md p-1.5 rounded-xl border border-slate-700">
                    <button
                      onClick={() => setModalImage(currentImage.image_url)}
                      className="p-2 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-white transition-colors"
                      title="Fullscreen preview"
                    >
                      <Maximize2 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => downloadImage(currentImage)}
                      className="p-2 hover:bg-slate-800 rounded-lg text-slate-300 hover:text-white transition-colors"
                      title="Download image"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Metadata & Prompt Breakdown */}
                <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800/80 space-y-2">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span className="font-semibold text-slate-300">Prompt:</span>
                    <span>{currentImage.timestamp}</span>
                  </div>
                  <p className="text-xs text-slate-200 font-medium">
                    &quot;{currentImage.prompt}&quot;
                  </p>
                  <p className="text-[11px] text-slate-500 font-mono line-clamp-2">
                    Enhanced: {currentImage.enhanced_prompt}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center space-y-4 py-24 text-center">
                <div className="w-20 h-20 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 shadow-[0_0_25px_rgba(0,229,255,0.2)]">
                  <Palette className="w-10 h-10" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-white">Visual Canvas Ready</h3>
                  <p className="text-xs text-slate-400 mt-1 max-w-sm">
                    Enter a prompt or select an academic preset on the left to render technical diagrams, blackboard formulas, or 3D visuals.
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* History Gallery */}
          {history.length > 1 && (
            <div className="space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                <ImageIcon className="w-4 h-4 text-cyan-400" />
                Session Gallery ({history.length} generated)
              </h3>

              <div className="grid grid-cols-4 sm:grid-cols-5 gap-3">
                {history.map((item) => (
                  <button
                    key={item.id}
                    onClick={() => setCurrentImage(item)}
                    className={`relative rounded-xl overflow-hidden border aspect-square transition-all ${
                      currentImage?.id === item.id 
                        ? "border-cyan-400 ring-2 ring-cyan-400/30 scale-105" 
                        : "border-slate-800 hover:border-slate-700 opacity-70 hover:opacity-100"
                    }`}
                  >
                    <img
                      src={item.image_url}
                      alt={item.prompt}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Fullscreen Preview Modal */}
      {modalImage && (
        <div 
          className="fixed inset-0 z-50 bg-slate-950/95 backdrop-blur-lg flex items-center justify-center p-4 cursor-pointer"
          onClick={() => setModalImage(null)}
        >
          <div className="relative max-w-5xl max-h-[90vh]">
            <img
              src={modalImage}
              alt="Fullscreen Preview"
              className="w-full h-auto max-h-[85vh] object-contain rounded-2xl shadow-[0_0_50px_rgba(0,229,255,0.3)] border border-cyan-500/30"
            />
            <p className="text-center text-xs text-slate-400 mt-3">
              Click anywhere to close full screen
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

