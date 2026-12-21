'use client';

import React, { useState, useEffect, useMemo, useRef } from "react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { 
  Network, 
  Filter, 
  ZoomIn, 
  ZoomOut, 
  Maximize, 
  BrainCircuit, 
  Users, 
  Building, 
  Layers, 
  ShieldAlert, 
  FileText, 
  Loader2, 
  Search,
  Sparkles,
  ArrowRight,
  TrendingUp,
  Cpu
} from "lucide-react";
import { getDocuments, getDocumentDetails, getOllamaGraph } from "@/lib/api";

interface GraphNode {
  id: string;
  label: string;
  type: 'entity' | 'clause' | 'risk' | 'obligation' | 'metric' | string;
  description: string;
  score: number;
  x?: number;
  y?: number;
}

interface GraphEdge {
  source: string;
  target: string;
  relationship: string;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>("all");
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [loading, setLoading] = useState(true);
  const [zoomLevel, setZoomLevel] = useState(1);
  const [searchFilter, setSearchFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState<string>("all");

  // Load user documents
  useEffect(() => {
    getDocuments().then((docs) => {
      setDocuments(docs);
    }).catch(console.error);
  }, []);

  // Fetch or generate graph based on selected document
  useEffect(() => {
    setLoading(true);
    async function loadGraph() {
      try {
        let textToAnalyze = "";
        let titleToAnalyze = "Universal Knowledge Base";

        if (selectedDocId !== "all") {
          const docDetail = await getDocumentDetails(selectedDocId);
          if (docDetail && docDetail.pages && docDetail.pages.length > 0) {
            textToAnalyze = docDetail.pages.map((p: any) => p.text || "").join("\n\n");
            titleToAnalyze = docDetail.name || "Document";
          }
        } else if (documents.length > 0) {
          titleToAnalyze = "Aggregated Enterprise Corpus";
          textToAnalyze = documents.map(d => d.name).join(". ") + ". Multimodal documents processed into vector space.";
        }

        const res = await getOllamaGraph(textToAnalyze || "Infera multimodal platform architecture", titleToAnalyze);
        if (res.graph && res.graph.nodes) {
          // Layout nodes dynamically in a circular / force layout
          const nodesCount = res.graph.nodes.length;
          const radius = 180;
          const centerX = 340;
          const centerY = 240;

          const positionedNodes = res.graph.nodes.map((node: GraphNode, i: number) => {
            const angle = (i / nodesCount) * 2 * Math.PI - Math.PI / 2;
            const jitter = (i % 2 === 0 ? 1 : 0.85);
            return {
              ...node,
              x: Math.round(centerX + Math.cos(angle) * (radius * jitter)),
              y: Math.round(centerY + Math.sin(angle) * (radius * jitter)),
            };
          });

          setGraphData({
            nodes: positionedNodes,
            edges: res.graph.edges || []
          });
          if (positionedNodes.length > 0) {
            setSelectedNode(positionedNodes[0]);
          }
        }
      } catch (err) {
        console.error("Failed to load knowledge graph:", err);
      } finally {
        setLoading(false);
      }
    }

    loadGraph();
  }, [selectedDocId, documents]);

  // Filtered nodes
  const filteredNodes = useMemo(() => {
    if (!graphData) return [];
    return graphData.nodes.filter(n => {
      const matchesSearch = !searchFilter || n.label.toLowerCase().includes(searchFilter.toLowerCase()) || n.description.toLowerCase().includes(searchFilter.toLowerCase());
      const matchesType = typeFilter === "all" || n.type.toLowerCase() === typeFilter.toLowerCase();
      return matchesSearch && matchesType;
    });
  }, [graphData, searchFilter, typeFilter]);

  const filteredNodeIds = useMemo(() => new Set(filteredNodes.map(n => n.id)), [filteredNodes]);

  // Edges between filtered nodes
  const filteredEdges = useMemo(() => {
    if (!graphData) return [];
    return graphData.edges.filter(e => filteredNodeIds.has(e.source) && filteredNodeIds.has(e.target));
  }, [graphData, filteredNodeIds]);

  const getNodeColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'risk':
        return { stroke: '#f43f5e', fill: 'rgba(244,63,94,0.15)', text: 'text-rose-400', badge: 'bg-rose-500/20 text-rose-300 border-rose-500/30' };
      case 'obligation':
        return { stroke: '#f59e0b', fill: 'rgba(245,158,11,0.15)', text: 'text-amber-400', badge: 'bg-amber-500/20 text-amber-300 border-amber-500/30' };
      case 'clause':
        return { stroke: '#3b82f6', fill: 'rgba(59,130,246,0.15)', text: 'text-blue-400', badge: 'bg-blue-500/20 text-blue-300 border-blue-500/30' };
      case 'metric':
        return { stroke: '#10b981', fill: 'rgba(16,185,129,0.15)', text: 'text-emerald-400', badge: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' };
      default:
        return { stroke: '#00e5ff', fill: 'rgba(0,229,255,0.15)', text: 'text-cyan-400', badge: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30' };
    }
  };

  const nodeMap = useMemo(() => {
    const map = new Map<string, GraphNode>();
    graphData?.nodes.forEach(n => map.set(n.id, n));
    return map;
  }, [graphData]);

  // Relationships connected to the selected node
  const relatedEdges = useMemo(() => {
    if (!selectedNode || !graphData) return [];
    return graphData.edges.filter(e => e.source === selectedNode.id || e.target === selectedNode.id);
  }, [selectedNode, graphData]);

  return (
    <div className="flex flex-col h-full gap-5">
      {/* Top Header & Controls */}
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 shrink-0">
        <div>
          <div className="text-micro text-cyan-400 mb-1 flex items-center gap-2 font-mono tracking-widest font-semibold uppercase">
            <Network className="w-3.5 h-3.5 text-cyan-400" /> MULTIMODAL KNOWLEDGE GRAPH
          </div>
          <h1 className="text-2xl lg:text-3xl font-extrabold text-white tracking-tight">Semantic Entity Network</h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Document Scope Selector */}
          <div className="relative">
            <select
              value={selectedDocId}
              onChange={(e) => setSelectedDocId(e.target.value)}
              className="bg-[#0b151f] border border-cyan-500/30 rounded-xl px-3.5 py-2 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-400 shadow-sm appearance-none pr-8 cursor-pointer"
            >
              <option value="all">🌐 All Documents (Aggregated Graph)</option>
              {documents.map((doc) => (
                <option key={doc.id} value={doc.id}>
                  📄 {doc.name}
                </option>
              ))}
            </select>
            <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-cyan-400 text-[10px]">
              ▼
            </div>
          </div>

          {/* Quick Search */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              placeholder="Filter nodes..."
              className="bg-[#0b151f] border border-slate-700/60 rounded-xl pl-8 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-400 font-sans"
            />
          </div>
        </div>
      </header>

      {/* Type Filter Chips */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs font-mono">
        {['all', 'clause', 'entity', 'risk', 'obligation', 'metric'].map((type) => (
          <button
            key={type}
            onClick={() => setTypeFilter(type)}
            className={`px-3 py-1 rounded-xl transition-all border ${
              typeFilter === type
                ? 'bg-cyan-500/20 text-cyan-300 border-cyan-400/50 shadow-sm font-bold'
                : 'bg-slate-900/60 text-slate-400 border-slate-800 hover:text-white'
            }`}
          >
            {type.toUpperCase()}
          </button>
        ))}
      </div>

      {/* Main Canvas and Inspector Grid */}
      <div className="flex-1 flex flex-col lg:flex-row gap-5 min-h-[500px]">
        
        {/* Main Graph Canvas Panel */}
        <div className="flex-1 relative rounded-2xl border border-cyan-500/20 bg-[#040812] overflow-hidden flex shadow-2xl shadow-cyan-950/20 min-h-[420px]">
          
          {/* Subtle Cyber Grid */}
          <div className="absolute inset-0 bg-[linear-gradient(rgba(0,229,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(0,229,255,0.03)_1px,transparent_1px)] bg-[size:40px_40px] pointer-events-none" />
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(0,229,255,0.06)_0%,transparent_70%)] pointer-events-none" />

          {loading ? (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 z-30 bg-[#040812]/80 backdrop-blur-sm">
              <Loader2 className="w-9 h-9 text-cyan-400 animate-spin" />
              <p className="text-xs font-mono text-cyan-300 tracking-wider">Extracting Neural Knowledge Graph from Corpus...</p>
            </div>
          ) : (
            <svg 
              className="w-full h-full cursor-grab active:cursor-grabbing select-none"
              viewBox="0 0 680 480"
              style={{ transform: `scale(${zoomLevel})`, transformOrigin: 'center center', transition: 'transform 0.2s ease-out' }}
            >
              {/* Edges Lines */}
              {filteredEdges.map((edge, idx) => {
                const src = nodeMap.get(edge.source);
                const tgt = nodeMap.get(edge.target);
                if (!src || !tgt || src.x === undefined || tgt.x === undefined || src.y === undefined || tgt.y === undefined) return null;

                const isConnectedToSelected = selectedNode && (selectedNode.id === src.id || selectedNode.id === tgt.id);
                const midX = (src.x + tgt.x) / 2;
                const midY = (src.y + tgt.y) / 2;

                return (
                  <g key={idx}>
                    <line
                      x1={src.x}
                      y1={src.y}
                      x2={tgt.x}
                      y2={tgt.y}
                      stroke={isConnectedToSelected ? "#00e5ff" : "rgba(59,130,246,0.3)"}
                      strokeWidth={isConnectedToSelected ? "2.5" : "1.2"}
                      strokeDasharray={isConnectedToSelected ? "4 2" : undefined}
                    />
                    {/* Relationship Badge Pill */}
                    <rect
                      x={midX - 35}
                      y={midY - 8}
                      width={70}
                      height={16}
                      rx={8}
                      fill="#070d1a"
                      stroke={isConnectedToSelected ? "rgba(0,229,255,0.6)" : "rgba(255,255,255,0.1)"}
                      strokeWidth="1"
                    />
                    <text
                      x={midX}
                      y={midY + 3.5}
                      fill={isConnectedToSelected ? "#00e5ff" : "#94a3b8"}
                      fontSize="8"
                      fontFamily="monospace"
                      textAnchor="middle"
                    >
                      {edge.relationship.replace(/_/g, ' ')}
                    </text>
                  </g>
                );
              })}

              {/* Nodes Orbs */}
              {filteredNodes.map((node) => {
                if (node.x === undefined || node.y === undefined) return null;
                const isSelected = selectedNode?.id === node.id;
                const colors = getNodeColor(node.type);

                return (
                  <g
                    key={node.id}
                    className="cursor-pointer group"
                    onClick={() => setSelectedNode(node)}
                  >
                    {/* Outer Glow Halo if selected */}
                    {isSelected && (
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r="32"
                        fill="none"
                        stroke="#00e5ff"
                        strokeWidth="1.5"
                        strokeDasharray="4 3"
                        className="animate-[spin_20s_linear_infinite]"
                      />
                    )}

                    {/* Node Core */}
                    <circle
                      cx={node.x}
                      cy={node.y}
                      r="22"
                      fill={colors.fill}
                      stroke={colors.stroke}
                      strokeWidth={isSelected ? "3" : "1.8"}
                      className="transition-all duration-300"
                    />

                    {/* Center Icon Initial / Metric */}
                    <text
                      x={node.x}
                      y={node.y + 4}
                      fill="#ffffff"
                      fontSize="10"
                      fontWeight="bold"
                      fontFamily="monospace"
                      textAnchor="middle"
                    >
                      {node.score}%
                    </text>

                    {/* Node Label Below */}
                    <text
                      x={node.x}
                      y={node.y + 36}
                      fill={isSelected ? "#00e5ff" : "#e2e8f0"}
                      fontSize="11"
                      fontWeight={isSelected ? "bold" : "normal"}
                      fontFamily="sans-serif"
                      textAnchor="middle"
                      className="drop-shadow-md select-none"
                    >
                      {node.label.length > 20 ? node.label.slice(0, 18) + '...' : node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}

          {/* Graph Controls */}
          <div className="absolute bottom-4 right-4 flex flex-col gap-2 z-20">
            <button
              onClick={() => setZoomLevel(prev => Math.min(prev + 0.2, 2.0))}
              className="w-8 h-8 bg-slate-900/90 border border-slate-700/60 rounded-xl flex items-center justify-center text-slate-300 hover:text-white hover:border-cyan-400 transition-colors shadow-lg"
              title="Zoom In"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              onClick={() => setZoomLevel(prev => Math.max(prev - 0.2, 0.6))}
              className="w-8 h-8 bg-slate-900/90 border border-slate-700/60 rounded-xl flex items-center justify-center text-slate-300 hover:text-white hover:border-cyan-400 transition-colors shadow-lg"
              title="Zoom Out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <button
              onClick={() => setZoomLevel(1)}
              className="w-8 h-8 bg-slate-900/90 border border-slate-700/60 rounded-xl flex items-center justify-center text-slate-300 hover:text-white hover:border-cyan-400 transition-colors shadow-lg"
              title="Reset Zoom"
            >
              <Maximize className="w-4 h-4" />
            </button>
          </div>

          {/* Graph Legend Overlay */}
          <div className="absolute top-4 left-4 glass-panel bg-[#070d18]/85 p-3 rounded-xl border border-cyan-500/20 text-[11px] font-mono z-20 backdrop-blur-md space-y-1.5">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-cyan-400 shadow-[0_0_8px_#00e5ff]" /> <span>Entity</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-blue-500 shadow-[0_0_8px_#3b82f6]" /> <span>Clause</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-rose-500 shadow-[0_0_8px_#f43f5e]" /> <span>Risk</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-amber-500 shadow-[0_0_8px_#f59e0b]" /> <span>Obligation</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_#10b981]" /> <span>Metric</span>
            </div>
          </div>
        </div>

        {/* Side Node Inspector Details */}
        <aside className="w-full lg:w-88 shrink-0 flex flex-col gap-4">
          <GlassPanel className="p-6 flex-1 flex flex-col bg-[#0b1120]/85 backdrop-blur-xl border border-cyan-500/20 rounded-2xl shadow-xl">
            <div className="text-micro font-mono text-cyan-400 mb-1 tracking-widest uppercase font-bold flex items-center gap-1.5">
              <BrainCircuit className="w-3.5 h-3.5" /> NODE METRICS INSPECTOR
            </div>

            {selectedNode ? (
              <div className="space-y-5 mt-2 flex-1 flex flex-col">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className={`text-[10px] font-mono px-2.5 py-0.5 rounded-full border font-bold uppercase ${getNodeColor(selectedNode.type).badge}`}>
                      {selectedNode.type}
                    </span>
                    <span className="text-xs font-mono font-bold text-cyan-300">
                      Score: {selectedNode.score}%
                    </span>
                  </div>
                  <h3 className="text-lg font-bold text-white tracking-tight leading-snug">
                    {selectedNode.label}
                  </h3>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 text-xs text-slate-300 leading-relaxed font-sans">
                  {selectedNode.description}
                </div>

                {/* Score Progress Bar */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs font-mono">
                    <span className="text-slate-400">Semantic Alignment</span>
                    <span className="text-cyan-300 font-bold">{selectedNode.score}%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                    <div 
                      className="h-full bg-gradient-to-r from-cyan-400 to-blue-500 shadow-[0_0_10px_rgba(0,229,255,0.7)]" 
                      style={{ width: `${selectedNode.score}%` }} 
                    />
                  </div>
                </div>

                {/* Connected Relationships */}
                <div className="flex-1 space-y-2 pt-3 border-t border-slate-800/80">
                  <div className="text-[11px] font-mono font-bold text-slate-400 uppercase tracking-wider">
                    Connected Relationships ({relatedEdges.length})
                  </div>

                  {relatedEdges.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">No adjacent edges linked to this entity.</p>
                  ) : (
                    <div className="space-y-2 max-h-[160px] overflow-y-auto pr-1 custom-scrollbar">
                      {relatedEdges.map((edge, idx) => {
                        const otherNodeId = edge.source === selectedNode.id ? edge.target : edge.source;
                        const otherNode = nodeMap.get(otherNodeId);
                        const isOutgoing = edge.source === selectedNode.id;

                        return (
                          <div 
                            key={idx} 
                            onClick={() => otherNode && setSelectedNode(otherNode)}
                            className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800 text-xs hover:border-cyan-500/40 cursor-pointer transition-colors space-y-1"
                          >
                            <div className="flex items-center justify-between text-[10px] font-mono text-cyan-400">
                              <span>{isOutgoing ? 'OUTGOING →' : '← INCOMING'}</span>
                              <span className="text-slate-400 font-semibold">{edge.relationship.replace(/_/g, ' ')}</span>
                            </div>
                            <div className="font-semibold text-white truncate">
                              {otherNode?.label || otherNodeId}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-slate-800/80 text-[11px] font-mono text-slate-500 text-center">
                  Live synthesized with Ollama spatial matrix
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-8 text-slate-500 font-mono text-xs">
                <Network className="w-8 h-8 text-slate-700 mb-2" />
                Select any node on the graph to inspect entity attributes.
              </div>
            )}
          </GlassPanel>
        </aside>

      </div>
    </div>
  );
}
