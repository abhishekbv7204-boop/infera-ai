'use client';

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getDocument } from "@/lib/api";
import { FileText, BrainCircuit, Activity, Network, AlertCircle } from "lucide-react";

export default function DocumentProcessingPage({ params }: { params: Promise<{ id: string }> }) {
  const router = useRouter();
  const unwrappedParams = React.use(params);
  const id = unwrappedParams.id;
  const [status, setStatus] = useState("UPLOADING");
  const [docName, setDocName] = useState("Loading...");
  
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const doc = await getDocument(id);
        setStatus(doc.status);
        setDocName(doc.name || "Unknown Document");
        
        if (doc.status === "READY") {
          router.push(`/documents/${id}`);
        }
      } catch (e) {
        console.error(e);
      }
    }, 1500);
    return () => clearInterval(interval);
  }, [id, router]);

  const order = ["UPLOADING", "UPLOADED", "PROCESSING", "EXTRACTING_TEXT", "EXTRACTING_ENTITIES", "GENERATING_EMBEDDINGS", "READY"];
  
  const getStepStatus = (stepKey: string) => {
    if (status === "FAILED") return "failed";
    const currentIndex = order.indexOf(status);
    const stepIndex = order.indexOf(stepKey);
    if (currentIndex > stepIndex) return "complete";
    if (currentIndex === stepIndex) return "active";
    return "pending";
  };

  const steps = [
    { name: "Upload", status: getStepStatus("UPLOADING") },
    { name: "Received", status: getStepStatus("UPLOADED") },
    { name: "Processing", status: getStepStatus("PROCESSING") },
    { name: "Text Ext", status: getStepStatus("EXTRACTING_TEXT") },
    { name: "Entity Ext", status: getStepStatus("EXTRACTING_ENTITIES") },
    { name: "Embeddings", status: getStepStatus("GENERATING_EMBEDDINGS") },
  ];

  return (
    <div className="flex-1 flex flex-col items-center p-12 overflow-y-auto bg-ai-bg relative z-0 min-h-screen">
      
      {/* Background Ambience */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-ai-primary/10 via-ai-bg to-ai-bg -z-10" />
      
      <header className="text-center mb-16 mt-8">
        <div className="text-micro text-ai-primary mb-2 flex items-center justify-center gap-2">
          {status === "FAILED" ? <AlertCircle className="w-3 h-3 text-red-500" /> : <Activity className="w-3 h-3" />}
          {status === "FAILED" ? <span className="text-red-500">PIPELINE FAILED</span> : "PIPELINE ACTIVE"}
        </div>
        <h1 className="text-3xl font-bold text-white tracking-tight">Synthesizing Document</h1>
      </header>

      {/* Progress Timeline */}
      <div className="w-full max-w-5xl mb-32 relative">
        <div className="absolute top-3 left-0 right-0 h-[2px] bg-ai-border -z-10"></div>
        
        {/* Progress Fill */}
        <div className="absolute top-3 left-0 h-[2px] bg-ai-primary shadow-[0_0_10px_rgba(0,229,255,0.8)] -z-10 transition-all duration-1000 w-[85%]"></div>

        <div className="flex justify-between relative z-10">
          {steps.map((step, idx) => (
            <div key={idx} className="flex flex-col items-center">
              <div className={`w-6 h-6 rounded-full border-4 border-ai-bg flex items-center justify-center mb-4 transition-all ${
                step.status === 'complete' ? 'bg-ai-primary shadow-[0_0_15px_rgba(0,229,255,0.5)]' :
                step.status === 'active' ? 'bg-ai-secondary animate-pulse ring-4 ring-ai-secondary/20 shadow-[0_0_20px_rgba(59,130,246,0.6)]' :
                step.status === 'failed' ? 'bg-red-500 shadow-[0_0_15px_rgba(239,68,68,0.5)]' : 'bg-ai-surface-3'
              }`}></div>
              <span className={`text-[11px] font-medium uppercase tracking-wider text-center ${step.status === 'active' ? 'text-white font-bold' : step.status === 'complete' ? 'text-ai-primary' : step.status === 'failed' ? 'text-red-500' : 'text-ai-muted'}`}>
                {step.name}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Visualizer Area */}
      <div className="w-full max-w-5xl h-[400px] relative flex items-center justify-between px-16">
        
        {/* Document Node */}
        <div className="flex flex-col items-center relative z-10">
          <div className="w-40 h-52 bg-ai-surface-1/80 border border-ai-border rounded-xl relative overflow-hidden backdrop-blur-md flex items-center justify-center mb-6 shadow-2xl">
            <div className="absolute inset-0 bg-gradient-to-br from-white/5 to-transparent"></div>
            <FileText className="w-16 h-16 text-ai-muted opacity-50" />
            
            {/* Scanning line effect */}
            <div className="absolute top-0 left-0 right-0 h-1 bg-ai-primary shadow-[0_0_15px_rgba(0,229,255,1)] opacity-70 animate-[scan_3s_ease-in-out_infinite]"></div>
          </div>
          <div className="text-lg font-medium text-white max-w-40 truncate text-center">{docName}</div>
          <div className="text-[10px] font-mono text-ai-muted mt-1 uppercase">Source Artifact</div>
        </div>

        {/* Connection Lines */}
        <div className="flex-1 h-40 relative mx-8">
          <div className="absolute top-1/2 -translate-y-1/2 left-0 right-0 flex flex-col gap-3">
            {[1,2,3,4,5].map(i => (
              <div key={i} className="h-px bg-gradient-to-r from-transparent via-ai-primary/40 to-transparent opacity-60 relative overflow-hidden">
                <div className={`absolute top-0 bottom-0 w-32 bg-gradient-to-r from-transparent via-white to-transparent opacity-90 animate-[moveRight_${1.5+i*0.3}s_linear_infinite]`}></div>
              </div>
            ))}
          </div>
        </div>

        {/* Core Unit */}
        <div className="flex flex-col items-center relative z-10">
          <div className="relative w-72 h-72 flex items-center justify-center">
            {/* Decorative Rings */}
            <div className="absolute inset-0 rounded-full border border-ai-secondary/30 animate-[spin_12s_linear_infinite]"></div>
            <div className="absolute inset-4 rounded-full border border-ai-primary/20 border-dashed animate-[spin_18s_linear_reverse_infinite]"></div>
            <div className="absolute inset-8 rounded-full border border-ai-success/10 animate-[spin_24s_linear_infinite]"></div>
            
            {/* Core Glow */}
            <div className="absolute inset-0 bg-ai-secondary/10 rounded-full blur-[40px]"></div>
            
            <div className="relative z-10 flex flex-col items-center bg-ai-surface-1/90 w-48 h-48 rounded-full border border-ai-border backdrop-blur-xl shadow-2xl justify-center">
              <div className="text-[10px] font-mono text-ai-secondary mb-2 tracking-widest uppercase">Node CV-99</div>
              <div className="w-12 h-12 mb-3 rounded-full bg-ai-secondary/20 border border-ai-secondary/50 flex items-center justify-center ai-glow">
                <BrainCircuit className="w-6 h-6 text-ai-secondary" />
              </div>
              <div className="text-sm font-bold text-white text-center leading-tight">Knowledge<br/>Synthesis</div>
              <div className="text-[10px] font-mono text-ai-primary mt-3 tracking-widest flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-ai-primary animate-pulse"></span> ACTIVE
              </div>
            </div>
          </div>
        </div>

      </div>

      <style jsx global>{`
        @keyframes moveRight {
          0% { left: -20%; }
          100% { left: 120%; }
        }
        @keyframes scan {
          0% { top: 0; opacity: 0; }
          10% { opacity: 0.8; }
          90% { opacity: 0.8; }
          100% { top: 100%; opacity: 0; }
        }
      `}</style>
    </div>
  );
}
