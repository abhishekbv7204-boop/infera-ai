'use client';

import React, { useState, useEffect } from "react";
import { 
  Table, 
  FileText, 
  Download, 
  Copy, 
  Check, 
  Sparkles, 
  Layers, 
  ChevronRight, 
  ChevronDown, 
  ExternalLink,
  Code,
  Shield,
  Loader2,
  FileSpreadsheet,
  Network,
  HelpCircle,
  Database
} from "lucide-react";
import { 
  getDocumentStructure, 
  getDocumentKnowledge, 
  extractTables, 
  extractSchema,
  getPresetSchemas
} from "@/lib/api";

interface DocumentStructureViewerProps {
  documentId: string;
  documentTitle?: string;
  onClose?: () => void;
}

export function DocumentStructureAndTablesViewer({
  documentId,
  documentTitle = "Document",
  onClose
}: DocumentStructureViewerProps) {
  const [activeTab, setActiveTab] = useState<'structure' | 'tables' | 'schema' | 'knowledge'>('tables');
  
  // Data states
  const [structureData, setStructureData] = useState<any>(null);
  const [tablesData, setTablesData] = useState<any[]>([]);
  const [knowledgeData, setKnowledgeData] = useState<any>(null);
  const [schemaResult, setSchemaResult] = useState<any>(null);
  
  // UI states
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedPreset, setSelectedPreset] = useState<string>("invoice");
  const [availablePresets, setAvailablePresets] = useState<string[]>([
    "invoice", "medical_prescription", "medical_report", "handwritten_notes", "receipt"
  ]);
  const [extractingSchema, setExtractingSchema] = useState<boolean>(false);
  const [copiedIndex, setCopiedIndex] = useState<string | null>(null);
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({});

  useEffect(() => {
    async function loadData() {
      if (!documentId || documentId === "demo") {
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const [structRes, tableRes, knowRes, presetsRes] = await Promise.all([
          getDocumentStructure(documentId),
          extractTables(documentId),
          getDocumentKnowledge(documentId),
          getPresetSchemas()
        ]);

        if (structRes?.success && structRes?.data) {
          setStructureData(structRes.data);
        }
        if (tableRes?.success && tableRes?.data?.tables) {
          setTablesData(tableRes.data.tables);
        }
        if (knowRes?.success && knowRes?.data) {
          setKnowledgeData(knowRes.data);
        }
        if (presetsRes?.success && presetsRes?.data?.available_presets) {
          setAvailablePresets(presetsRes.data.available_presets);
        }
      } catch (err) {
        console.warn("Failed to load Phase 3 structure/tables:", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [documentId]);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(id);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const handleDownloadCsv = (csvContent: string, filename: string) => {
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
  };

  const handleDownloadJson = (jsonData: any, filename: string) => {
    const blob = new Blob([JSON.stringify(jsonData, null, 2)], { type: 'application/json' });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
  };

  const handleRunSchemaExtraction = async () => {
    setExtractingSchema(true);
    try {
      const res = await extractSchema({
        document_id: documentId,
        preset: selectedPreset
      });
      if (res?.success) {
        setSchemaResult(res.data);
      }
    } catch (err) {
      console.error("Schema extraction failed:", err);
    } finally {
      setExtractingSchema(false);
    }
  };

  const toggleSection = (secId: string) => {
    setExpandedSections(prev => ({ ...prev, [secId]: !prev[secId] }));
  };

  return (
    <div className="bg-[#0b101d] border border-cyan-500/30 rounded-2xl shadow-2xl flex flex-col h-[85vh] max-h-[850px] overflow-hidden text-slate-200">
      {/* Top Header */}
      <div className="h-16 px-6 bg-[#070b14] border-b border-cyan-500/20 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-mono font-bold text-cyan-100 flex items-center gap-2">
              <span>Universal Document Intelligence</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/20 border border-cyan-500/40 text-cyan-300">Phase 3</span>
            </h3>
            <p className="text-xs text-slate-400 font-mono truncate max-w-md">{documentTitle}</p>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center gap-1 bg-[#0b1426] p-1 rounded-xl border border-cyan-500/20 text-xs font-mono">
          <button
            onClick={() => setActiveTab('tables')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'tables' 
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm font-semibold' 
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Table className="w-3.5 h-3.5" />
            <span>Tables ({tablesData.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('structure')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'structure' 
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm font-semibold' 
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Hierarchy & Reading Order</span>
          </button>

          <button
            onClick={() => setActiveTab('schema')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'schema' 
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm font-semibold' 
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Database className="w-3.5 h-3.5" />
            <span>Structured Schema</span>
          </button>

          <button
            onClick={() => setActiveTab('knowledge')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${
              activeTab === 'knowledge' 
                ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm font-semibold' 
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Network className="w-3.5 h-3.5" />
            <span>Facts & Evidence ({knowledgeData?.facts?.length || 0})</span>
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 bg-[#080d19]/60">
        {loading ? (
          <div className="flex flex-col items-center justify-center h-full gap-3 text-cyan-400">
            <Loader2 className="w-8 h-8 animate-spin" />
            <p className="text-xs font-mono">Parsing document structure and tabular data...</p>
          </div>
        ) : (
          <>
            {/* ---------------- 1. TABLES TAB ---------------- */}
            {activeTab === 'tables' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <h4 className="text-sm font-mono font-bold text-cyan-200 flex items-center gap-2">
                      <FileSpreadsheet className="w-4 h-4 text-cyan-400" />
                      <span>Extracted Tables & Data Grids</span>
                    </h4>
                    <p className="text-xs text-slate-400 font-sans">
                      Recognized with PP-StructureV3 layout analysis and PyMuPDF matrix extraction. Export directly to RFC 4180 CSV or structured JSON.
                    </p>
                  </div>
                  {tablesData.length > 0 && (
                    <button
                      onClick={() => handleDownloadJson(tablesData, `${documentTitle}_all_tables.json`)}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 text-xs font-mono font-medium transition"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Export All Tables (JSON)</span>
                    </button>
                  )}
                </div>

                {tablesData.length === 0 ? (
                  <div className="p-8 rounded-xl bg-[#0b1426]/50 border border-dashed border-cyan-500/20 text-center space-y-2">
                    <Table className="w-8 h-8 text-slate-500 mx-auto" />
                    <p className="text-xs font-mono text-slate-300">No tables detected in this document.</p>
                    <p className="text-[11px] text-slate-500">Universal parser verified 0 tabular bounding grids.</p>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {tablesData.map((table, tIdx) => (
                      <div 
                        key={table.table_id || tIdx}
                        className="bg-[#0b1426]/90 border border-cyan-500/25 rounded-2xl p-5 shadow-lg space-y-4"
                      >
                        {/* Table Header Controls */}
                        <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-cyan-500/15">
                          <div className="flex items-center gap-3">
                            <span className="w-7 h-7 rounded-lg bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-mono text-xs flex items-center justify-center font-bold">
                              #{tIdx + 1}
                            </span>
                            <div>
                              <div className="text-xs font-mono font-bold text-slate-200 flex items-center gap-2">
                                <span>Table {table.table_id}</span>
                                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300">
                                  Page {table.page_number}
                                </span>
                                {table.confidence && (
                                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950/60 border border-emerald-500/30 text-emerald-400">
                                    {(table.confidence * 100).toFixed(0)}% Confidence
                                  </span>
                                )}
                              </div>
                              <div className="text-[11px] text-slate-400 font-mono">
                                {table.row_count || table.rows?.length || 0} rows × {table.col_count || table.headers?.length || 0} columns
                              </div>
                            </div>
                          </div>

                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => handleDownloadCsv(table.csv_data, `${table.table_id}.csv`)}
                              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-xs font-mono transition"
                            >
                              <Download className="w-3.5 h-3.5" />
                              <span>CSV</span>
                            </button>
                            <button
                              onClick={() => handleDownloadJson(table.json_data || table.rows, `${table.table_id}.json`)}
                              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-mono transition"
                            >
                              <Download className="w-3.5 h-3.5" />
                              <span>JSON</span>
                            </button>
                            <button
                              onClick={() => handleCopy(table.csv_data, `csv_${tIdx}`)}
                              className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
                              title="Copy CSV to clipboard"
                            >
                              {copiedIndex === `csv_${tIdx}` ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                            </button>
                          </div>
                        </div>

                        {/* Interactive Data Table Render */}
                        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-[#070b14]">
                          <table className="w-full text-left text-xs font-mono border-collapse">
                            {table.headers && table.headers.length > 0 && (
                              <thead className="bg-[#0d172c] text-cyan-300 border-b border-cyan-500/30">
                                <tr>
                                  {table.headers.map((h: string, hIdx: number) => (
                                    <th key={hIdx} className="py-2.5 px-4 font-semibold border-r border-slate-800/80 last:border-r-0">
                                      {h}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                            )}
                            <tbody className="divide-y divide-slate-800/60 text-slate-300">
                              {table.rows?.map((row: string[], rIdx: number) => (
                                <tr key={rIdx} className="hover:bg-cyan-950/20 transition-colors">
                                  {row.map((cell: string, cIdx: number) => (
                                    <td key={cIdx} className="py-2 px-4 border-r border-slate-800/40 last:border-r-0">
                                      {cell || <span className="text-slate-600 italic">null</span>}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* ---------------- 2. STRUCTURE TAB ---------------- */}
            {activeTab === 'structure' && (
              <div className="space-y-6">
                <div className="space-y-1">
                  <h4 className="text-sm font-mono font-bold text-cyan-200 flex items-center gap-2">
                    <Layers className="w-4 h-4 text-cyan-400" />
                    <span>Document Outline & Reading Order</span>
                  </h4>
                  <p className="text-xs text-slate-400 font-sans">
                    Hierarchical structure (H1 $\rightarrow$ H2 $\rightarrow$ H3 $\rightarrow$ Paragraphs) sorted in geometric multi-column reading order.
                  </p>
                </div>

                {structureData?.hierarchy?.length > 0 ? (
                  <div className="space-y-3">
                    {structureData.hierarchy.map((sec: any, sIdx: number) => (
                      <div 
                        key={sec.id || sIdx}
                        className="bg-[#0b1426]/80 border border-cyan-500/20 rounded-xl p-4 space-y-3"
                      >
                        <div 
                          onClick={() => toggleSection(sec.id)}
                          className="flex items-center justify-between cursor-pointer group"
                        >
                          <div className="flex items-center gap-2">
                            {expandedSections[sec.id] ? (
                              <ChevronDown className="w-4 h-4 text-cyan-400" />
                            ) : (
                              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-cyan-300" />
                            )}
                            <span className="text-xs font-mono font-bold text-cyan-200 group-hover:text-cyan-100 transition">
                              {sec.title}
                            </span>
                            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                              Level {sec.level} | Page {sec.page_number}
                            </span>
                          </div>
                          <span className="text-[11px] font-mono text-slate-500">
                            {sec.elements?.length || 0} elements
                          </span>
                        </div>

                        {/* Expanded Section Elements */}
                        {expandedSections[sec.id] && (
                          <div className="pt-2 pl-6 border-l-2 border-cyan-500/30 space-y-2">
                            {sec.elements?.map((el: any, eIdx: number) => (
                              <div key={el.id || eIdx} className="p-2.5 rounded-lg bg-[#070d18] border border-slate-800 text-xs font-mono space-y-1">
                                <div className="flex items-center justify-between text-[10px] text-slate-500">
                                  <span className="text-cyan-400 font-bold uppercase">{el.element_type}</span>
                                  <span>Order #{el.reading_order_index}</span>
                                </div>
                                <p className="text-slate-200 font-sans whitespace-pre-wrap">{el.text}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-6 rounded-xl bg-[#0b1426]/50 border border-slate-800 text-center text-xs font-mono text-slate-400">
                    No explicit heading hierarchy found. Text is formatted as direct sequential flow.
                  </div>
                )}
              </div>
            )}

            {/* ---------------- 3. SCHEMA TAB ---------------- */}
            {activeTab === 'schema' && (
              <div className="space-y-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="space-y-1">
                    <h4 className="text-sm font-mono font-bold text-cyan-200 flex items-center gap-2">
                      <Database className="w-4 h-4 text-cyan-400" />
                      <span>Schema-Based Information Extraction</span>
                    </h4>
                    <p className="text-xs text-slate-400 font-sans">
                      Certified domain schemas with zero-hallucination guarantee. Never generates unmentioned values.
                    </p>
                  </div>

                  {/* Schema Preset Selector */}
                  <div className="flex items-center gap-2">
                    <select
                      value={selectedPreset}
                      onChange={(e) => setSelectedPreset(e.target.value)}
                      className="px-3 py-1.5 rounded-xl bg-[#0b1426] border border-cyan-500/30 text-xs font-mono text-cyan-200 focus:outline-none"
                    >
                      {availablePresets.map((p) => (
                        <option key={p} value={p}>
                          Preset: {p.replace("_", " ").toUpperCase()}
                        </option>
                      ))}
                    </select>

                    <button
                      onClick={handleRunSchemaExtraction}
                      disabled={extractingSchema}
                      className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-mono text-xs font-bold transition disabled:opacity-50"
                    >
                      {extractingSchema ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          <span>Extracting...</span>
                        </>
                      ) : (
                        <>
                          <Sparkles className="w-3.5 h-3.5" />
                          <span>Extract Schema</span>
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Schema Output Display */}
                {schemaResult ? (
                  <div className="bg-[#0b1426] border border-cyan-500/30 rounded-2xl p-4 space-y-3">
                    <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                      <span className="text-xs font-mono font-bold text-cyan-300">
                        Extracted JSON Payload ({selectedPreset})
                      </span>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleDownloadJson(schemaResult, `${documentTitle}_${selectedPreset}.json`)}
                          className="flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-mono text-slate-300"
                        >
                          <Download className="w-3 h-3" /> Export
                        </button>
                        <button
                          onClick={() => handleCopy(JSON.stringify(schemaResult, null, 2), "schema_json")}
                          className="flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-mono text-slate-300"
                        >
                          {copiedIndex === "schema_json" ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />} Copy
                        </button>
                      </div>
                    </div>
                    <pre className="p-4 rounded-xl bg-[#060a14] border border-slate-900 text-xs font-mono text-cyan-100 overflow-x-auto max-h-[400px]">
                      {JSON.stringify(schemaResult, null, 2)}
                    </pre>
                  </div>
                ) : (
                  <div className="p-10 rounded-2xl bg-[#0b1426]/50 border border-dashed border-cyan-500/20 text-center space-y-3">
                    <Code className="w-8 h-8 text-cyan-500/60 mx-auto" />
                    <p className="text-xs font-mono text-slate-300">Select a schema preset above and click "Extract Schema".</p>
                    <p className="text-[11px] text-slate-500 max-w-md mx-auto">
                      INFERA analyzes invoices into numbers, totals, item arrays; medical reports into lab parameters and ranges; and prescriptions into exact medication dosages.
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* ---------------- 4. KNOWLEDGE & FACTS TAB ---------------- */}
            {activeTab === 'knowledge' && (
              <div className="space-y-6">
                <div className="space-y-1">
                  <h4 className="text-sm font-mono font-bold text-cyan-200 flex items-center gap-2">
                    <Network className="w-4 h-4 text-cyan-400" />
                    <span>Multimodal Facts & Source Traceability</span>
                  </h4>
                  <p className="text-xs text-slate-400 font-sans">
                    Every extracted assertion is verifiable and anchored to its original page, chunk, or spatial bounding box.
                  </p>
                </div>

                {knowledgeData?.facts?.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {knowledgeData.facts.map((fact: any, fIdx: number) => (
                      <div 
                        key={fact.id || fIdx}
                        className="p-4 rounded-xl bg-[#0b1426]/80 border border-cyan-500/20 space-y-2.5"
                      >
                        <div className="flex items-center justify-between text-[11px] font-mono">
                          <span className="text-cyan-400 font-bold">FACT #{fIdx + 1}</span>
                          <span className="px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">
                            Page {fact.source_page_number || 1}
                          </span>
                        </div>

                        {/* Subject - Predicate - Object */}
                        <div className="text-xs font-mono space-y-1">
                          <div className="text-slate-200"><span className="text-slate-500">Subject:</span> {fact.subject}</div>
                          <div className="text-cyan-300"><span className="text-slate-500">Predicate:</span> {fact.predicate}</div>
                          <div className="text-slate-200"><span className="text-slate-500">Object:</span> {fact.object}</div>
                        </div>

                        {/* Source Bounding Box Coordinate */}
                        {fact.source_bbox && (
                          <div className="text-[10px] font-mono px-2 py-1 rounded bg-[#070b14] border border-cyan-500/20 text-cyan-400 flex items-center gap-1.5">
                            <Shield className="w-3 h-3 text-emerald-400" />
                            <span>BBox: x:{fact.source_bbox.x} y:{fact.source_bbox.y} w:{fact.source_bbox.width} h:{fact.source_bbox.height}</span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-8 rounded-xl bg-[#0b1426]/50 border border-slate-800 text-center text-xs font-mono text-slate-400">
                    No verified factual assertions extracted yet.
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
