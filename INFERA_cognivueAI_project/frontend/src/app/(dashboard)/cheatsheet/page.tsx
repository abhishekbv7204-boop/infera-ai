'use client';

import React, { useState, useEffect } from "react";
import { 
  FileSpreadsheet, 
  Sparkles, 
  Printer, 
  Copy, 
  Check, 
  BookOpen, 
  FileText, 
  Calculator, 
  Layers, 
  BookA, 
  Zap, 
  ExternalLink,
  Download,
  AlertCircle,
  RefreshCw,
  Search
} from "lucide-react";
import { getDocuments, getExamCheatsheet } from "@/lib/api";

interface FormulaItem {
  name: string;
  formula: string;
  variables: string[];
  significance: string;
  page?: number;
}

interface ProtocolFrameItem {
  name: string;
  fields: string[];
  description: string;
  page?: number;
}

interface AcronymItem {
  acronym: string;
  full_form: string;
  definition: string;
}

interface CheatsheetData {
  document_id: string;
  document_name: string;
  page_count: number;
  title: string;
  executive_summary: string;
  formulas: FormulaItem[];
  protocol_frames: ProtocolFrameItem[];
  acronyms: AcronymItem[];
  golden_rules: string[];
  markdown_content: string;
}

export default function ExamCheatsheetPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [cheatsheet, setCheatsheet] = useState<CheatsheetData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copiedMd, setCopiedMd] = useState<boolean>(false);
  const [copiedFormula, setCopiedFormula] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>("");

  useEffect(() => {
    async function fetchDocs() {
      try {
        const docs = await getDocuments();
        setDocuments(docs || []);
        if (docs && docs.length > 0) {
          setSelectedDocId(docs[0].id);
        }
      } catch (err) {
        console.error("Failed to load documents", err);
      }
    }
    fetchDocs();
  }, []);

  const handleGenerate = async () => {
    if (!selectedDocId) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await getExamCheatsheet(selectedDocId);
      setCheatsheet(data);
    } catch (err: any) {
      console.error("Failed to generate cheatsheet", err);
      setError(err.message || "Failed to generate cheatsheet. Ensure the document has processed text chunks.");
    } finally {
      setIsLoading(false);
    }
  };

  const copyMarkdown = () => {
    if (!cheatsheet?.markdown_content) return;
    navigator.clipboard.writeText(cheatsheet.markdown_content);
    setCopiedMd(true);
    setTimeout(() => setCopiedMd(false), 2000);
  };

  const copySingleFormula = (formulaText: string, formulaName: string) => {
    navigator.clipboard.writeText(formulaText);
    setCopiedFormula(formulaName);
    setTimeout(() => setCopiedFormula(null), 2000);
  };

  const handlePrint = () => {
    window.print();
  };

  const filteredAcronyms = cheatsheet?.acronyms.filter(a => 
    a.acronym.toLowerCase().includes(searchTerm.toLowerCase()) ||
    a.full_form.toLowerCase().includes(searchTerm.toLowerCase()) ||
    a.definition.toLowerCase().includes(searchTerm.toLowerCase())
  ) || [];

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 space-y-8 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header Banner - hidden when printing */}
      <div className="print:hidden flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-cyan-500/20 pb-6">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 text-xs font-semibold mb-2">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>Academic Revision Engine</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white flex items-center gap-3">
            <FileSpreadsheet className="w-8 h-8 text-cyan-400" />
            One-Click Exam Revision Cheatsheet
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Synthesizes high-yield formulas, bit formats, acronyms, and exam axioms directly grounded in your syllabus notes.
          </p>
        </div>

        {cheatsheet && (
          <div className="flex items-center gap-3">
            <button
              onClick={copyMarkdown}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium bg-slate-800/80 hover:bg-slate-700/80 text-slate-200 border border-slate-700 transition-all shadow-sm"
            >
              {copiedMd ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4 text-slate-400" />}
              {copiedMd ? "Copied Markdown!" : "Copy Markdown"}
            </button>
            <button
              onClick={handlePrint}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 transition-all shadow-[0_0_15px_rgba(0,229,255,0.4)]"
            >
              <Printer className="w-4 h-4 text-slate-950" />
              Print / Save PDF
            </button>
          </div>
        )}
      </div>

      {/* Control Panel - hidden when printing */}
      <div className="print:hidden bg-slate-900/60 backdrop-blur-md border border-cyan-500/20 rounded-2xl p-5 shadow-xl">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-8">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-2">
              <FileText className="w-4 h-4 text-cyan-400" />
              Select Course Material / Document
            </label>
            <select
              value={selectedDocId}
              onChange={(e) => setSelectedDocId(e.target.value)}
              className="w-full bg-slate-950/80 border border-slate-700/80 focus:border-cyan-400 rounded-xl px-4 py-2.5 text-sm text-slate-200 outline-none transition-colors"
            >
              {documents.length === 0 ? (
                <option value="">No documents found. Upload notes first.</option>
              ) : (
                documents.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    {doc.name} ({doc.page_count || 1} pages)
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="md:col-span-4">
            <button
              onClick={handleGenerate}
              disabled={isLoading || !selectedDocId}
              className="w-full h-[42px] inline-flex items-center justify-center gap-2 px-5 rounded-xl font-bold text-sm bg-gradient-to-r from-cyan-500 via-blue-500 to-purple-600 hover:opacity-90 text-slate-950 transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-[0_0_20px_rgba(0,229,255,0.35)]"
            >
              {isLoading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin text-slate-950" />
                  Synthesizing Cheatsheet...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4 text-slate-950" />
                  Generate Exam Cheatsheet
                </>
              )}
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-4 p-3 rounded-xl bg-red-950/40 border border-red-500/30 text-red-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* Cheatsheet Render View */}
      {cheatsheet && (
        <div className="space-y-8 print:space-y-4 print:text-black">
          {/* Header Title Badge */}
          <div className="p-6 rounded-2xl bg-gradient-to-br from-slate-900/90 to-slate-950 border border-cyan-500/30 shadow-2xl relative overflow-hidden print:border-none print:p-0">
            <div className="absolute top-0 right-0 w-96 h-96 bg-cyan-500/5 rounded-full blur-3xl pointer-events-none" />
            
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <span className="text-xs uppercase font-extrabold tracking-widest text-cyan-400 print:text-blue-700">
                  Quick-Revision Blueprint
                </span>
                <h2 className="text-2xl font-bold text-white mt-1 print:text-black">
                  {cheatsheet.title}
                </h2>
                <p className="text-xs text-slate-400 mt-1 print:text-gray-600">
                  Target: <strong className="text-slate-200 print:text-black">{cheatsheet.document_name}</strong> • Pages Covered: {cheatsheet.page_count} • Generated by Infera 2.0
                </p>
              </div>

              <div className="flex items-center gap-2 text-xs text-slate-300 bg-slate-800/60 px-3 py-1.5 rounded-xl border border-slate-700/60 print:hidden">
                <BookOpen className="w-4 h-4 text-cyan-400" />
                <span>High-Yield Summary</span>
              </div>
            </div>

            {/* Executive Overview */}
            <div className="mt-4 pt-4 border-t border-slate-800/80 print:border-gray-300">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1 print:text-gray-700">
                Core Conceptual Framework
              </h3>
              <p className="text-sm text-slate-300 leading-relaxed print:text-black">
                {cheatsheet.executive_summary}
              </p>
            </div>
          </div>

          {/* Section 1: Mathematical Formulas & Principles */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white flex items-center gap-2 print:text-black">
                <Calculator className="w-5 h-5 text-cyan-400 print:text-blue-600" />
                Mathematical Formulas & Fundamental Laws
              </h3>
              <span className="text-xs text-slate-400 print:hidden">
                {cheatsheet.formulas?.length || 0} Critical Equations
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {cheatsheet.formulas?.map((f, idx) => (
                <div 
                  key={idx}
                  className="p-5 rounded-2xl bg-slate-900/60 border border-slate-800 hover:border-cyan-500/40 transition-all flex flex-col justify-between group print:bg-white print:border print:border-gray-300 print:p-3"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2 mb-2">
                      <h4 className="font-bold text-sm text-cyan-300 print:text-blue-800">
                        {f.name}
                      </h4>
                      {f.page && (
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-950/60 border border-cyan-800 text-cyan-400 font-medium print:bg-gray-100 print:border-gray-400 print:text-black">
                          Page {f.page}
                        </span>
                      )}
                    </div>

                    {/* Formula Display Box */}
                    <div className="p-3 rounded-xl bg-slate-950/90 border border-slate-800/90 font-mono text-cyan-300 text-sm font-semibold flex items-center justify-between my-2 print:bg-gray-100 print:text-black print:border-gray-300">
                      <code>{f.formula}</code>
                      <button
                        onClick={() => copySingleFormula(f.formula, f.name)}
                        className="p-1 hover:bg-slate-800 rounded transition-colors text-slate-400 hover:text-white print:hidden"
                        title="Copy formula"
                      >
                        {copiedFormula === f.name ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                      </button>
                    </div>

                    <p className="text-xs text-slate-400 mt-2 print:text-gray-700">
                      {f.significance}
                    </p>
                  </div>

                  {f.variables && f.variables.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-800/60 text-[11px] text-slate-400 space-y-1 print:border-gray-200 print:text-gray-600">
                      <span className="font-semibold text-slate-300 block print:text-gray-800">Variables:</span>
                      {f.variables.map((v, vIdx) => (
                        <div key={vIdx} className="flex items-center gap-1.5">
                          <span className="w-1 h-1 rounded-full bg-cyan-400" />
                          <span>{v}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Section 2: Protocol Frames & Architecture Layouts */}
          <div className="space-y-4">
            <h3 className="text-lg font-bold text-white flex items-center gap-2 print:text-black">
              <Layers className="w-5 h-5 text-purple-400 print:text-purple-700" />
              Protocol Frame Formats & Bit Field Structures
            </h3>

            <div className="space-y-4">
              {cheatsheet.protocol_frames?.map((pf, idx) => (
                <div 
                  key={idx}
                  className="p-5 rounded-2xl bg-slate-900/60 border border-slate-800 hover:border-purple-500/40 transition-all print:bg-white print:border print:border-gray-300 print:p-3"
                >
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="font-bold text-sm text-purple-300 print:text-purple-900">
                      {pf.name}
                    </h4>
                    {pf.page && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-purple-950/60 border border-purple-800 text-purple-300 font-medium print:bg-gray-100 print:border-gray-400 print:text-black">
                        Page {pf.page}
                      </span>
                    )}
                  </div>

                  {/* Visual Bit Frame Chain */}
                  <div className="overflow-x-auto pb-2 mb-3">
                    <div className="flex items-center gap-2 min-w-max">
                      {pf.fields?.map((field, fIdx) => (
                        <React.Fragment key={fIdx}>
                          <div className="px-3.5 py-2 rounded-xl bg-gradient-to-b from-purple-900/30 to-slate-900 border border-purple-500/30 text-purple-200 text-xs font-mono font-bold shadow-sm print:bg-gray-100 print:border-gray-400 print:text-black">
                            {field}
                          </div>
                          {fIdx < pf.fields.length - 1 && (
                            <span className="text-slate-600 font-bold">➔</span>
                          )}
                        </React.Fragment>
                      ))}
                    </div>
                  </div>

                  <p className="text-xs text-slate-400 print:text-gray-700">
                    {pf.description}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Section 3: Golden Exam Rules & Core Axioms */}
          <div className="space-y-4">
            <h3 className="text-lg font-bold text-white flex items-center gap-2 print:text-black">
              <Zap className="w-5 h-5 text-amber-400 print:text-amber-600" />
              Golden Exam Axioms & Direct Answer Triggers
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {cheatsheet.golden_rules?.map((rule, idx) => (
                <div 
                  key={idx}
                  className="p-4 rounded-xl bg-amber-950/15 border border-amber-500/20 text-slate-200 text-xs flex items-start gap-3 print:bg-white print:border print:border-gray-300 print:text-black"
                >
                  <span className="w-6 h-6 rounded-full bg-amber-500/20 text-amber-400 flex items-center justify-center font-bold text-xs flex-shrink-0 mt-0.5 print:bg-gray-200 print:text-black">
                    {idx + 1}
                  </span>
                  <p className="leading-relaxed font-medium">
                    {rule}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Section 4: Acronyms & Terminology Dictionary */}
          <div className="space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <h3 className="text-lg font-bold text-white flex items-center gap-2 print:text-black">
                <BookA className="w-5 h-5 text-emerald-400 print:text-emerald-700" />
                Acronyms & Technical Lexicon
              </h3>

              <div className="relative w-full sm:w-64 print:hidden">
                <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Filter acronyms..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs text-slate-200 placeholder-slate-500 outline-none focus:border-emerald-500 transition-colors"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {filteredAcronyms.map((ac, idx) => (
                <div 
                  key={idx}
                  className="p-3.5 rounded-xl bg-slate-900/50 border border-slate-800 hover:border-emerald-500/30 transition-all print:bg-white print:border print:border-gray-300 print:text-black"
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-mono font-bold text-xs px-2 py-0.5 rounded bg-emerald-950/80 border border-emerald-800 text-emerald-300 print:bg-gray-100 print:border-gray-400 print:text-black">
                      {ac.acronym}
                    </span>
                    <span className="text-xs font-semibold text-slate-200 truncate print:text-black">
                      {ac.full_form}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 leading-normal line-clamp-2 print:text-gray-700">
                    {ac.definition}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Initial Empty State */}
      {!cheatsheet && !isLoading && (
        <div className="p-12 text-center rounded-2xl bg-slate-900/40 border border-slate-800 max-w-2xl mx-auto space-y-4">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 shadow-[0_0_20px_rgba(0,229,255,0.2)]">
            <FileSpreadsheet className="w-8 h-8" />
          </div>
          <h3 className="text-lg font-bold text-white">No Cheatsheet Generated Yet</h3>
          <p className="text-sm text-slate-400 max-w-md mx-auto">
            Select a document from your course library above and click &quot;Generate Exam Cheatsheet&quot; to synthesize a high-yield revision sheet.
          </p>
        </div>
      )}
    </div>
  );
}

