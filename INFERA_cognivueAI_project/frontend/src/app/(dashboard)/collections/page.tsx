'use client';

import React, { useState, useEffect, useCallback } from "react";
import { GlassPanel } from "@/components/ui/GlassPanel";
import { 
  Folder, 
  Plus, 
  FileText, 
  LayoutGrid, 
  Trash2, 
  X, 
  Loader2, 
  CheckCircle2, 
  ArrowRight,
  Sparkles,
  ExternalLink,
  Layers
} from "lucide-react";
import Link from "next/link";
import { 
  getCollections, 
  createCollection, 
  deleteCollection, 
  getCollectionDetails,
  getDocuments,
  addDocumentToCollection,
  removeDocumentFromCollection
} from "@/lib/api";

interface CollectionItem {
  id: string;
  name: string;
  description?: string | null;
  documents_count: number;
  created_at: string;
}

export default function CollectionsPage() {
  const [collections, setCollections] = useState<CollectionItem[]>([]);
  const [allDocuments, setAllDocuments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  
  // Create Modal State
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newColName, setNewColName] = useState("");
  const [newColDesc, setNewColDesc] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  // Collection Details View Modal
  const [activeCollection, setActiveCollection] = useState<any | null>(null);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [selectedDocToAdd, setSelectedDocToAdd] = useState<string>("");
  const [addingDoc, setAddingDoc] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [cols, docs] = await Promise.all([
        getCollections(),
        getDocuments()
      ]);
      setCollections(Array.isArray(cols) ? cols : []);
      setAllDocuments(Array.isArray(docs) ? docs : []);
    } catch (err) {
      console.error("Error loading collections:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateCollection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newColName.trim() || creating) return;
    setCreating(true);
    setCreateError(null);
    try {
      await createCollection(newColName.trim(), newColDesc.trim() || undefined);
      setNewColName("");
      setNewColDesc("");
      setShowCreateModal(false);
      await loadData();
    } catch (err: any) {
      setCreateError(err.message || "Failed to create collection");
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteCollection = async (id: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    if (!confirm("Are you sure you want to delete this collection? Documents will remain intact.")) return;
    try {
      await deleteCollection(id);
      if (activeCollection?.id === id) setActiveCollection(null);
      await loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleOpenCollection = async (col: CollectionItem) => {
    setLoadingDetails(true);
    try {
      const details = await getCollectionDetails(col.id);
      setActiveCollection(details || col);
    } catch (err) {
      setActiveCollection(col);
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleAddDocToActive = async () => {
    if (!activeCollection || !selectedDocToAdd || addingDoc) return;
    setAddingDoc(true);
    try {
      await addDocumentToCollection(activeCollection.id, selectedDocToAdd);
      setSelectedDocToAdd("");
      const updatedDetails = await getCollectionDetails(activeCollection.id);
      setActiveCollection(updatedDetails);
      await loadData();
    } catch (err) {
      console.error(err);
    } finally {
      setAddingDoc(false);
    }
  };

  const handleRemoveDocFromActive = async (docId: string) => {
    if (!activeCollection) return;
    try {
      await removeDocumentFromCollection(activeCollection.id, docId);
      const updatedDetails = await getCollectionDetails(activeCollection.id);
      setActiveCollection(updatedDetails);
      await loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const CARD_THEMES = [
    { color: "text-cyan-400", bg: "bg-cyan-500/10", border: "border-cyan-500/30", glow: "group-hover:border-cyan-400" },
    { color: "text-blue-400", bg: "bg-blue-500/10", border: "border-blue-500/30", glow: "group-hover:border-blue-400" },
    { color: "text-purple-400", bg: "bg-purple-500/10", border: "border-purple-500/30", glow: "group-hover:border-purple-400" },
    { color: "text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/30", glow: "group-hover:border-emerald-400" }
  ];

  return (
    <div className="h-full flex flex-col gap-6">
      {/* Header */}
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="text-micro text-cyan-400 mb-1 flex items-center gap-2 font-mono tracking-widest font-semibold uppercase">
            <LayoutGrid className="w-3.5 h-3.5" /> KNOWLEDGE REPOSITORIES
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">Collections</h1>
        </div>
        <button 
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-2 bg-gradient-to-r from-cyan-400 to-blue-500 hover:from-cyan-300 hover:to-blue-400 text-slate-950 font-bold px-4 py-2.5 rounded-xl text-xs uppercase tracking-wider transition-all shadow-[0_0_20px_rgba(0,229,255,0.3)]"
        >
          <Plus className="w-4 h-4" />
          New Collection
        </button>
      </header>

      {/* Main Content */}
      {loading ? (
        <div className="flex flex-col items-center justify-center p-16 text-center h-[40vh]">
          <Loader2 className="w-8 h-8 text-cyan-400 animate-spin mb-4" />
          <h2 className="text-sm font-mono text-cyan-300">Loading collection folders...</h2>
        </div>
      ) : collections.length === 0 ? (
        <div className="flex flex-col items-center justify-center p-12 text-center h-[45vh] ai-panel rounded-2xl bg-[#0d1824]/60 backdrop-blur-[20px] border border-cyan-500/20">
          <Folder className="w-16 h-16 text-slate-600 mb-4" />
          <h2 className="text-xl font-bold text-white mb-2 font-sans">No collections yet</h2>
          <p className="text-sm text-slate-400 mb-6 max-w-md">
            Organize related research papers, contracts, technical specifications, and documents into unified knowledge folders.
          </p>
          <button 
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-2 bg-gradient-to-r from-cyan-400 to-blue-500 text-slate-950 px-5 py-2.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all shadow-[0_0_15px_rgba(0,229,255,0.3)]"
          >
            <Plus className="w-4 h-4" />
            Create Your First Collection
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {collections.map((collection, i) => {
            const theme = CARD_THEMES[i % CARD_THEMES.length];
            return (
              <GlassPanel 
                key={collection.id} 
                onClick={() => handleOpenCollection(collection)}
                className={`p-6 border-t-2 border-t-transparent ${theme.glow} transition-all group cursor-pointer relative overflow-hidden rounded-2xl bg-[#0d1824]/75 backdrop-blur-[20px] border border-cyan-500/20 shadow-xl flex flex-col`}
              >
                {/* Ambient glow */}
                <div className={`absolute -top-10 -right-10 w-32 h-32 rounded-full ${theme.bg} blur-3xl opacity-40 group-hover:opacity-80 transition-opacity pointer-events-none`} />
                
                <div className="flex items-center justify-between mb-5 relative z-10">
                  <div className={`w-12 h-12 rounded-xl ${theme.bg} ${theme.color} flex items-center justify-center border ${theme.border} shadow-inner`}>
                    <Folder className="w-5 h-5" />
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono bg-slate-900/80 px-3 py-1 rounded-full text-slate-300 border border-slate-700/60 font-semibold">
                      {collection.documents_count || 0} docs
                    </span>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteCollection(collection.id, e)}
                      className="p-1 text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                      title="Delete collection"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
                
                <h3 className="text-lg font-bold text-white mb-2 relative z-10 group-hover:text-cyan-300 transition-colors">
                  {collection.name}
                </h3>

                <p className="text-xs text-slate-400 line-clamp-2 mb-6 font-sans leading-relaxed">
                  {collection.description || "No description provided."}
                </p>
                
                <div className="flex items-center justify-between mt-auto pt-4 border-t border-slate-800/80 relative z-10 text-xs">
                  <span className="text-[11px] font-mono text-slate-500">
                    Created {new Date(collection.created_at).toLocaleDateString()}
                  </span>
                  <span className="text-cyan-400 font-semibold group-hover:translate-x-1 transition-transform flex items-center gap-1">
                    Manage Docs <ArrowRight className="w-3.5 h-3.5" />
                  </span>
                </div>
              </GlassPanel>
            );
          })}
        </div>
      )}

      {/* CREATE COLLECTION MODAL */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="w-full max-w-md bg-[#0b1120] border border-cyan-500/30 rounded-2xl p-6 shadow-2xl space-y-5 relative">
            <button 
              onClick={() => setShowCreateModal(false)}
              className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-lg bg-slate-800/50"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-cyan-500/20 border border-cyan-400/30 flex items-center justify-center text-cyan-300">
                <Folder className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-bold text-white font-sans">Create New Collection</h2>
                <p className="text-xs text-slate-400">Group your indexed documents together</p>
              </div>
            </div>

            {createError && (
              <div className="p-3 bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs rounded-xl font-medium">
                {createError}
              </div>
            )}

            <form onSubmit={handleCreateCollection} className="space-y-4">
              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-slate-300 mb-1.5 font-bold">
                  Collection Name
                </label>
                <input
                  type="text"
                  required
                  value={newColName}
                  onChange={(e) => setNewColName(e.target.value)}
                  placeholder="e.g. Q3 Financial Audits"
                  className="w-full bg-[#080d19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                />
              </div>

              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-slate-300 mb-1.5 font-bold">
                  Description (Optional)
                </label>
                <textarea
                  value={newColDesc}
                  onChange={(e) => setNewColDesc(e.target.value)}
                  placeholder="Brief context regarding the scope of this repository..."
                  rows={3}
                  className="w-full bg-[#080d19] border border-slate-700/80 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400 resize-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating || !newColName.trim()}
                  className="px-5 py-2 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-500 text-slate-950 font-bold text-xs uppercase tracking-wider shadow-lg shadow-cyan-500/20 disabled:opacity-50"
                >
                  {creating ? "Creating..." : "Create Collection"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* COLLECTION DETAILS & DOCUMENTS MODAL */}
      {activeCollection && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="w-full max-w-2xl bg-[#0b1120] border border-cyan-500/30 rounded-2xl p-6 shadow-2xl space-y-5 relative max-h-[85vh] flex flex-col">
            <button 
              onClick={() => setActiveCollection(null)}
              className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-lg bg-slate-800/50"
            >
              <X className="w-4 h-4" />
            </button>

            {/* Header */}
            <div className="flex items-start justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-cyan-500/20 border border-cyan-400/30 flex items-center justify-center text-cyan-300">
                  <Folder className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-white font-sans">{activeCollection.name}</h2>
                  <p className="text-xs text-slate-400">{activeCollection.description || "No description provided."}</p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => handleDeleteCollection(activeCollection.id)}
                className="text-xs text-rose-400 hover:text-rose-300 font-mono px-3 py-1 bg-rose-500/10 rounded-lg border border-rose-500/20"
              >
                Delete Collection
              </button>
            </div>

            {/* Add Document Picker */}
            <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-2">
              <div className="text-[11px] font-mono font-bold text-cyan-400 uppercase tracking-wider">
                Assign Existing Document to Collection
              </div>
              <div className="flex gap-2">
                <select
                  value={selectedDocToAdd}
                  onChange={(e) => setSelectedDocToAdd(e.target.value)}
                  className="flex-1 bg-[#080d19] border border-slate-700 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400 cursor-pointer font-sans"
                >
                  <option value="">Select a document to assign...</option>
                  {allDocuments.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.name} ({(doc.file_size / 1024).toFixed(1)} KB)
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={handleAddDocToActive}
                  disabled={!selectedDocToAdd || addingDoc}
                  className="px-4 py-2 bg-cyan-500/20 text-cyan-300 hover:bg-cyan-500/30 border border-cyan-400/40 rounded-xl text-xs font-bold transition-all disabled:opacity-50"
                >
                  {addingDoc ? "Adding..." : "Add Document"}
                </button>
              </div>
            </div>

            {/* Assigned Documents List */}
            <div className="flex-1 overflow-y-auto space-y-2.5 pr-1 custom-scrollbar">
              <div className="text-xs font-mono font-bold text-slate-400 uppercase tracking-wider">
                Assigned Documents ({activeCollection.documents?.length || 0})
              </div>

              {(!activeCollection.documents || activeCollection.documents.length === 0) ? (
                <div className="p-8 text-center text-xs font-mono text-slate-500 border border-dashed border-slate-800 rounded-xl">
                  No documents in this collection yet. Select a document above to add it.
                </div>
              ) : (
                activeCollection.documents.map((doc: any) => (
                  <div key={doc.id} className="p-3 bg-[#080d19] border border-cyan-500/15 rounded-xl flex items-center justify-between text-xs hover:border-cyan-500/30 transition-colors">
                    <div className="flex items-center gap-3 truncate max-w-[70%]">
                      <FileText className="w-4 h-4 text-cyan-400 shrink-0" />
                      <div className="truncate">
                        <div className="font-semibold text-white truncate">{doc.name}</div>
                        <div className="text-[10px] font-mono text-slate-400">
                          {(doc.file_size / 1024).toFixed(1)} KB · {doc.status}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <Link 
                        href={`/documents/${doc.id}`}
                        className="px-2.5 py-1 text-[11px] font-mono text-cyan-300 bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/30 rounded-lg flex items-center gap-1 transition-colors"
                      >
                        Inspect <ExternalLink className="w-3 h-3" />
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleRemoveDocFromActive(doc.id)}
                        className="p-1 text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                        title="Remove from collection"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="pt-3 border-t border-slate-800 text-right">
              <button 
                type="button" 
                onClick={() => setActiveCollection(null)} 
                className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
