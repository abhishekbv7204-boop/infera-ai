'use client';

import React, { useState, useEffect } from "react";
import { 
  TableProperties, 
  FileText, 
  Plus, 
  Trash2, 
  Loader2, 
  AlertCircle, 
  CheckCircle2, 
  Download, 
  Copy, 
  Check, 
  Sparkles, 
  Code, 
  Table, 
  RefreshCw, 
  Layers, 
  FileSpreadsheet, 
  ArrowRight,
  ShieldCheck,
  FileCode2
} from "lucide-react";
import { getDocuments, extractStructuredData } from "@/lib/api";

type DocumentItem = {
  id: string;
  name: string;
  file_name?: string;
  page_count?: number;
  status?: string;
};

type FieldDefinition = {
  name: string;
  description: string;
  type: 'string' | 'number' | 'boolean' | 'array';
};

const PRESET_TEMPLATES: Record<string, { label: string; icon: string; description: string; fields: FieldDefinition[] }> = {
  contract: {
    label: "Contract & SLA Audit",
    icon: "📜",
    description: "Extract core liability terms, effective dates, and governing law clauses from agreements.",
    fields: [
      { name: "contract_title", description: "Official name or subject matter of the agreement", type: "string" },
      { name: "parties_involved", description: "All legal entities, clients, or vendors entering this agreement", type: "array" },
      { name: "effective_date", description: "Start date or execution date of the contract", type: "string" },
      { name: "liability_cap", description: "Monetary or percentage liability ceiling clause", type: "string" },
      { name: "termination_notice_period", description: "Notice required in days or months for contract cancellation", type: "string" },
      { name: "governing_law_jurisdiction", description: "Governing law, jurisdiction, or arbitration location", type: "string" }
    ]
  },
  invoice: {
    label: "Invoice & Financial Billing",
    icon: "🧾",
    description: "Extract amounts, tax figures, invoice identifiers, and line items.",
    fields: [
      { name: "invoice_number", description: "Invoice number or billing identifier code", type: "string" },
      { name: "vendor_name", description: "Issuing company or merchant name", type: "string" },
      { name: "invoice_date", description: "Issuance date of the invoice", type: "string" },
      { name: "total_amount", description: "Total payable balance including taxes and fees", type: "number" },
      { name: "tax_amount", description: "Total tax or VAT charged", type: "number" },
      { name: "payment_due_date", description: "Due date for payment", type: "string" },
      { name: "purchased_items", description: "List of items, services, or line items billed", type: "array" }
    ]
  },
  syllabus: {
    label: "Course Syllabus & Curriculum",
    icon: "🎓",
    description: "Extract academic modules, core learning outcomes, and technical concepts.",
    fields: [
      { name: "course_title", description: "Subject title or course curriculum name", type: "string" },
      { name: "curriculum_modules", description: "List of units, chapters, or syllabus modules covered", type: "array" },
      { name: "target_level", description: "Academic difficulty level or target audience", type: "string" },
      { name: "core_learning_outcomes", description: "Specific skills and knowledge students acquire", type: "array" },
      { name: "recommended_prerequisites", description: "Prerequisite courses or foundational concepts required", type: "array" }
    ]
  },
  research: {
    label: "Executive Research Brief",
    icon: "🔬",
    description: "Synthesize research thesis, methodology, empirical findings, and identified risks.",
    fields: [
      { name: "research_title", description: "Title or core thesis of the research report", type: "string" },
      { name: "authors_or_organization", description: "Authors, researchers, or publisher organization", type: "string" },
      { name: "executive_summary", description: "Concise summary of findings and conclusions", type: "string" },
      { name: "empirical_findings", description: "Primary quantitative or qualitative findings discovered", type: "array" },
      { name: "critical_risk_factors", description: "Key risks, limitations, or vulnerabilities documented", type: "array" },
      { name: "recommended_actions", description: "Actionable strategic recommendations for stakeholders", type: "array" }
    ]
  }
};

export default function ExtractStudioPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [fields, setFields] = useState<FieldDefinition[]>(PRESET_TEMPLATES.contract.fields);
  const [activePreset, setActivePreset] = useState<string>('contract');
  
  const [loadingDocs, setLoadingDocs] = useState<boolean>(true);
  const [extracting, setExtracting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  
  const [extractedResult, setExtractedResult] = useState<Record<string, any> | null>(null);
  const [viewMode, setViewMode] = useState<'table' | 'json'>('table');
  const [copied, setCopied] = useState<boolean>(false);

  // 1. Fetch available documents
  useEffect(() => {
    setLoadingDocs(true);
    getDocuments()
      .then((docs) => {
        const list = Array.isArray(docs) ? docs : (docs?.data || []);
        setDocuments(list);
        if (list.length > 0) {
          // Prefer CN-notes if available, else first document
          const preferred = list.find((d: any) => d.name?.includes('CN-notes') || d.file_name?.includes('CN-notes')) || list[0];
          setSelectedDocId(preferred.id);
        }
      })
      .catch((err) => {
        console.error("Failed to load documents:", err);
      })
      .finally(() => setLoadingDocs(false));
  }, []);

  // Preset switch
  const handleSelectPreset = (key: string) => {
    setActivePreset(key);
    setFields(PRESET_TEMPLATES[key].fields);
    setExtractedResult(null);
    setError(null);
  };

  // Field manipulation
  const handleAddField = () => {
    const newFieldName = `field_${fields.length + 1}`;
    setFields([
      ...fields,
      { name: newFieldName, description: "Description of the field to extract", type: "string" }
    ]);
  };

  const handleUpdateField = (index: number, key: keyof FieldDefinition, value: string) => {
    const updated = [...fields];
    updated[index] = { ...updated[index], [key]: value };
    setFields(updated);
  };

  const handleRemoveField = (index: number) => {
    if (fields.length <= 1) return;
    setFields(fields.filter((_, i) => i !== index));
  };

  // Run extraction
  const handleRunExtraction = async () => {
    if (!selectedDocId) {
      setError("Please select a document to extract data from.");
      return;
    }
    if (fields.length === 0) {
      setError("Please define at least one field in your schema.");
      return;
    }

    setExtracting(true);
    setError(null);
    setExtractedResult(null);

    try {
      const response = await extractStructuredData(selectedDocId, fields);
      if (response && response.success && response.data) {
        setExtractedResult(response.data);
      } else {
        setError(response?.error?.message || "Structured extraction failed to return results.");
      }
    } catch (err: any) {
      console.error("Extraction error:", err);
      setError(err?.message || "Failed to execute structured schema extraction.");
    } finally {
      setExtracting(false);
    }
  };

  // Copy JSON
  const handleCopyJson = () => {
    if (!extractedResult) return;
    navigator.clipboard.writeText(JSON.stringify(extractedResult, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Download JSON
  const handleDownloadJson = () => {
    if (!extractedResult) return;
    const blob = new Blob([JSON.stringify(extractedResult, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `extracted_schema_${selectedDocId.slice(0, 8)}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  // Export CSV
  const handleExportCsv = () => {
    if (!extractedResult) return;
    const rows = [["Field Name", "Type", "Extracted Value"]];
    fields.forEach(f => {
      const val = extractedResult[f.name];
      const valStr = Array.isArray(val) ? val.join("; ") : (val !== undefined && val !== null ? String(val) : "");
      rows.push([f.name, f.type, `"${valStr.replace(/"/g, '""')}"`]);
    });
    const csvContent = "data:text/csv;charset=utf-8," + rows.map(e => e.join(",")).join("\n");
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `extracted_data_${selectedDocId.slice(0, 8)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const selectedDoc = documents.find(d => d.id === selectedDocId);

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 bg-[#070b12] text-slate-100 font-sans min-h-screen">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Header Banner */}
        <div className="relative overflow-hidden rounded-2xl border border-cyan-500/25 bg-gradient-to-r from-[#0b101d] via-[#0d1627] to-[#0b101d] p-6 backdrop-blur-xl shadow-2xl">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-mono tracking-wider uppercase">
                <TableProperties className="w-4 h-4 text-cyan-400" />
                <span>Cognitive Intelligence • PRD Section 4.4.4</span>
              </div>
              
              <div className="flex items-center gap-3 flex-wrap">
                <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white flex items-center gap-3">
                  Structured Schema Extraction Studio
                </h1>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-cyan-950/80 border border-cyan-500/40 text-cyan-300">
                  <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
                  <span>DETERMINISTIC JSON GUARANTEE</span>
                </span>
              </div>

              <p className="text-xs md:text-sm text-slate-400 max-w-3xl leading-relaxed">
                Transform unstructured documents into deterministic, typed JSON structures and normalized tables with zero hallucinations. Select a verified enterprise schema template or author your own custom typed fields.
              </p>
            </div>

            {/* Document Selection Card */}
            <div className="bg-[#050811]/90 border border-slate-800 rounded-xl p-4 flex flex-col gap-3 min-w-[320px]">
              <div className="flex items-center justify-between text-xs text-slate-300 font-semibold">
                <span>Target Educational / Enterprise Document</span>
                {selectedDoc && (
                  <span className="text-[11px] text-cyan-400 font-mono">
                    {selectedDoc.page_count || 1} pages
                  </span>
                )}
              </div>

              {loadingDocs ? (
                <div className="flex items-center gap-2 text-xs text-slate-400 py-2">
                  <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />
                  <span>Loading documents repository...</span>
                </div>
              ) : (
                <select 
                  value={selectedDocId} 
                  onChange={(e) => setSelectedDocId(e.target.value)}
                  className="bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500 truncate"
                >
                  {documents.length === 0 ? (
                    <option value="">No documents found</option>
                  ) : (
                    documents.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name || d.file_name} ({d.page_count || 1} pages)
                      </option>
                    ))
                  )}
                </select>
              )}

              <button
                onClick={handleRunExtraction}
                disabled={extracting || !selectedDocId || fields.length === 0}
                className="bg-gradient-to-r from-cyan-600 via-blue-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 disabled:opacity-50 text-white font-bold px-4 py-2.5 rounded-lg text-xs transition flex items-center justify-center gap-2 shadow-[0_0_15px_rgba(0,229,255,0.3)]"
              >
                {extracting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-white" />
                    <span>Extracting Structured Fields...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 text-cyan-300" />
                    <span>Run Structured Extraction</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="bg-red-500/10 border border-red-500/30 text-red-300 p-4 rounded-xl flex items-center gap-3 text-xs md:text-sm">
            <AlertCircle className="w-5 h-5 text-red-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Schema Template Selector Presets */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono uppercase text-slate-400 tracking-wider flex items-center gap-2">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              <span>Enterprise Schema Presets</span>
            </span>
            <span className="text-xs text-slate-500">Click a preset to quickly load standard fields</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(PRESET_TEMPLATES).map(([key, preset]) => {
              const isSelected = activePreset === key;
              return (
                <button
                  key={key}
                  onClick={() => handleSelectPreset(key)}
                  className={`p-3.5 rounded-xl border text-left transition-all flex flex-col justify-between gap-2 relative overflow-hidden ${
                    isSelected 
                      ? 'bg-cyan-950/40 border-cyan-500/60 shadow-[0_0_15px_rgba(0,229,255,0.15)] ring-1 ring-cyan-500/30' 
                      : 'bg-[#0b101d] border-slate-800 hover:border-slate-700 hover:bg-slate-900/50'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-base">{preset.icon}</span>
                      <span className="text-[10px] font-mono text-cyan-400/80 px-2 py-0.5 rounded bg-slate-900 border border-slate-800">
                        {preset.fields.length} fields
                      </span>
                    </div>
                    <div className="font-bold text-xs text-white">{preset.label}</div>
                    <div className="text-[11px] text-slate-400 mt-1 line-clamp-2 leading-relaxed">
                      {preset.description}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Main Workspace: 2-Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          
          {/* Left Column: Schema Definition Builder (5 Cols) */}
          <div className="lg:col-span-5 bg-[#0b101d] border border-slate-800 rounded-2xl p-5 space-y-4 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800/80">
              <div className="flex items-center gap-2">
                <FileCode2 className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-bold text-white uppercase tracking-wider">
                  Schema Fields ({fields.length})
                </span>
              </div>
              
              <button
                onClick={handleAddField}
                className="bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/40 text-cyan-300 text-xs px-2.5 py-1 rounded-lg transition flex items-center gap-1.5 font-semibold"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Field</span>
              </button>
            </div>

            {/* Field items list */}
            <div className="space-y-3 max-h-[550px] overflow-y-auto pr-1 custom-scrollbar">
              {fields.map((field, idx) => (
                <div 
                  key={idx} 
                  className="bg-slate-900/70 border border-slate-800 rounded-xl p-3 space-y-2 hover:border-slate-700 transition"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-mono text-slate-500 w-4">#{idx + 1}</span>
                    
                    {/* Field Name */}
                    <input
                      type="text"
                      value={field.name}
                      onChange={(e) => handleUpdateField(idx, 'name', e.target.value.toLowerCase().replace(/\s+/g, '_'))}
                      placeholder="field_name"
                      className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500"
                    />

                    {/* Data Type */}
                    <select
                      value={field.type}
                      onChange={(e) => handleUpdateField(idx, 'type', e.target.value as any)}
                      className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1 text-[11px] font-mono text-indigo-300 focus:outline-none focus:border-cyan-500"
                    >
                      <option value="string">string</option>
                      <option value="number">number</option>
                      <option value="boolean">boolean</option>
                      <option value="array">array</option>
                    </select>

                    {/* Delete Field */}
                    <button
                      onClick={() => handleRemoveField(idx)}
                      disabled={fields.length <= 1}
                      className="text-slate-500 hover:text-red-400 p-1 rounded disabled:opacity-30 transition"
                      title="Delete field"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  {/* Field Description */}
                  <textarea
                    rows={2}
                    value={field.description}
                    onChange={(e) => handleUpdateField(idx, 'description', e.target.value)}
                    placeholder="Provide natural language guidance for the extractor..."
                    className="w-full bg-slate-950 border border-slate-800/80 rounded-lg p-2 text-[11px] text-slate-300 focus:outline-none focus:border-cyan-500/80 leading-relaxed resize-none"
                  />
                </div>
              ))}
            </div>

            <div className="pt-3 border-t border-slate-800 flex items-center justify-between text-[11px] text-slate-400">
              <span>{fields.length} properties defined in JSON Schema</span>
              <button
                onClick={() => setFields([])}
                className="text-slate-500 hover:text-slate-300"
              >
                Clear all
              </button>
            </div>
          </div>

          {/* Right Column: Extracted Results View & Inspector (7 Cols) */}
          <div className="lg:col-span-7 bg-[#0b101d] border border-slate-800 rounded-2xl p-5 space-y-4 shadow-xl min-h-[580px] flex flex-col justify-between">
            <div>
              {/* Header with View Toggle & Export Actions */}
              <div className="flex items-center justify-between pb-3 border-b border-slate-800/80 flex-wrap gap-2">
                <div className="flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-cyan-400" />
                  <span className="text-xs font-bold text-white uppercase tracking-wider">
                    Extraction Results
                  </span>
                </div>

                {extractedResult && (
                  <div className="flex items-center gap-2">
                    {/* View mode toggle */}
                    <div className="bg-slate-900 border border-slate-800 rounded-lg p-0.5 flex items-center">
                      <button
                        onClick={() => setViewMode('table')}
                        className={`px-2 py-1 rounded text-xs flex items-center gap-1 font-semibold transition ${
                          viewMode === 'table' ? 'bg-cyan-500 text-slate-950' : 'text-slate-400 hover:text-white'
                        }`}
                      >
                        <Table className="w-3 h-3" />
                        <span>Table</span>
                      </button>
                      <button
                        onClick={() => setViewMode('json')}
                        className={`px-2 py-1 rounded text-xs flex items-center gap-1 font-semibold transition ${
                          viewMode === 'json' ? 'bg-cyan-500 text-slate-950' : 'text-slate-400 hover:text-white'
                        }`}
                      >
                        <Code className="w-3 h-3" />
                        <span>JSON</span>
                      </button>
                    </div>

                    {/* Copy JSON */}
                    <button
                      onClick={handleCopyJson}
                      className="bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 hover:text-white text-xs px-2.5 py-1 rounded-lg transition flex items-center gap-1"
                      title="Copy JSON"
                    >
                      {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                      <span>{copied ? "Copied" : "Copy"}</span>
                    </button>

                    {/* Export Actions */}
                    <button
                      onClick={handleDownloadJson}
                      className="bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 hover:text-white text-xs px-2.5 py-1 rounded-lg transition flex items-center gap-1"
                      title="Download JSON file"
                    >
                      <Download className="w-3.5 h-3.5 text-cyan-400" />
                      <span>JSON</span>
                    </button>

                    <button
                      onClick={handleExportCsv}
                      className="bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 hover:text-white text-xs px-2.5 py-1 rounded-lg transition flex items-center gap-1"
                      title="Download CSV table"
                    >
                      <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400" />
                      <span>CSV</span>
                    </button>
                  </div>
                )}
              </div>

              {/* Extraction Display Area */}
              <div className="mt-4">
                {extracting ? (
                  <div className="py-24 flex flex-col items-center justify-center text-center space-y-4">
                    <div className="relative">
                      <div className="w-16 h-16 rounded-full border-2 border-cyan-500/20 border-t-cyan-400 animate-spin" />
                      <Sparkles className="w-6 h-6 text-cyan-400 absolute inset-0 m-auto animate-pulse" />
                    </div>
                    <div className="space-y-1">
                      <h3 className="text-sm font-bold text-white">Extracting Grounded Entities &amp; Values</h3>
                      <p className="text-xs text-slate-400 max-w-sm">
                        Scanning document chunks, enforcing JSON Schema constraints, and assembling typed structures...
                      </p>
                    </div>
                  </div>
                ) : !extractedResult ? (
                  <div className="py-20 flex flex-col items-center justify-center text-center space-y-4">
                    <div className="w-14 h-14 rounded-2xl bg-cyan-950/40 border border-cyan-500/20 flex items-center justify-center text-cyan-400 shadow-[0_0_20px_rgba(0,229,255,0.1)]">
                      <TableProperties className="w-7 h-7" />
                    </div>
                    <div className="space-y-1">
                      <h3 className="text-sm font-bold text-white">No Extraction Generated Yet</h3>
                      <p className="text-xs text-slate-400 max-w-md leading-relaxed">
                        Select a document above, verify the schema fields, and click <strong className="text-cyan-300 font-medium">Run Structured Extraction</strong> to process the document text into deterministic JSON and table matrices.
                      </p>
                    </div>
                  </div>
                ) : viewMode === 'table' ? (
                  /* Table View */
                  <div className="border border-slate-800 rounded-xl overflow-hidden shadow-inner">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-[#0e1424] text-slate-400 font-mono uppercase text-[10px] tracking-wider border-b border-slate-800">
                        <tr>
                          <th className="py-3 px-4 w-1/4">Field</th>
                          <th className="py-3 px-3 w-16">Type</th>
                          <th className="py-3 px-4">Extracted Value</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/60 bg-slate-900/40">
                        {fields.map((f, i) => {
                          const val = extractedResult[f.name];
                          return (
                            <tr key={i} className="hover:bg-slate-900/80 transition">
                              <td className="py-3 px-4 align-top">
                                <div className="font-mono text-cyan-300 font-semibold">{f.name}</div>
                                <div className="text-[10px] text-slate-500 mt-0.5 line-clamp-1">{f.description}</div>
                              </td>
                              <td className="py-3 px-3 align-top">
                                <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-indigo-300">
                                  {f.type}
                                </span>
                              </td>
                              <td className="py-3 px-4 align-top text-slate-200">
                                {Array.isArray(val) ? (
                                  val.length === 0 ? (
                                    <span className="text-slate-600 italic">None identified</span>
                                  ) : (
                                    <div className="flex flex-wrap gap-1.5">
                                      {val.map((item, idx2) => (
                                        <span 
                                          key={idx2} 
                                          className="px-2 py-0.5 rounded-md bg-cyan-950/70 border border-cyan-500/30 text-cyan-200 text-[11px]"
                                        >
                                          {typeof item === 'object' ? JSON.stringify(item) : String(item)}
                                        </span>
                                      ))}
                                    </div>
                                  )
                                ) : typeof val === 'boolean' ? (
                                  <span className={`px-2 py-0.5 rounded font-mono text-[11px] font-bold ${val ? 'bg-emerald-950 border border-emerald-500/40 text-emerald-300' : 'bg-red-950 border border-red-500/40 text-red-300'}`}>
                                    {String(val)}
                                  </span>
                                ) : val !== undefined && val !== null && String(val).trim() !== '' ? (
                                  <span className="leading-relaxed whitespace-pre-wrap">{String(val)}</span>
                                ) : (
                                  <span className="text-slate-600 italic">Not found in document</span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  /* JSON Code View */
                  <div className="bg-[#050811] border border-slate-800 rounded-xl p-4 overflow-x-auto max-h-[500px]">
                    <pre className="font-mono text-xs text-cyan-300 leading-relaxed">
                      {JSON.stringify(extractedResult, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            </div>

            {/* Bottom Status Footer */}
            {extractedResult && (
              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-400">
                <span className="flex items-center gap-1.5 text-emerald-400 font-semibold">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Deterministic extraction successful</span>
                </span>
                <span className="font-mono text-[11px] text-slate-500">
                  {Object.keys(extractedResult).length} properties extracted
                </span>
              </div>
            )}
          </div>

        </div>

      </div>
    </div>
  );
}

