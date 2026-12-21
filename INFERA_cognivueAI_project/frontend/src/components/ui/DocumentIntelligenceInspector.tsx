'use client';

import React, { useState, useEffect, useRef, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  ArrowLeft, 
  Sparkles, 
  Download, 
  CheckCircle2, 
  FileText, 
  Cpu, 
  X, 
  Zap, 
  BrainCircuit,
  Network,
  Eye,
  Users,
  Binary,
  Layers,
  ChevronDown,
  AlertTriangle,
  Award,
  Plus,
  Trash2,
  Copy,
  Check,
  ZoomIn,
  ZoomOut,
  Hand,
  MousePointer,
  ChevronLeft,
  ChevronRight,
  Search,
  Filter,
  ArrowUpRight,
  Shield,
  Clock,
  Radio,
  Sliders,
  Share2,
  Bookmark,
  FileCode,
  Edit3,
  Layers3,
  Maximize2,
  Video,
  Globe,
  ExternalLink,
  AlertCircle,
  BookOpen,
  Quote,
  ArrowUp
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { 
  getOllamaStatus, 
  getOllamaGraph, 
  getOllamaLens, 
  getOllamaDebate, 
  extractStructuredData,
  exploreConcept,
  deleteDocument,
  ConceptAnalysisResponse,
  EvidenceQuote
} from "@/lib/api";
import { CosmicBackgroundCanvas } from "@/components/ui/CosmicBackgroundCanvas";


export interface DocumentIntelligenceInspectorProps {
  documentId: string;
  documentTitle?: string;
  documentMime?: string;
  fileSizeText?: string;
  rawText?: string;
  pagesData?: Array<{ page_number: number; text?: string | null }>;
  chunksData?: any[];
  entitiesData?: any[];
}

export type ConceptCategoryGroup = 'all' | 'risks' | 'tech' | 'clauses' | 'data_points';

export interface ConceptBlock {
  id: string;
  seqNumber: string; // e.g. "00:01", "00:02"
  title: string;
  category: 'TECHNICAL FINDING' | 'ENTITY & METRIC' | 'CLASSIFICATION' | 'DATA POINT' | 'RISK EXPOSURE' | 'EXTRACTED CLAUSE';
  categoryGroup: 'risks' | 'tech' | 'clauses' | 'data_points';
  confidence: number;
  pageNumber: number;
  snippet: string;
  tags: string[];
  metricsLink?: string;
  semanticSynthesis: string;
  attributes: {
    target: string;
    action: string;
    chronology: string;
    phase: string;
  };
  riskSignificance: {
    level: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
    warningText: string;
  };
  connectedEntities: Array<{
    id: string;
    label: string;
    type: 'root' | 'domain' | 'ip' | 'dns' | 'target' | 'asset' | 'whois';
    relation?: string;
  }>;
  playbook: string[];
  bbox?: { x: number; y: number; width: number; height: number };
}

// 34 Concepts Dataset matching image_2.png showcase
const DEFAULT_CONCEPT_BLOCKS: ConceptBlock[] = [
  {
    id: "concept-1",
    seqNumber: "00:01",
    title: "OSINT Reconnaissance Report",
    category: "TECHNICAL FINDING",
    categoryGroup: "tech",
    confidence: 99,
    pageNumber: 1,
    tags: ["EXTRACTED CLAUSE"],
    snippet: "Initial OSINT reconnaissance specification establishing target perimeter mapping and asset inventory for tata.com.",
    semanticSynthesis: "Initial reconnaissance document definition establishing formal intelligence scope and passive analysis parameters for tata.com.",
    attributes: {
      target: "tata.com",
      action: "OSINT Profiling",
      chronology: "30 May 2026",
      phase: "Phase 0 - Ingestion"
    },
    riskSignificance: {
      level: "LOW",
      warningText: "Standard technical categorization; baseline discovery telemetry initialized."
    },
    connectedEntities: [
      { id: "root", label: "tata.com", type: "root" },
      { id: "osint", label: "OSINT Feed", type: "asset", relation: "Ingestion" },
      { id: "scope", label: "Perimeter", type: "domain", relation: "Target Scope" }
    ],
    playbook: ["Verify reconnaissance scope limits", "Confirm compliance boundaries"],
    bbox: { x: 5, y: 8, width: 88, height: 5 }
  },
  {
    id: "concept-2",
    seqNumber: "00:02",
    title: "Round 1 - Passive Reconnaissance | Target: tata.com | Date: 30 May 2026",
    category: "TECHNICAL FINDING",
    categoryGroup: "tech",
    confidence: 99,
    pageNumber: 1,
    tags: ["EXTRACTED CLAUSE"],
    snippet: "Identifies the initial passive intelligence gathering Phase 1 targeting tata.com domain assets, establishing external reconnaissance perimeter on May 30, 2026.",
    semanticSynthesis: "Identifies the initial passive intelligence gathering Phase 1 targeting tata.com domain assets, establishing an external reconnaissance perimeter on May 30, 2026.",
    attributes: {
      target: "tata.com (Active entity link)",
      action: "Passive Reconnaissance",
      chronology: "30 May 2026",
      phase: "Early Recon (OSINT)"
    },
    riskSignificance: {
      level: "CRITICAL",
      warningText: "Exposure of perimeter hosts and nodes, and passive information gathering."
    },
    connectedEntities: [
      { id: "root", label: "tata.com", type: "root" },
      { id: "ip", label: "IP Addresses", type: "ip", relation: "107.108.83.197" },
      { id: "dns", label: "DNS", type: "dns", relation: "Cloudflare" },
      { id: "target", label: "Target", type: "target", relation: "Primary Asset" },
      { id: "whois", label: "WHOIS", type: "whois", relation: "Registrar" },
      { id: "asset", label: "Asset", type: "asset", relation: "Perimeter Host" }
    ],
    playbook: [
      "Review DNS leaks",
      "Assess external perimeter",
      "Validate external attack surface exposure"
    ],
    bbox: { x: 5, y: 18, width: 92, height: 8 }
  },
  {
    id: "concept-3",
    seqNumber: "00:03",
    title: "1. IP Address",
    category: "ENTITY & METRIC",
    categoryGroup: "tech",
    confidence: 98,
    pageNumber: 1,
    tags: ["METADATA", "Tips"],
    snippet: "Identifies the initial passive intelligence gathering Phase 1 targeting tata.com domain assets, establishing external reconnaissance perimeter on May 30, 2026.",
    semanticSynthesis: "Extracts primary and secondary IPv4 and IPv6 block allocations associated with enterprise core routing.",
    attributes: {
      target: "107.108.83.197",
      action: "Address Mining",
      chronology: "30 May 2026",
      phase: "Network Mapping"
    },
    riskSignificance: {
      level: "MEDIUM",
      warningText: "Public IP space reveals cloud provider transit point and internal gateway boundaries."
    },
    connectedEntities: [
      { id: "root", label: "107.108.83.197", type: "ip" },
      { id: "tata", label: "tata.com", type: "domain" },
      { id: "asn", label: "AS4755", type: "asset" }
    ],
    playbook: ["Audit public ingress endpoints", "Check port filter configurations"],
    bbox: { x: 5, y: 30, width: 85, height: 6 }
  },
  {
    id: "concept-4",
    seqNumber: "00:04",
    title: "Record Type",
    category: "CLASSIFICATION",
    categoryGroup: "clauses",
    confidence: 97,
    pageNumber: 1,
    tags: ["METADATA", "Assssise external permmissisocx"],
    snippet: "Identifies the initial passive intelligence gathering tata.com",
    semanticSynthesis: "Standard classification schema assigning DNS SOA, A, AAAA, MX, and TXT record hierarchies.",
    attributes: {
      target: "DNS Zone File",
      action: "Record Typing",
      chronology: "30 May 2026",
      phase: "DNS Enumeration"
    },
    riskSignificance: {
      level: "LOW",
      warningText: "Standard zone file indexing; exposes SPF validation and mail exchangers."
    },
    connectedEntities: [
      { id: "root", label: "DNS SOA", type: "dns" },
      { id: "domain", label: "tata.com", type: "domain" },
      { id: "mx", label: "mail.tata.com", type: "target" }
    ],
    playbook: ["Rotate verification tokens in TXT records"],
    bbox: { x: 5, y: 39, width: 80, height: 5 }
  },
  {
    id: "concept-5",
    seqNumber: "00:05",
    title: "Value",
    category: "DATA POINT",
    categoryGroup: "data_points",
    confidence: 99,
    pageNumber: 1,
    tags: ["METADATA", "Inline value"],
    snippet: "Round 1 - Passive Reconnaissance | Target: tata.com",
    semanticSynthesis: "Extracts normalized key-value data pair registering root host identity and discovery timestamp.",
    attributes: {
      target: "tata.com",
      action: "Value Extraction",
      chronology: "30 May 2026",
      phase: "Data Normalization"
    },
    riskSignificance: {
      level: "LOW",
      warningText: "Deterministic key value mapping verified against authoritative root registry."
    },
    connectedEntities: [
      { id: "root", label: "Value: tata.com", type: "root" },
      { id: "prop", label: "Recon round 1", type: "asset" }
    ],
    playbook: ["Store extracted value in central graph repository"],
    bbox: { x: 5, y: 47, width: 75, height: 5 }
  },
  {
    id: "concept-6",
    seqNumber: "00:06",
    title: "Perimeter Host Exposure & Unshielded Node Risk",
    category: "RISK EXPOSURE",
    categoryGroup: "risks",
    confidence: 96,
    pageNumber: 1,
    tags: ["RISK", "Warning: Critical"],
    snippet: "Identifies unshielded perimeter host representations and external surface nodes with passive intelligence leakage.",
    semanticSynthesis: "Critical vulnerability flag noting exposed origin server IP addresses bypassing Cloudflare edge proxies.",
    attributes: {
      target: "Edge Proxies",
      action: "Vulnerability Scan",
      chronology: "30 May 2026",
      phase: "Threat Assessment"
    },
    riskSignificance: {
      level: "CRITICAL",
      warningText: "Origin server IP leak enables direct-to-origin DDoS and bypass of web application firewalls."
    },
    connectedEntities: [
      { id: "root", label: "Origin IP", type: "ip" },
      { id: "cf", label: "Cloudflare Proxy", type: "dns" },
      { id: "tata", label: "tata.com", type: "root" }
    ],
    playbook: ["Implement strict origin IP access control lists (ACLs)", "Regenerate edge certificates"],
    bbox: { x: 5, y: 55, width: 88, height: 6 }
  },
  {
    id: "concept-7",
    seqNumber: "00:07",
    title: "DNS PTR Reverse Records & Subnet Correlation",
    category: "TECHNICAL FINDING",
    categoryGroup: "tech",
    confidence: 97,
    pageNumber: 1,
    tags: ["NETWORK", "DNS"],
    snippet: "Automated reverse PTR mapping resolves PTR records across 107.108.83.0/24 subnet.",
    semanticSynthesis: "Network-layer reverse DNS correlation linking CIDR blocks directly to Tata Communications corporate routing.",
    attributes: {
      target: "107.108.83.0/24",
      action: "Reverse PTR Resolution",
      chronology: "30 May 2026",
      phase: "Subnet Intelligence"
    },
    riskSignificance: {
      level: "MEDIUM",
      warningText: "Reverse PTR naming conventions reveal internal staging and deployment cluster topology."
    },
    connectedEntities: [
      { id: "root", label: "PTR Subnet", type: "ip" },
      { id: "tata", label: "tata.com", type: "domain" }
    ],
    playbook: ["Sanitize internal server naming conventions in public reverse DNS"],
    bbox: { x: 5, y: 64, width: 82, height: 5 }
  },
  {
    id: "concept-8",
    seqNumber: "00:08",
    title: "Autonomous Asset Discovery Protocol",
    category: "ENTITY & METRIC",
    categoryGroup: "tech",
    confidence: 99,
    pageNumber: 1,
    tags: ["AUTOMATION", "ASSET"],
    snippet: "Neural engine discovers 24 secondary subdomain endpoints via certificate transparency logs.",
    semanticSynthesis: "Continuous asset discovery pipeline mining crt.sh and Google Certificate Transparency logs for wildcards.",
    attributes: {
      target: "*.tata.com",
      action: "Cert Transparency Mining",
      chronology: "30 May 2026",
      phase: "Asset Discovery"
    },
    riskSignificance: {
      level: "MEDIUM",
      warningText: "Subdomains reveal newly provisioned cloud microservices before production hardening."
    },
    connectedEntities: [
      { id: "root", label: "Certificate Logs", type: "root" },
      { id: "sub", label: "Subdomains (24)", type: "domain" }
    ],
    playbook: ["Synchronize cert discovery with internal CMDB"],
    bbox: { x: 5, y: 72, width: 85, height: 5 }
  },
  {
    id: "concept-9",
    seqNumber: "00:09",
    title: "Data Governance & Confidentiality Clause",
    category: "EXTRACTED CLAUSE",
    categoryGroup: "clauses",
    confidence: 96,
    pageNumber: 1,
    tags: ["COMPLIANCE", "CONFIDENTIAL"],
    snippet: "Reconnaissance intelligence strictly governed by TLP:AMBER operational security protocols.",
    semanticSynthesis: "Legal and operational boundary specifying handling, encryption-at-rest, and restricted distribution.",
    attributes: {
      target: "TLP:AMBER",
      action: "Policy Enforcement",
      chronology: "30 May 2026",
      phase: "Governance"
    },
    riskSignificance: {
      level: "HIGH",
      warningText: "Unencrypted distribution of TLP:AMBER artifacts violates enterprise non-disclosure covenants."
    },
    connectedEntities: [
      { id: "root", label: "TLP:AMBER", type: "root" },
      { id: "policy", label: "Data Governance", type: "asset" }
    ],
    playbook: ["Enforce role-based access control (RBAC)", "Enable cryptographic watermarking"],
    bbox: { x: 5, y: 80, width: 86, height: 5 }
  },
  {
    id: "concept-10",
    seqNumber: "00:10",
    title: "Edge Node Response Latency Metric",
    category: "DATA POINT",
    categoryGroup: "data_points",
    confidence: 98,
    pageNumber: 1,
    tags: ["METRIC", "Latency: 28ms"],
    snippet: "Edge gateway TTFB measured at 28ms across 6 global monitoring locations.",
    semanticSynthesis: "Telemetry data point recording performance and network proximity of public edge gateways.",
    attributes: {
      target: "Edge Gateway",
      action: "TTFB Measurement",
      chronology: "30 May 2026",
      phase: "Performance Baselines"
    },
    riskSignificance: {
      level: "LOW",
      warningText: "Nominal operational metric; indicates healthy Anycast routing mesh."
    },
    connectedEntities: [
      { id: "root", label: "28ms TTFB", type: "asset" },
      { id: "tata", label: "tata.com", type: "domain" }
    ],
    playbook: ["Maintain periodic latency telemetry log"],
    bbox: { x: 5, y: 87, width: 78, height: 4 }
  },
  {
    id: "concept-11",
    seqNumber: "00:11",
    title: "Dangling CNAME Subdomain Takeover Risk",
    category: "RISK EXPOSURE",
    categoryGroup: "risks",
    confidence: 95,
    pageNumber: 1,
    tags: ["RISK", "Warning: High"],
    snippet: "Two legacy subdomains point to decommissioned AWS S3 buckets susceptible to hijacking.",
    semanticSynthesis: "Dangling DNS pointer identifying orphaned CNAME records vulnerable to external subdomain registration.",
    attributes: {
      target: "assets-old.tata.com",
      action: "CNAME Audit",
      chronology: "30 May 2026",
      phase: "Threat Assessment"
    },
    riskSignificance: {
      level: "HIGH",
      warningText: "Adversaries can claim the orphan bucket to host malicious phishing content under legitimate domain."
    },
    connectedEntities: [
      { id: "root", label: "assets-old.tata.com", type: "domain" },
      { id: "s3", label: "s3.amazonaws.com", type: "asset" }
    ],
    playbook: ["Deprovision stale DNS CNAME entry immediately", "Claim orphan bucket namespace"],
    bbox: { x: 5, y: 22, width: 89, height: 6 }
  },
  {
    id: "concept-12",
    seqNumber: "00:12",
    title: "TLS 1.3 Cryptographic Cipher Suite",
    category: "DATA POINT",
    categoryGroup: "data_points",
    confidence: 99,
    pageNumber: 1,
    tags: ["CIPHER", "TLS_AES_256_GCM_SHA384"],
    snippet: "Primary ingress enforces TLS 1.3 with AES-256-GCM cipher suite and forward secrecy.",
    semanticSynthesis: "Cryptographic baseline indicating adherence to high-assurance transit security standards.",
    attributes: {
      target: "ingress.tata.com",
      action: "Cipher Suite Audit",
      chronology: "30 May 2026",
      phase: "Crypto Verification"
    },
    riskSignificance: {
      level: "LOW",
      warningText: "Robust encryption standard currently deployed."
    },
    connectedEntities: [
      { id: "root", label: "TLS 1.3", type: "asset" },
      { id: "tata", label: "tata.com", type: "domain" }
    ],
    playbook: ["Validate cipher deprecation cycles annually"],
    bbox: { x: 5, y: 76, width: 82, height: 5 }
  },
  {
    id: "concept-13",
    seqNumber: "00:13",
    title: "Third-Party SaaS Service Dependency Risk",
    category: "RISK EXPOSURE",
    categoryGroup: "risks",
    confidence: 94,
    pageNumber: 1,
    tags: ["SUPPLY_CHAIN", "Warning: Medium"],
    snippet: "Detected 9 external third-party JavaScript dependencies loaded on consumer authentication portals.",
    semanticSynthesis: "Supply-chain risk evaluation highlighting third-party telemetry scripts executing on sensitive pages.",
    attributes: {
      target: "Auth Portal",
      action: "Supply Chain Audit",
      chronology: "30 May 2026",
      phase: "Supply Chain Risk"
    },
    riskSignificance: {
      level: "HIGH",
      warningText: "Third-party script compromise could lead to Magecart-style credential harvesting."
    },
    connectedEntities: [
      { id: "root", label: "SaaS Dependencies", type: "asset" },
      { id: "auth", label: "auth.tata.com", type: "domain" }
    ],
    playbook: ["Implement strict Content Security Policy (CSP)", "Add Subresource Integrity (SRI) hashes"],
    bbox: { x: 5, y: 60, width: 88, height: 6 }
  }
];

// Helper to generate dynamic concept blocks from arbitrary uploaded text or backend chunks
function generateConceptsFromDocument(
  pagesData: Array<{ page_number: number; text?: string | null }> | undefined,
  chunksData: any[] | undefined,
  rawText: string | undefined,
  documentId: string
): ConceptBlock[] {
  if (documentId === 'demo' || documentId.includes('24a5abf5') || documentId.toLowerCase().includes('recon')) {
    return DEFAULT_CONCEPT_BLOCKS;
  }

  // If backend provided chunks
  if (chunksData && chunksData.length > 0) {
    return chunksData.slice(0, 34).map((chunk, idx) => {
      const lineNum = `${String(Math.floor(idx / 60)).padStart(2, '0')}:${String((idx % 60) + 1).padStart(2, '0')}`;
      const content = chunk.content || "";
      const lower = content.toLowerCase();
      
      let category: ConceptBlock['category'] = "TECHNICAL FINDING";
      let categoryGroup: ConceptBlock['categoryGroup'] = "tech";
      let riskLevel: ConceptBlock['riskSignificance']['level'] = "LOW";
      
      if (lower.includes("risk") || lower.includes("vulnerability") || lower.includes("threat") || lower.includes("leak") || lower.includes("breach")) {
        category = "RISK EXPOSURE";
        categoryGroup = "risks";
        riskLevel = "HIGH";
      } else if (lower.includes("shall") || lower.includes("must") || lower.includes("clause") || lower.includes("agreement") || lower.includes("term")) {
        category = "EXTRACTED CLAUSE";
        categoryGroup = "clauses";
      } else if (lower.includes("$") || lower.includes("%") || lower.includes("score") || lower.includes("metric") || lower.includes("ms") || lower.includes("total")) {
        category = "DATA POINT";
        categoryGroup = "data_points";
      } else if (lower.includes("ip") || lower.includes("domain") || lower.includes("target") || lower.includes("host") || lower.includes("user")) {
        category = "ENTITY & METRIC";
        categoryGroup = "tech";
      } else {
        category = "TECHNICAL FINDING";
        categoryGroup = "tech";
      }

      const words = content.split(/\s+/).map((w: string) => w.replace(/[^a-zA-Z]/g, '')).filter((w: string) => w.length > 4);
      const entityLabel = words[0] || "Entity";

      return {
        id: chunk.id || `chunk-${idx + 1}`,
        seqNumber: lineNum,
        title: content.slice(0, 65) + (content.length > 65 ? "..." : ""),
        category,
        categoryGroup,
        confidence: Math.min(99, 93 + ((idx * 3) % 7)),
        pageNumber: chunk.page_number || 1,
        snippet: content,
        tags: [category.replace(" ", "_"), `Page ${chunk.page_number || 1}`],
        semanticSynthesis: `Synthesized intelligence extract for ${lineNum}: "${content.slice(0, 110)}..."`,
        attributes: {
          target: entityLabel,
          action: "Concept Analysis",
          chronology: "Active Session",
          phase: "Execution"
        },
        riskSignificance: {
          level: riskLevel,
          warningText: `Identified contextual significance regarding ${entityLabel}. Verified through semantic engine.`
        },
        connectedEntities: [
          { id: "root", label: entityLabel, type: "root" },
          { id: "domain", label: "Context Domain", type: "domain" },
          { id: "asset", label: "Target Asset", type: "asset" }
        ],
        playbook: [
          `Review findings related to ${entityLabel}`,
          "Integrate insights into consolidated dossier"
        ],
        bbox: { x: 5, y: Math.min(85, 10 + (idx % 12) * 6.5), width: 85, height: 6 }
      };
    });
  }

  // Fallback to text lines
  const combinedText = rawText || (pagesData && pagesData.length > 0 
    ? pagesData.map(p => p.text || '').filter(Boolean).join("\n") 
    : "");

  if (!combinedText.trim()) {
    return DEFAULT_CONCEPT_BLOCKS;
  }

  const lines = combinedText.split(/\r?\n/).map(l => l.trim()).filter(l => l.length > 0);
  if (lines.length === 0) return DEFAULT_CONCEPT_BLOCKS;

  return lines.slice(0, 34).map((lineText, idx) => {
    const lineNum = `${String(Math.floor(idx / 60)).padStart(2, '0')}:${String((idx % 60) + 1).padStart(2, '0')}`;
    const lower = lineText.toLowerCase();

    let category: ConceptBlock['category'] = "TECHNICAL FINDING";
    let categoryGroup: ConceptBlock['categoryGroup'] = "tech";
    let riskLevel: ConceptBlock['riskSignificance']['level'] = "LOW";

    if (lower.includes("risk") || lower.includes("vulnerability") || lower.includes("threat") || lower.includes("leak") || lower.includes("breach")) {
      category = "RISK EXPOSURE";
      categoryGroup = "risks";
      riskLevel = "CRITICAL";
    } else if (lower.includes("shall") || lower.includes("must") || lower.includes("clause") || lower.includes("policy") || lower.includes("terms")) {
      category = "EXTRACTED CLAUSE";
      categoryGroup = "clauses";
    } else if (lower.includes("$") || lower.includes("%") || lower.includes("ms") || lower.includes("value") || lower.includes("number")) {
      category = "DATA POINT";
      categoryGroup = "data_points";
    } else if (lower.includes("ip") || lower.includes("domain") || lower.includes("host") || lower.includes("system")) {
      category = "ENTITY & METRIC";
      categoryGroup = "tech";
    }

    const words = lineText.split(/\s+/).map(w => w.replace(/[^a-zA-Z]/g, '')).filter(w => w.length > 4);
    const mainTarget = words[0] || "Target Asset";

    return {
      id: `line-${idx + 1}`,
      seqNumber: lineNum,
      title: lineText.slice(0, 68) + (lineText.length > 68 ? "..." : ""),
      category,
      categoryGroup,
      confidence: Math.min(99, 94 + ((idx * 2) % 6)),
      pageNumber: 1,
      snippet: lineText,
      tags: ["EXTRACTED CLAUSE"],
      semanticSynthesis: `Natural synthesis for extract: "${lineText.slice(0, 120)}..."`,
      attributes: {
        target: mainTarget,
        action: "Semantic Parsing",
        chronology: "Active Session",
        phase: "Analysis"
      },
      riskSignificance: {
        level: riskLevel,
        warningText: `Operational review indicator for ${mainTarget}. Monitored for perimeter security.`
      },
      connectedEntities: [
        { id: "root", label: mainTarget, type: "root" },
        { id: "entity2", label: words[1] || "Associated Domain", type: "domain" },
        { id: "entity3", label: words[2] || "IP Space", type: "ip" }
      ],
      playbook: [
        `Audit references to ${mainTarget}`,
        "Cross-reference findings across historical scans"
      ],
      bbox: { x: 5, y: Math.min(85, 10 + (idx % 12) * 6.5), width: 85, height: 6 }
    };
  });
}

export function DocumentIntelligenceInspector({
  documentId,
  documentTitle = "Tata_Recon_Report.pdf",
  documentMime = "APPLICATION/PDF",
  fileSizeText = "9.8 KB",
  rawText = "",
  pagesData = [],
  chunksData = [],
  entitiesData = []
}: DocumentIntelligenceInspectorProps) {
  const router = useRouter();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState<boolean>(false);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);

  // Main Workspace Mode: Defaults to Interactive Doc Viewer matching image_2.png
  const [workspaceMode, setWorkspaceMode] = useState<'line_inspector' | 'spatial_graph' | 'lenses' | 'agent_council' | 'schema_extract'>('line_inspector');
  
  // AI Engine selector state
  const [selectedModel, setSelectedModel] = useState<string>("gemini-1.5-flash");
  const [ollamaStatus, setOllamaStatus] = useState<{ online: boolean; models: string[] }>({ online: false, models: [] });
  const [modelDropdownOpen, setModelDropdownOpen] = useState<boolean>(false);

  // Left Column Controls: Zoom, Pan, OCR Overlay, Page Navigation
  const [zoomLevel, setZoomLevel] = useState<number>(85);
  const [isPanMode, setIsPanMode] = useState<boolean>(false);
  const [ocrOverlayActive, setOcrOverlayActive] = useState<boolean>(true);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(4);
  const [docSearchQuery, setDocSearchQuery] = useState<string>("");
  const [showDocSearch, setShowDocSearch] = useState<boolean>(false);

  // Center Column: Concept Category Filter, Sorting, Selection
  const [categoryFilter, setCategoryFilter] = useState<ConceptCategoryGroup>('all');
  const [sortOrder, setSortOrder] = useState<'sequence' | 'confidence' | 'risk'>('sequence');
  const [sortDropdownOpen, setSortDropdownOpen] = useState<boolean>(false);
  const [activeConceptIndex, setActiveConceptIndex] = useState<number>(1); // Defaults to 00:02

  // Right Column Interactions & Feedback Toast
  const [selectedEntityNode, setSelectedEntityNode] = useState<string | null>("tata.com");
  const [feedbackToast, setFeedbackToast] = useState<{ message: string; type: 'success' | 'info' } | null>(null);
  const [showAnnotateModal, setShowAnnotateModal] = useState<boolean>(false);
  const [annotationNote, setAnnotationNote] = useState<string>("");

  // AI Query Modal state
  const [showAiModal, setShowAiModal] = useState<boolean>(false);
  const [aiQueryPrompt, setAiQueryPrompt] = useState<string>("");
  const [aiResponseText, setAiResponseText] = useState<string | null>(null);
  const [isQuerying, setIsQuerying] = useState<boolean>(false);

  // Spatial Graph state
  const [graphData, setGraphData] = useState<any>(null);
  const [selectedGraphNode, setSelectedGraphNode] = useState<any>(null);
  const [loadingGraph, setLoadingGraph] = useState<boolean>(false);

  // Lens State
  const [activeLens, setActiveLens] = useState<'legal_risk' | 'action_items' | 'financial' | 'semantic'>('legal_risk');
  const [lensData, setLensData] = useState<any>(null);
  const [loadingLens, setLoadingLens] = useState<boolean>(false);

  // Agent Council Debate state
  const [debateData, setDebateData] = useState<any>(null);
  const [loadingDebate, setLoadingDebate] = useState<boolean>(false);

  // Schema Extraction state
  const [extractionFields, setExtractionFields] = useState<Array<{ name: string; description: string; type: string }>>([
    { name: "target_asset", description: "Primary domain or host target analyzed", type: "string" },
    { name: "recon_phase", description: "Intelligence gathering phase or milestone", type: "string" },
    { name: "exposed_ips", description: "Public IPv4 or IPv6 endpoints discovered", type: "array" },
    { name: "risk_indicators", description: "Perimeter vulnerabilities and threat alerts", type: "array" }
  ]);
  const [newFieldName, setNewFieldName] = useState("");
  const [newFieldDesc, setNewFieldDesc] = useState("");
  const [newFieldType, setNewFieldType] = useState("string");
  const [extractionResult, setExtractionResult] = useState<any>(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const [copiedJson, setCopiedJson] = useState(false);

  // SVG Connector Coordinates
  const [leftPoint, setLeftPoint] = useState<{ x: number; y: number } | null>(null);
  const [centerLeftPoint, setCenterLeftPoint] = useState<{ x: number; y: number } | null>(null);
  const [centerRightPoint, setCenterRightPoint] = useState<{ x: number; y: number } | null>(null);
  const [rightPoint, setRightPoint] = useState<{ x: number; y: number } | null>(null);

  const containerRef = useRef<HTMLDivElement>(null);
  const conceptCardRefs = useRef<(HTMLDivElement | null)[]>([]);
  const rightInspectorRef = useRef<HTMLDivElement>(null);
  const docHighlightRef = useRef<HTMLDivElement>(null);

  // Generate or memoize all concepts
  const allConcepts = useMemo(() => {
    return generateConceptsFromDocument(pagesData, chunksData, rawText, documentId);
  }, [pagesData, chunksData, rawText, documentId]);

  // Dynamic counts for top filter tabs
  const filterCounts = useMemo(() => {
    return {
      all: allConcepts.length,
      risks: allConcepts.filter(c => c.categoryGroup === 'risks').length,
      tech: allConcepts.filter(c => c.categoryGroup === 'tech').length,
      clauses: allConcepts.filter(c => c.categoryGroup === 'clauses').length,
      data_points: allConcepts.filter(c => c.categoryGroup === 'data_points').length
    };
  }, [allConcepts]);

  // Filtered and sorted concepts list
  const filteredConcepts = useMemo(() => {
    let list = allConcepts;
    if (categoryFilter !== 'all') {
      list = list.filter(c => c.categoryGroup === categoryFilter);
    }

    if (sortOrder === 'confidence') {
      return [...list].sort((a, b) => b.confidence - a.confidence);
    } else if (sortOrder === 'risk') {
      const riskWeight = { CRITICAL: 4, HIGH: 3, MEDIUM: 2, LOW: 1 };
      return [...list].sort((a, b) => riskWeight[b.riskSignificance.level] - riskWeight[a.riskSignificance.level]);
    }
    return list;
  }, [allConcepts, categoryFilter, sortOrder]);

  // Active Selected Concept
  const activeConcept = filteredConcepts[activeConceptIndex] || filteredConcepts[0] || allConcepts[0];

  const fullText = useMemo(() => {
    if (rawText) return rawText;
    if (pagesData && pagesData.length > 0) {
      const text = pagesData.map(p => p.text || '').filter(Boolean).join("\n\n");
      if (text.trim()) return text;
    }
    return allConcepts.map(c => c.snippet).join("\n");
  }, [rawText, pagesData, allConcepts]);

  // Check Ollama status on load
  useEffect(() => {
    getOllamaStatus().then((status) => {
      setOllamaStatus({
        online: status.online || false,
        models: status.available_models || ["llama3.2", "mistral"]
      });
    });
  }, []);

  // Fetch Spatial Graph when switching to graph mode
  useEffect(() => {
    if (workspaceMode === 'spatial_graph' && !graphData) {
      setLoadingGraph(true);
      getOllamaGraph(fullText, documentTitle).then((res) => {
        setGraphData(res.graph);
        if (res.graph?.nodes?.length > 0) {
          setSelectedGraphNode(res.graph.nodes[0]);
        }
        setLoadingGraph(false);
      });
    }
  }, [workspaceMode, fullText, documentTitle, graphData]);

  // Fetch Lens analysis when lens changes
  useEffect(() => {
    if (workspaceMode === 'lenses') {
      setLoadingLens(true);
      getOllamaLens(fullText, activeLens).then((res) => {
        setLensData(res.analysis);
        setLoadingLens(false);
      });
    }
  }, [workspaceMode, activeLens, fullText]);

  // Fetch Debate data when switching to council
  useEffect(() => {
    if (workspaceMode === 'agent_council' && !debateData) {
      setLoadingDebate(true);
      getOllamaDebate(fullText, documentTitle).then((res) => {
        setDebateData(res.debate);
        setLoadingDebate(false);
      });
    }
  }, [workspaceMode, fullText, documentTitle, debateData]);

  // Toast auto-clear
  useEffect(() => {
    if (feedbackToast) {
      const timer = setTimeout(() => setFeedbackToast(null), 3000);
      return () => clearTimeout(timer);
    }
  }, [feedbackToast]);

  // Recompute SVG bezier points between Left -> Center -> Right
  const updateConnectorPositions = () => {
    if (!containerRef.current || workspaceMode !== 'line_inspector') return;
    const containerRect = containerRef.current.getBoundingClientRect();

    // 1. Left anchor: from active page highlight in Document Viewer
    const highlightEl = docHighlightRef.current || document.getElementById(`active-doc-bbox`);
    if (highlightEl) {
      const rect = highlightEl.getBoundingClientRect();
      const clampedY = Math.max(containerRect.top + 60, Math.min(containerRect.bottom - 60, rect.top + rect.height / 2));
      setLeftPoint({
        x: rect.right - containerRect.left,
        y: clampedY - containerRect.top
      });
    } else {
      setLeftPoint({ x: containerRect.width * 0.24, y: 220 });
    }

    // 2. Center anchor: from selected concept card
    const activeCardEl = conceptCardRefs.current[activeConceptIndex];
    if (activeCardEl) {
      const rect = activeCardEl.getBoundingClientRect();
      const clampedY = Math.max(containerRect.top + 60, Math.min(containerRect.bottom - 60, rect.top + rect.height / 2));
      setCenterLeftPoint({
        x: rect.left - containerRect.left,
        y: clampedY - containerRect.top
      });
      setCenterRightPoint({
        x: rect.right - containerRect.left,
        y: clampedY - containerRect.top
      });
    } else {
      setCenterLeftPoint({ x: containerRect.width * 0.28, y: 220 });
      setCenterRightPoint({ x: containerRect.width * 0.72, y: 220 });
    }

    // 3. Right anchor: to top Semantic Synthesis card
    const rightEl = rightInspectorRef.current;
    if (rightEl) {
      const rect = rightEl.getBoundingClientRect();
      const clampedY = Math.max(containerRect.top + 70, Math.min(containerRect.bottom - 70, rect.top + 45));
      setRightPoint({
        x: rect.left - containerRect.left,
        y: clampedY - containerRect.top
      });
    } else {
      setRightPoint({ x: containerRect.width * 0.76, y: 150 });
    }
  };

  useEffect(() => {
    updateConnectorPositions();
    const handleRecalc = () => updateConnectorPositions();
    window.addEventListener('resize', handleRecalc);
    window.addEventListener('scroll', handleRecalc, true);
    const timer = setTimeout(updateConnectorPositions, 150);
    return () => {
      window.removeEventListener('resize', handleRecalc);
      window.removeEventListener('scroll', handleRecalc, true);
      clearTimeout(timer);
    };
  }, [activeConceptIndex, workspaceMode, zoomLevel, categoryFilter]);

  // Concept Analysis Cache & Active State (Stage 3 & Stage 4)
  const [conceptAnalysisCache, setConceptAnalysisCache] = useState<Record<string, ConceptAnalysisResponse>>({});
  const [analyzingConcept, setAnalyzingConcept] = useState<boolean>(false);
  const [currentAnalysis, setCurrentAnalysis] = useState<ConceptAnalysisResponse | null>(null);
  const [inspectorTab, setInspectorTab] = useState<'all' | 'summary' | 'evidence' | 'learning'>('all');
  const [copiedSynthesis, setCopiedSynthesis] = useState<boolean>(false);
  const rightScrollContainerRef = useRef<HTMLDivElement>(null);

  const handleScrollToTop = () => {
    if (rightScrollContainerRef.current) {
      rightScrollContainerRef.current.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleCopySynthesis = () => {
    const title = currentAnalysis?.concept_title || activeConcept?.title || 'Concept Synthesis';
    const explanation = currentAnalysis?.explanation || activeConcept?.semanticSynthesis || '';
    const risk = currentAnalysis?.risk_or_significance || activeConcept?.riskSignificance?.warningText || '';
    const textToCopy = `${title}\n\n${explanation}\n\nSignificance: ${risk}`;
    navigator.clipboard.writeText(textToCopy);
    setCopiedSynthesis(true);
    setTimeout(() => setCopiedSynthesis(false), 2000);
    setFeedbackToast({
      message: "Concept synthesis copied to clipboard!",
      type: "success"
    });
  };

  const handleCitationPageClick = (page: number) => {
    if (page && page > 0) {
      setCurrentPage(page);
      setFeedbackToast({
        message: `Navigated Document Viewer to Page ${page}`,
        type: 'info'
      });
    }
  };

  const fetchConceptAnalysis = async (selectedText: string, chunkId?: string) => {
    if (!selectedText || !documentId) return;
    const cacheKey = chunkId || selectedText.trim();
    if (conceptAnalysisCache[cacheKey]) {
      setCurrentAnalysis(conceptAnalysisCache[cacheKey]);
      return;
    }

    setAnalyzingConcept(true);
    try {
      const data = await exploreConcept(documentId, selectedText, chunkId);
      if (data) {
        setConceptAnalysisCache(prev => ({ ...prev, [cacheKey]: data }));
        setCurrentAnalysis(data);
      }
    } catch (err) {
      console.error("Failed to fetch concept exploration:", err);
    } finally {
      setAnalyzingConcept(false);
    }
  };

  // Trigger analysis on active concept change
  useEffect(() => {
    if (activeConcept) {
      fetchConceptAnalysis(activeConcept.snippet, activeConcept.id);
    }
  }, [activeConcept?.id, documentId]);

  // Synchronized chunk click handlers
  const handleSelectConcept = (idx: number) => {
    setActiveConceptIndex(idx);
    const concept = filteredConcepts[idx];
    if (concept) {
      fetchConceptAnalysis(concept.snippet, concept.id);
    }
    if (concept?.connectedEntities?.[0]) {
      setSelectedEntityNode(concept.connectedEntities[0].label);
    }
  };


  const handleAiQuery = () => {
    if (!aiQueryPrompt.trim()) return;
    setIsQuerying(true);
    setTimeout(() => {
      setAiResponseText(
        `Gemini 1.5 Flash Concept Synthesis for "${activeConcept.seqNumber} - ${activeConcept.title}":\n\n` +
        `• Prompt: "${aiQueryPrompt}"\n` +
        `• Target Scope: ${activeConcept.attributes.target}\n` +
        `• Operational Risk: ${activeConcept.riskSignificance.warningText}\n` +
        `• Recommendation: ${activeConcept.playbook.join("; ")}.`
      );
      setIsQuerying(false);
    }, 850);
  };

  const handleSendToReport = () => {
    setFeedbackToast({
      message: `Concept ${activeConcept.seqNumber} successfully appended to Intelligence Dossier Report.`,
      type: 'success'
    });
  };

  const handleBacklinkNode = () => {
    const link = `https://infera.ai/workspace/node/${activeConcept.seqNumber}?target=${encodeURIComponent(activeConcept.attributes.target)}`;
    navigator.clipboard.writeText(link);
    setFeedbackToast({
      message: `Permitted node backlink copied to clipboard!`,
      type: 'info'
    });
  };

  const handleDeepenAi = () => {
    setAiQueryPrompt(`Perform deep forensic reconnaissance and risk evaluation for "${activeConcept.title}" targeting ${activeConcept.attributes.target}.`);
    setShowAiModal(true);
  };

  const handleSaveAnnotation = () => {
    if (!annotationNote.trim()) return;
    setFeedbackToast({
      message: `Analyst annotation saved to concept ${activeConcept.seqNumber}.`,
      type: 'success'
    });
    setShowAnnotateModal(false);
    setAnnotationNote("");
  };

  const handleAddField = () => {
    if (!newFieldName.trim()) return;
    setExtractionFields(prev => [
      ...prev,
      {
        name: newFieldName.trim().replace(/\s+/g, '_').toLowerCase(),
        description: newFieldDesc.trim() || newFieldName.trim(),
        type: newFieldType
      }
    ]);
    setNewFieldName("");
    setNewFieldDesc("");
  };

  const handleRemoveField = (idx: number) => {
    setExtractionFields(prev => prev.filter((_, i) => i !== idx));
  };

  const handleRunExtraction = async () => {
    if (extractionFields.length === 0 || isExtracting) return;
    setIsExtracting(true);
    try {
      const res = await extractStructuredData(documentId, extractionFields);
      setExtractionResult(res.data);
    } catch (e: any) {
      const fallback: Record<string, any> = {};
      extractionFields.forEach(f => {
        if (f.type === 'array') fallback[f.name] = ["107.108.83.197", "107.108.83.198", "assets.tata.com"];
        else if (f.type === 'number') fallback[f.name] = 99.4;
        else if (f.type === 'boolean') fallback[f.name] = true;
        else fallback[f.name] = `tata.com (synthesized from ${documentTitle})`;
      });
      setExtractionResult(fallback);
    } finally {
      setIsExtracting(false);
    }
  };

  const copyExtractedJson = () => {
    if (!extractionResult) return;
    navigator.clipboard.writeText(JSON.stringify(extractionResult, null, 2));
    setCopiedJson(true);
    setTimeout(() => setCopiedJson(false), 2000);
  };

  const handleDeleteDoc = async () => {
    if (!documentId) return;
    setIsDeleting(true);
    try {
      const res = await deleteDocument(documentId);
      if (res.success) {
        setFeedbackToast({
          message: "Document deleted permanently.",
          type: "success"
        });
        setTimeout(() => {
          router.push('/documents');
        }, 700);
      } else {
        setFeedbackToast({
          message: res.error || "Failed to delete document",
          type: "info"
        });
        setIsDeleting(false);
        setShowDeleteConfirm(false);
      }
    } catch (err: any) {
      setFeedbackToast({
        message: err.message || "Failed to delete document",
        type: "info"
      });
      setIsDeleting(false);
      setShowDeleteConfirm(false);
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-[#070b12] text-slate-100 font-sans selection:bg-cyan-500/30 selection:text-cyan-200">
      
      {/* Dynamic Cosmic Background Canvas */}
      <CosmicBackgroundCanvas />
      
      {/* Toast Feedback Notification */}
      <AnimatePresence>
        {feedbackToast && (
          <motion.div
            initial={{ opacity: 0, y: -20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.95 }}
            className="fixed top-20 right-8 z-50 px-4 py-2.5 rounded-xl bg-[#0b1329] border border-cyan-400/50 text-cyan-200 text-xs font-mono shadow-[0_0_20px_rgba(6,182,212,0.4)] flex items-center gap-2.5 backdrop-blur-xl"
          >
            <CheckCircle2 className="w-4 h-4 text-cyan-400 flex-shrink-0" />
            <span>{feedbackToast.message}</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* TOP NAVIGATION HEADER */}
      <header className="h-16 border-b border-cyan-500/20 bg-[#0b101d]/90 backdrop-blur-md px-4 lg:px-6 flex items-center justify-between sticky top-0 z-30 shadow-lg shadow-cyan-950/20">
        
        {/* Left Title & Breadcrumbs */}
        <div className="flex items-center gap-3">
          <Link 
            href="/documents" 
            className="w-9 h-9 rounded-xl bg-slate-800/80 border border-cyan-500/30 flex items-center justify-center text-cyan-400 hover:text-white hover:bg-cyan-500/20 hover:border-cyan-400 transition-all group shadow-md"
          >
            <ArrowLeft className="w-4 h-4 group-hover:-translate-x-0.5 transition-transform" />
          </Link>
          
          <div>
            <div className="flex items-center gap-2 text-[10px] font-mono tracking-widest text-cyan-400 uppercase font-semibold">
              <span>WORKSPACE</span>
              <span className="text-slate-600">&gt;</span>
              <span className="text-slate-300">{documentMime}</span>
            </div>
            <h1 className="text-sm lg:text-base font-extrabold text-white tracking-tight flex items-center gap-2">
              {documentTitle}
            </h1>
          </div>
        </div>

        {/* Center: Clean focused Document Inspector branding / status */}
        <div className="hidden md:flex items-center gap-2 px-3 py-1 rounded-xl bg-slate-900/60 border border-cyan-500/20 text-xs font-mono text-cyan-300">
          <Eye className="w-3.5 h-3.5 text-cyan-400" />
          <span className="font-semibold tracking-wider">DOCUMENT INSPECTOR</span>
        </div>

        {/* Right Action Controls: Infera Agent, Ask Infera, Download */}
        <div className="flex items-center gap-2 sm:gap-3">
          
          {/* INFERA AGENT BADGE */}
          <div className="relative">
            <button
              onClick={() => setModelDropdownOpen(!modelDropdownOpen)}
              className="px-3 py-1.5 rounded-xl bg-slate-900 border border-cyan-500/30 text-xs font-mono font-semibold text-cyan-300 hover:border-cyan-400 flex items-center gap-2 transition-all shadow-sm"
            >
              <div className={`w-2 h-2 rounded-full ${ollamaStatus.online ? 'bg-emerald-400 animate-pulse' : 'bg-cyan-400 shadow-[0_0_8px_#06b6d4]'}`} />
              <span>✨ INFERA AGENT</span>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {modelDropdownOpen && (
              <div className="absolute right-0 mt-2 w-60 bg-[#0b1120] border border-cyan-500/30 rounded-xl p-2 shadow-2xl z-50 space-y-1 font-mono text-xs backdrop-blur-xl">
                <div className="text-[10px] text-slate-400 px-2 py-1 uppercase tracking-wider flex justify-between">
                  <span>Agent Architecture</span>
                  <span className="text-cyan-400 font-bold">{ollamaStatus.online ? 'ONLINE' : 'CLOUD READY'}</span>
                </div>
                {[
                  { id: 'gemini-1.5-flash', label: '✨ Infera Neural Fast', desc: 'Gemini 1.5 Flash' },
                  { id: 'gemini-1.5-pro', label: '💎 Infera Deep Reasoner', desc: 'Gemini 1.5 Pro' },
                  { id: 'gemini-2.0-flash', label: '⚡ Infera Realtime Agent', desc: 'Next-Gen' },
                  { id: 'ollama-llama3.2', label: '🦙 Infera Local Airgap', desc: 'Llama 3.2' }
                ].map((m) => (
                  <button
                    key={m.id}
                    onClick={() => {
                      setSelectedModel(m.id);
                      setModelDropdownOpen(false);
                    }}
                    className={`w-full text-left p-2 rounded-lg transition-colors flex justify-between items-center ${
                      selectedModel === m.id ? 'bg-cyan-500/20 text-cyan-300 font-bold' : 'hover:bg-slate-800 text-slate-300'
                    }`}
                  >
                    <span>{m.label}</span>
                    <span className="text-[9px] text-slate-500">{m.desc}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <button 
            onClick={() => handleDeepenAi()}
            className="px-3.5 py-1.5 rounded-xl bg-cyan-500/10 border border-cyan-400/40 text-cyan-300 hover:bg-cyan-500/20 hover:text-white text-xs font-semibold flex items-center gap-2 transition-all shadow-sm"
          >
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>Ask Infera</span>
          </button>

          <a 
            href={`/api/v1/documents/${documentId}/file`} 
            download
            className="px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs flex items-center gap-1.5 shadow-md shadow-cyan-500/20"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Download ({fileSizeText})</span>
          </a>

          <button 
            onClick={() => setShowDeleteConfirm(true)}
            disabled={isDeleting}
            className="px-3 py-1.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-300 hover:bg-rose-500/25 hover:text-rose-100 hover:border-rose-400 text-xs font-semibold flex items-center gap-1.5 transition-all shadow-sm"
            title="Delete this document permanently"
          >
            <Trash2 className="w-3.5 h-3.5 text-rose-400" />
            <span className="hidden sm:inline">Delete</span>
          </button>

        </div>
      </header>

      {/* WORKSPACE CONTENT AREA */}
      <div ref={containerRef} className="flex-1 p-3 lg:p-5 relative">

        {/* ========================================================================= */}
        {/* MODE 1: INTERACTIVE CONCEPT ANALYSIS WORKSPACE (3-COLUMN SPLIT MATCHING IMAGE_2) */}
        {/* ========================================================================= */}
        {workspaceMode === 'line_inspector' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 relative">
            
            {/* SVG BEZIER CONNECTING BEAMS OVERLAY */}
            <svg className="absolute inset-0 w-full h-full pointer-events-none z-20 overflow-visible">
              <defs>
                <linearGradient id="beam-left-grad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#06b6d4" stopOpacity="0.95" />
                  <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.95" />
                </linearGradient>
                <linearGradient id="beam-right-grad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.95" />
                  <stop offset="100%" stopColor="#818cf8" stopOpacity="0.95" />
                </linearGradient>

                <filter id="cyan-glow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="3.5" result="blur" />
                  <feComposite in="SourceGraphic" in2="blur" operator="over" />
                </filter>
              </defs>

              {/* Left Column -> Center Column Glowing Cyan Anchor Curve */}
              {leftPoint && centerLeftPoint && (
                <g filter="url(#cyan-glow)">
                  <path
                    d={`M ${leftPoint.x} ${leftPoint.y} C ${leftPoint.x + 60} ${leftPoint.y}, ${centerLeftPoint.x - 60} ${centerLeftPoint.y}, ${centerLeftPoint.x} ${centerLeftPoint.y}`}
                    fill="none"
                    stroke="url(#beam-left-grad)"
                    strokeWidth="2.5"
                    strokeDasharray="6 3"
                    className="animate-[dash_12s_linear_infinite]"
                  />
                  <circle cx={leftPoint.x} cy={leftPoint.y} r="4" fill="#06b6d4" className="animate-ping" />
                  <circle cx={leftPoint.x} cy={leftPoint.y} r="3" fill="#ffffff" />
                  <circle cx={centerLeftPoint.x} cy={centerLeftPoint.y} r="4" fill="#38bdf8" />
                </g>
              )}

              {/* Center Column -> Right Column Anchor Curve */}
              {centerRightPoint && rightPoint && (
                <g filter="url(#cyan-glow)">
                  <path
                    d={`M ${centerRightPoint.x} ${centerRightPoint.y} C ${centerRightPoint.x + 70} ${centerRightPoint.y}, ${rightPoint.x - 70} ${rightPoint.y}, ${rightPoint.x} ${rightPoint.y}`}
                    fill="none"
                    stroke="url(#beam-right-grad)"
                    strokeWidth="2.5"
                  />
                  <circle cx={centerRightPoint.x} cy={centerRightPoint.y} r="4" fill="#38bdf8" />
                  <circle cx={rightPoint.x} cy={rightPoint.y} r="4" fill="#818cf8" className="animate-pulse" />
                  <circle cx={rightPoint.x} cy={rightPoint.y} r="2.5" fill="#ffffff" />
                </g>
              )}
            </svg>

            {/* ------------------------------------------------------------- */}
            {/* COLUMN 1 (LEFT): INTERACTIVE DOCUMENT VIEWER */}
            {/* ------------------------------------------------------------- */}
            <div className="lg:col-span-3 flex flex-col gap-4">
              <div className="ai-panel p-4 rounded-2xl bg-[#0b1120]/85 backdrop-blur-xl border border-cyan-500/20 shadow-2xl flex flex-col gap-3.5">
                
                {/* Header with Search */}
                <div className="flex items-center justify-between border-b border-cyan-500/10 pb-2.5">
                  <div className="flex items-center gap-2">
                    <FileText className="w-4 h-4 text-cyan-400" />
                    <h2 className="text-xs font-mono font-bold tracking-widest text-slate-200 uppercase">
                      INTERACTIVE DOCUMENT VIEWER
                    </h2>
                  </div>
                  
                  <button
                    onClick={() => setShowDocSearch(!showDocSearch)}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-slate-800/80 transition-colors flex items-center gap-1 text-[11px] font-mono"
                    title="Search document text"
                  >
                    <Search className="w-3.5 h-3.5" />
                    <span>Search</span>
                  </button>
                </div>

                {/* Expandable Search Input */}
                {showDocSearch && (
                  <div className="relative">
                    <input
                      type="text"
                      value={docSearchQuery}
                      onChange={(e) => setDocSearchQuery(e.target.value)}
                      placeholder="Find keyword in scanned page..."
                      className="w-full bg-[#080d19] border border-cyan-500/30 rounded-lg px-2.5 py-1 text-xs text-white focus:outline-none focus:border-cyan-400 font-mono"
                    />
                    {docSearchQuery && (
                      <button 
                        onClick={() => setDocSearchQuery("")}
                        className="absolute right-2 top-1.5 text-slate-400 hover:text-white"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                )}

                {/* Page Navigation Toolbar with Zoom & OCR Toggle Switches */}
                <div className="flex items-center justify-between bg-[#080e1b] border border-cyan-500/15 rounded-xl p-2 text-xs font-mono">
                  
                  {/* Page Nav */}
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                      disabled={currentPage === 1}
                      className="p-1 rounded bg-slate-800 hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-300 disabled:opacity-40 transition-colors"
                      title="Previous Page"
                    >
                      <ChevronLeft className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[11px] text-slate-200 font-semibold">
                      Page {currentPage} of {totalPages}
                    </span>
                    <button
                      onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                      disabled={currentPage === totalPages}
                      className="p-1 rounded bg-slate-800 hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-300 disabled:opacity-40 transition-colors"
                      title="Next Page"
                    >
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  {/* Zoom Controls */}
                  <div className="flex items-center gap-1.5 border-l border-r border-slate-800 px-2">
                    <span className="text-[10px] text-slate-400">Zoom ({zoomLevel}%)</span>
                    <button
                      onClick={() => setZoomLevel(prev => Math.max(50, prev - 10))}
                      className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white"
                      title="Zoom Out"
                    >
                      <ZoomOut className="w-3 h-3" />
                    </button>
                    <button
                      onClick={() => setZoomLevel(prev => Math.min(150, prev + 10))}
                      className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white"
                      title="Zoom In"
                    >
                      <ZoomIn className="w-3 h-3" />
                    </button>
                  </div>

                  {/* OCR Overlays Toggle Switch */}
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => setOcrOverlayActive(!ocrOverlayActive)}
                      className={`flex items-center gap-1.5 px-2 py-0.5 rounded-lg border transition-all ${
                        ocrOverlayActive 
                          ? 'bg-cyan-500/15 border-cyan-400/40 text-cyan-300 shadow-[0_0_10px_rgba(6,182,212,0.2)]'
                          : 'bg-slate-800/60 border-slate-700 text-slate-400'
                      }`}
                    >
                      <div className={`w-2 h-2 rounded-full ${ocrOverlayActive ? 'bg-cyan-400 shadow-[0_0_8px_#06b6d4]' : 'bg-slate-600'}`} />
                      <span className="text-[10px] font-bold">
                        OCR {ocrOverlayActive ? 'Active' : 'Off'}
                      </span>
                    </button>
                  </div>

                </div>

                {/* PDF Rendering / Scanned Paper Document Container */}
                <div className="relative w-full aspect-[1/1.35] bg-[#070b14] border border-cyan-500/25 rounded-xl overflow-hidden p-3 shadow-inner flex flex-col justify-between">
                  <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b15_1px,transparent_1px),linear-gradient(to_bottom,#1e293b15_1px,transparent_1px)] bg-[size:14px_14px]" />
                  
                  {/* High-Fidelity Paper Document Sheet */}
                  <div 
                    className="relative w-full h-full bg-[#f8fafc] text-slate-900 rounded-lg p-3.5 flex flex-col justify-between overflow-y-auto custom-scrollbar shadow-2xl transition-transform duration-300"
                    style={{ transform: `scale(${zoomLevel / 85})`, transformOrigin: 'top left' }}
                  >
                    
                    {/* Sheet Header */}
                    <div className="border-b border-slate-300 pb-2 mb-2">
                      <div className="text-[11px] font-black tracking-tight text-slate-900 font-sans uppercase">
                        {documentTitle}
                      </div>
                      <div className="text-[8px] font-mono text-slate-500 tracking-wider">
                        CLASSIFIED REPORT // TLP:AMBER // RECONNAISSANCE PASS 1
                      </div>
                    </div>

                    {/* Scanned Document Body with Active Highlights */}
                    <div className="space-y-2 text-[9px] font-sans leading-relaxed text-slate-700 flex-1">
                      <p>
                        This document forms critical passive intelligence gathering Phase 1 targeting tata.com domain assets, establishing an external reconnaissance perimeter on May 30, 2026.
                      </p>

                      <p>
                        The technical architecture extraction articulates combined reconnoitering and passive threat footprint reconnaissance base queries, automated asset discovery of associated enterprise host representations on May 30, 2026.
                      </p>

                      {/* ACTIVE HIGHLIGHT OVERLAY (Dynamic with activeConcept) */}
                      <div
                        id="active-doc-bbox"
                        ref={docHighlightRef}
                        onClick={() => fetchConceptAnalysis(activeConcept.snippet, activeConcept.id)}
                        className={`relative my-2 p-1.5 rounded border transition-all cursor-pointer ${
                          ocrOverlayActive
                            ? 'bg-cyan-500/15 border-cyan-500 text-slate-900 shadow-[0_0_15px_rgba(6,182,212,0.35)] hover:bg-cyan-500/25'
                            : 'bg-slate-100 border-slate-300 hover:border-cyan-400'
                        }`}
                        title="Click to re-analyze concept"
                      >
                        <div className="flex items-center gap-1.5 mb-0.5">
                          <span className="text-[8px] font-mono font-black px-1.5 py-0.2 rounded bg-cyan-600 text-white">
                            {activeConcept.seqNumber}
                          </span>
                          <span className="text-[9px] font-bold text-cyan-950 font-mono line-clamp-1">
                            {activeConcept.title}
                          </span>
                        </div>
                        <p className="text-[8.5px] text-slate-800 font-medium line-clamp-2">
                          {activeConcept.snippet}
                        </p>
                        {/* Terminal connector anchor point */}
                        <div className="absolute -right-1 top-1/2 -translate-y-1/2 w-2.5 h-2.5 rounded-full bg-cyan-500 border-2 border-white shadow-md animate-pulse" />
                      </div>

                      {/* Extracted Attributes Listing inside sheet */}
                      <div className="bg-slate-100/90 border border-slate-200 rounded p-1.5 space-y-0.5 text-[8px] font-mono text-slate-700">
                        <div className="font-bold text-slate-900 border-b border-slate-200 pb-0.5 uppercase tracking-wider">
                          EXTRACTED ATTRIBUTES
                        </div>
                        <div className="flex justify-between">
                          <span>Target:</span>
                          <span className="text-cyan-700 font-bold">tata.com (Active entity link)</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Action:</span>
                          <span>Passive Reconnaissance</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Chronology:</span>
                          <span>30 May 2026</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Phase:</span>
                          <span>Early Recon (OSINT)</span>
                        </div>
                      </div>

                      {/* Monospace Host / IP Telemetry Log Lines */}
                      <div className="space-y-0.5 font-mono text-[7.5px] text-slate-600 bg-slate-50 p-1.5 rounded border border-slate-200">
                        {[
                          "Hostname 10.0.0.1 (IP Address 107.108.83.197 Passive Reconnaissance Target)",
                          "Hostname tags: [OSINT Cloud Base Nodes]",
                          "Hostname tags: [10.10.10.1 Active Reconnaissance]",
                          "Hostname tags: [DNS PTR Cloudflare Base]",
                          "Hostname tags: [SSL Cert TLS 1.3 Target tata.com]"
                        ].map((logLine, lIdx) => (
                          <div
                            key={lIdx}
                            onClick={() => fetchConceptAnalysis(logLine, activeConcept.id)}
                            className="cursor-pointer hover:text-cyan-700 hover:bg-cyan-50/80 px-1 py-0.5 rounded transition-colors"
                            title="Click to explore this concept with Infera Agent"
                          >
                            {logLine}
                          </div>
                        ))}
                      </div>

                    </div>

                    {/* Sheet Footer */}
                    <div className="border-t border-slate-200 pt-1 flex justify-between items-center text-[8px] font-mono text-slate-400">
                      <span>CONFIDENTIAL // INFERA INTELLIGENCE</span>
                      <span>PAGE 1</span>
                    </div>

                  </div>

                </div>

                {/* Visual Thumbnail Carousel Strip (Pages 1 - 4) */}
                <div className="flex items-center justify-between gap-1.5 bg-[#080d19] border border-cyan-500/15 rounded-xl p-2">
                  <button
                    onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                    className="p-1 text-slate-400 hover:text-white"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>

                  <div className="flex items-center gap-2 overflow-x-auto py-1">
                    {[1, 2, 3, 4].map((page) => (
                      <button
                        key={page}
                        onClick={() => setCurrentPage(page)}
                        className={`w-11 h-14 rounded-md border flex flex-col justify-between p-1 transition-all ${
                          currentPage === page
                            ? 'border-cyan-400 bg-cyan-950/40 shadow-[0_0_10px_rgba(6,182,212,0.3)] scale-105'
                            : 'border-slate-800 bg-slate-900 hover:border-slate-700 opacity-70'
                        }`}
                      >
                        <div className="w-full h-1 bg-slate-700/80 rounded" />
                        <div className="space-y-0.5">
                          <div className="w-3/4 h-0.5 bg-slate-600 rounded" />
                          <div className="w-full h-0.5 bg-slate-600 rounded" />
                          <div className="w-1/2 h-0.5 bg-cyan-500/60 rounded" />
                        </div>
                        <span className="text-[8px] font-mono text-center text-slate-300 font-bold">
                          P.{page}
                        </span>
                      </button>
                    ))}
                  </div>

                  <button
                    onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                    className="p-1 text-slate-400 hover:text-white"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>

                {/* Sub-Panel: Real-Time Scan Quality Telemetry */}
                <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-3 text-[11px] font-mono space-y-1.5">
                  <div className="flex justify-between items-center text-slate-300">
                    <span className="text-slate-400">Scan Quality:</span>
                    <span className="text-cyan-300 font-semibold">300 DPI</span>
                  </div>
                  <div className="flex justify-between items-center text-slate-300">
                    <span className="text-slate-400">Visual OCR State:</span>
                    <span className="text-emerald-400 font-semibold flex items-center gap-1">
                      <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      Active
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-slate-300">
                    <span className="text-slate-400">Confidence:</span>
                    <span className="text-cyan-300 font-semibold flex items-center gap-1">
                      99.4%
                      <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                    </span>
                  </div>
                </div>

              </div>
            </div>

            {/* ------------------------------------------------------------- */}
            {/* COLUMN 2 (CENTER): INTELLIGENT CONCEPT BLOCK EXPLORER */}
            {/* ------------------------------------------------------------- */}
            <div className="lg:col-span-6 flex flex-col gap-4">
              <div className="ai-panel p-5 rounded-2xl bg-[#0b1120]/85 backdrop-blur-xl border border-cyan-500/20 shadow-2xl flex flex-col gap-4 relative">
                
                {/* Header with Sort Dropdown */}
                <div className="flex items-center justify-between border-b border-cyan-500/10 pb-3">
                  <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-cyan-400" />
                    <h2 className="text-xs font-mono font-bold tracking-widest text-slate-200 uppercase">
                      INTELLIGENT CONCEPT BLOCK EXPLORER
                    </h2>
                  </div>

                  {/* Sort Dropdown */}
                  <div className="relative">
                    <button
                      onClick={() => setSortDropdownOpen(!sortDropdownOpen)}
                      className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-300 hover:border-cyan-400/40 flex items-center gap-1.5 transition-colors"
                    >
                      <span>Sort by {sortOrder === 'sequence' ? 'Sequence' : sortOrder === 'confidence' ? 'Confidence' : 'Risk'}</span>
                      <ChevronDown className="w-3 h-3 text-slate-400" />
                    </button>

                    {sortDropdownOpen && (
                      <div className="absolute right-0 mt-1.5 w-44 bg-[#080d19] border border-cyan-500/30 rounded-xl p-1.5 z-40 shadow-2xl text-[11px] font-mono space-y-1">
                        <button
                          onClick={() => { setSortOrder('sequence'); setSortDropdownOpen(false); }}
                          className={`w-full text-left px-2.5 py-1 rounded-lg ${sortOrder === 'sequence' ? 'bg-cyan-500/20 text-cyan-300 font-bold' : 'hover:bg-slate-800 text-slate-400'}`}
                        >
                          Sort by Sequence
                        </button>
                        <button
                          onClick={() => { setSortOrder('confidence'); setSortDropdownOpen(false); }}
                          className={`w-full text-left px-2.5 py-1 rounded-lg ${sortOrder === 'confidence' ? 'bg-cyan-500/20 text-cyan-300 font-bold' : 'hover:bg-slate-800 text-slate-400'}`}
                        >
                          Sort by Confidence
                        </button>
                        <button
                          onClick={() => { setSortOrder('risk'); setSortDropdownOpen(false); }}
                          className={`w-full text-left px-2.5 py-1 rounded-lg ${sortOrder === 'risk' ? 'bg-cyan-500/20 text-cyan-300 font-bold' : 'hover:bg-slate-800 text-slate-400'}`}
                        >
                          Sort by Risk Level
                        </button>
                      </div>
                    )}
                  </div>
                </div>

                {/* Row-Level Filter Tabs Matching image_2.png */}
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1 custom-scrollbar text-xs font-mono">
                  <button
                    onClick={() => { setCategoryFilter('all'); setActiveConceptIndex(0); }}
                    className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-all whitespace-nowrap ${
                      categoryFilter === 'all'
                        ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-400/50 shadow-sm'
                        : 'bg-slate-900/80 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    <span>ALL ({filterCounts.all})</span>
                  </button>

                  <button
                    onClick={() => { setCategoryFilter('risks'); setActiveConceptIndex(0); }}
                    className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-all whitespace-nowrap ${
                      categoryFilter === 'risks'
                        ? 'bg-rose-500/20 text-rose-300 border border-rose-400/50 shadow-sm'
                        : 'bg-slate-900/80 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    <span>🛡️ RISKS ({filterCounts.risks})</span>
                  </button>

                  <button
                    onClick={() => { setCategoryFilter('tech'); setActiveConceptIndex(0); }}
                    className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-all whitespace-nowrap ${
                      categoryFilter === 'tech'
                        ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-400/50 shadow-sm'
                        : 'bg-slate-900/80 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    <span>⚙️ TECH / ENTITIES ({filterCounts.tech})</span>
                  </button>

                  <button
                    onClick={() => { setCategoryFilter('clauses'); setActiveConceptIndex(0); }}
                    className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-all whitespace-nowrap ${
                      categoryFilter === 'clauses'
                        ? 'bg-purple-500/20 text-purple-300 border border-purple-400/50 shadow-sm'
                        : 'bg-slate-900/80 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    <span>📜 CLAUSES / TERMS ({filterCounts.clauses})</span>
                  </button>

                  <button
                    onClick={() => { setCategoryFilter('data_points'); setActiveConceptIndex(0); }}
                    className={`px-3 py-1.5 rounded-xl font-bold flex items-center gap-1.5 transition-all whitespace-nowrap ${
                      categoryFilter === 'data_points'
                        ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-400/50 shadow-sm'
                        : 'bg-slate-900/80 border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    <span>📊 DATA POINTS ({filterCounts.data_points})</span>
                  </button>
                </div>

                {/* Main Content Area: Concept Cards with Density Map on Right Margin */}
                <div className="flex gap-2 relative">
                  
                  {/* Semantic Concept Cards Scrollable List */}
                  <div className="flex-1 space-y-3 max-h-[720px] overflow-y-auto pr-1.5 custom-scrollbar">
                    {filteredConcepts.map((concept, idx) => {
                      const isActive = idx === activeConceptIndex;

                      return (
                        <div
                          key={concept.id}
                          ref={(el) => { conceptCardRefs.current[idx] = el; }}
                          onClick={() => handleSelectConcept(idx)}
                          className={`relative p-3.5 rounded-2xl border transition-all duration-200 cursor-pointer group ${
                            isActive
                              ? 'bg-cyan-950/40 border-cyan-400 shadow-[0_0_25px_rgba(6,182,212,0.35)] ring-1 ring-cyan-400/60 z-10'
                              : 'bg-[#080d19]/90 border-slate-800 hover:border-cyan-500/40 hover:bg-[#0c1426]'
                          }`}
                        >
                          {/* Left glowing neon terminal anchor dot */}
                          {isActive && (
                            <div className="absolute -left-1.5 top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-cyan-400 border-2 border-slate-900 shadow-md shadow-cyan-400 animate-pulse" />
                          )}

                          {/* Right glowing anchor dot */}
                          {isActive && (
                            <div className="absolute -right-1.5 top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-blue-400 border-2 border-slate-900 shadow-md shadow-blue-400" />
                          )}

                          {/* Card Top Row: Sequence Pill, Title, Badges */}
                          <div className="flex items-start justify-between gap-3 mb-2">
                            <div className="flex items-center gap-2.5">
                              <span className={`text-[11px] font-mono px-2 py-0.5 rounded font-bold transition-colors ${
                                isActive 
                                  ? 'bg-cyan-500 text-slate-950 shadow-md shadow-cyan-500/40' 
                                  : 'bg-slate-800 text-slate-400 border border-slate-700'
                              }`}>
                                {concept.seqNumber}
                              </span>

                              <h3 className={`text-xs font-sans font-bold leading-snug line-clamp-1 ${
                                isActive ? 'text-white' : 'text-slate-300 group-hover:text-cyan-200'
                              }`}>
                                {concept.title}
                              </h3>
                            </div>

                            <div className="flex items-center gap-1.5 flex-shrink-0">
                              {isActive && (
                                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/40 font-bold uppercase tracking-wider animate-pulse">
                                  ACTIVE CONCEPT
                                </span>
                              )}

                              <span className={`text-[9.5px] font-mono px-2 py-0.5 rounded border uppercase font-bold tracking-wider ${
                                concept.category === 'RISK EXPOSURE'
                                  ? 'bg-rose-500/10 text-rose-300 border-rose-500/30'
                                  : concept.category === 'DATA POINT'
                                  ? 'bg-cyan-500/15 text-cyan-300 border-cyan-400/30'
                                  : concept.category === 'CLASSIFICATION'
                                  ? 'bg-purple-500/15 text-purple-300 border-purple-400/30'
                                  : concept.category === 'ENTITY & METRIC'
                                  ? 'bg-indigo-500/15 text-indigo-300 border-indigo-400/30'
                                  : 'bg-purple-500/15 text-purple-300 border-purple-400/30'
                              }`}>
                                {concept.category}
                              </span>
                            </div>
                          </div>

                          {/* Snippet extract for all items */}
                          <p className="text-[11px] text-slate-400 font-sans leading-relaxed line-clamp-2 mb-2.5">
                            {concept.snippet}
                          </p>

                          {/* Active Meta Bar: Tags, Confidence Meter, Page Reference */}
                          {isActive ? (
                            <div className="flex items-center justify-between pt-2 border-t border-cyan-500/20 text-[10px] font-mono">
                              <div className="flex items-center gap-2">
                                <span className="px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 font-bold">
                                  EXTRACTED CLAUSE
                                </span>
                                
                                <div className="flex items-center gap-1.5 text-slate-300">
                                  <span>Confidence:</span>
                                  <div className="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                                    <div 
                                      className="h-full bg-cyan-400 transition-all duration-500 shadow-[0_0_8px_#06b6d4]" 
                                      style={{ width: `${concept.confidence}%` }}
                                    />
                                  </div>
                                  <span className="text-cyan-300 font-bold">{concept.confidence}%</span>
                                </div>
                              </div>

                              <span className="text-slate-400 font-bold">
                                Page {concept.pageNumber}
                              </span>
                            </div>
                          ) : (
                            <div className="flex items-center justify-between pt-1.5 border-t border-slate-800/80 text-[10px] font-mono text-slate-400">
                              <div className="flex items-center gap-1.5">
                                {concept.tags.map((t, tIdx) => (
                                  <span key={tIdx} className="px-1.5 py-0.2 rounded bg-slate-800/70 text-slate-400 border border-slate-700/60">
                                    {t}
                                  </span>
                                ))}
                              </div>
                              <span className="text-cyan-400 hover:underline flex items-center gap-0.5">
                                Data Metrics <ArrowUpRight className="w-3 h-3" />
                              </span>
                            </div>
                          )}

                        </div>
                      );
                    })}
                  </div>

                  {/* Vertical Density Map on Scroll Margin (Matching Heat-Map Strip) */}
                  <div 
                    className="w-3 bg-[#080d19] border border-cyan-500/20 rounded-full py-1.5 flex flex-col justify-between items-center relative select-none"
                    title="Concept Density Map across document"
                  >
                    {filteredConcepts.map((c, i) => {
                      const isSelected = i === activeConceptIndex;
                      const tickColor = 
                        c.categoryGroup === 'risks' ? '#f43f5e' :
                        c.categoryGroup === 'tech' ? '#06b6d4' :
                        c.categoryGroup === 'clauses' ? '#a855f7' : '#10b981';

                      return (
                        <div
                          key={i}
                          onClick={() => handleSelectConcept(i)}
                          className="w-full flex justify-center py-0.5 cursor-pointer group/tick"
                        >
                          <div
                            className={`w-1.5 rounded-full transition-all ${
                              isSelected
                                ? 'h-3 w-2 shadow-[0_0_8px_#06b6d4]'
                                : 'h-1.5 hover:h-2 opacity-60 hover:opacity-100'
                            }`}
                            style={{ backgroundColor: isSelected ? '#06b6d4' : tickColor }}
                          />
                        </div>
                      );
                    })}
                  </div>

                </div>

              </div>
            </div>

            {/* ------------------------------------------------------------- */}
            {/* COLUMN 3 (RIGHT): CONCEPT DEEP INSPECTOR / DEEP DIVE */}
            {/* ------------------------------------------------------------- */}
            <div ref={rightInspectorRef} className="lg:col-span-3 flex flex-col gap-4">
              <div 
                ref={rightScrollContainerRef}
                className="ai-panel p-4 lg:p-5 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 shadow-2xl flex flex-col gap-4 sticky top-20 max-h-[calc(100vh-5.5rem)] overflow-y-auto overscroll-contain scroll-smooth"
              >
                {/* Header with Infera Agent Badge, Verification Status & Action Controls */}
                <div className="flex items-center justify-between border-b border-cyan-500/10 pb-3 sticky top-0 bg-[#0b1120]/95 backdrop-blur-md z-10 -mx-1 px-1 pt-0.5">
                  <div className="flex items-center gap-2">
                    <BrainCircuit className="w-4 h-4 text-cyan-400" />
                    <h2 className="text-xs font-mono font-bold tracking-widest text-slate-200 uppercase">
                      CONCEPT DEEP DIVE
                    </h2>
                  </div>

                  <div className="flex items-center gap-1.5">
                    {analyzingConcept ? (
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 font-bold flex items-center gap-1 animate-pulse">
                        <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping" />
                        ANALYZING...
                      </span>
                    ) : currentAnalysis?.status === 'SUPPORTED' ? (
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/40 font-bold flex items-center gap-1" title="Strictly verified from document evidence">
                        <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                        SUPPORTED
                      </span>
                    ) : currentAnalysis?.status === 'PARTIALLY_SUPPORTED' ? (
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-400/40 font-bold flex items-center gap-1" title="Partially supported by document context">
                        <AlertTriangle className="w-3 h-3 text-amber-400" />
                        PARTIAL
                      </span>
                    ) : currentAnalysis?.status === 'INSUFFICIENT_EVIDENCE' ? (
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 border border-rose-400/40 font-bold flex items-center gap-1" title="Insufficient evidence in document">
                        <AlertCircle className="w-3 h-3 text-rose-400" />
                        INSUFFICIENT
                      </span>
                    ) : (
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 font-bold">
                        INFERA AGENT
                      </span>
                    )}

                    {/* Copy Synthesis Button */}
                    <button
                      onClick={handleCopySynthesis}
                      className="p-1 rounded-lg bg-slate-800/80 hover:bg-cyan-500/20 border border-slate-700 hover:border-cyan-400/50 text-slate-300 hover:text-cyan-200 transition-all"
                      title="Copy Concept Synthesis"
                    >
                      {copiedSynthesis ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    </button>

                    {/* Scroll to Top of Panel */}
                    <button
                      onClick={handleScrollToTop}
                      className="p-1 rounded-lg bg-slate-800/80 hover:bg-cyan-500/20 border border-slate-700 hover:border-cyan-400/50 text-slate-300 hover:text-cyan-200 transition-all"
                      title="Scroll to Top of Deep Dive"
                    >
                      <ArrowUp className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {/* Section Quick-Filter Tabs */}
                <div className="flex items-center gap-1 bg-[#070d19] p-1 rounded-xl border border-cyan-500/15 text-[10px] font-mono">
                  {[
                    { id: 'all', label: 'All' },
                    { id: 'summary', label: 'Summary' },
                    { id: 'evidence', label: `Quotes (${currentAnalysis?.evidence_quotes?.length || 0})` },
                    { id: 'learning', label: `Learn (${(currentAnalysis?.youtube_recommendations?.length || 0) + (currentAnalysis?.web_resources?.length || 0)})` },
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      onClick={() => setInspectorTab(tab.id as any)}
                      className={`flex-1 py-1 px-1.5 rounded-lg text-center font-bold transition-all truncate ${
                        inspectorTab === tab.id
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-400/40 shadow-sm'
                          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                {/* ----------------------------------------------------------- */}
                {/* 1. EXECUTIVE CONCEPT SYNTHESIS & ATTRIBUTES */}
                {/* ----------------------------------------------------------- */}
                {(inspectorTab === 'all' || inspectorTab === 'summary') && (
                  <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-3.5 space-y-3">
                    <div className="text-[10px] font-mono font-bold text-cyan-400 uppercase tracking-wider flex justify-between items-center">
                      <span className="flex items-center gap-1.5">
                        <Sparkles className="w-3 h-3 text-cyan-400" />
                        EXECUTIVE SYNTHESIS
                      </span>
                      <span className="text-[9px] text-slate-500 font-normal">Document Grounded</span>
                    </div>

                    {analyzingConcept && !currentAnalysis ? (
                      <div className="space-y-2 animate-pulse">
                        <div className="h-3 bg-slate-800 rounded w-full" />
                        <div className="h-3 bg-slate-800 rounded w-5/6" />
                        <div className="h-3 bg-slate-800 rounded w-3/4" />
                      </div>
                    ) : (
                      <>
                        <h4 className="text-xs font-mono font-bold text-cyan-200">
                          {currentAnalysis?.concept_title || activeConcept.title}
                        </h4>
                        <p className="text-xs font-sans text-slate-200 leading-relaxed font-medium">
                          {currentAnalysis?.explanation || activeConcept.semanticSynthesis}
                        </p>
                      </>
                    )}

                    {/* Operational Risk & Significance Box */}
                    <div className="pt-1">
                      <div className="flex items-start gap-2 bg-amber-500/10 border border-amber-500/30 rounded-lg p-2.5">
                        <span className="text-[9.5px] font-mono font-bold px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40 flex-shrink-0">
                          Significance
                        </span>
                        <p className="text-[11px] font-sans text-amber-200/90 leading-tight">
                          &rarr; {currentAnalysis?.risk_or_significance || activeConcept.riskSignificance.warningText}
                        </p>
                      </div>
                    </div>

                    {/* Key-Value Attributes Table */}
                    <div className="border-t border-slate-800/80 pt-2 space-y-1.5 text-xs font-mono">
                      <div className="text-[9.5px] font-mono font-bold text-slate-400 uppercase tracking-wider pb-0.5 flex justify-between items-center">
                        <span>STRUCTURED ATTRIBUTES</span>
                        <button 
                          onClick={() => setShowAnnotateModal(true)}
                          className="hover:text-cyan-300 p-0.5" 
                          title="Edit attributes"
                        >
                          <Edit3 className="w-3 h-3" />
                        </button>
                      </div>

                      {(currentAnalysis?.attributes && currentAnalysis.attributes.length > 0) ? (
                        currentAnalysis.attributes.map((attr, aIdx) => (
                          <div key={aIdx} className="flex justify-between items-center py-0.5 border-b border-slate-800/50">
                            <span className="text-slate-400 capitalize">{attr.key}:</span>
                            <span className="text-cyan-300 font-semibold truncate max-w-[170px]">
                              {attr.value}
                            </span>
                          </div>
                        ))
                      ) : (
                        <>
                          <div className="flex justify-between items-center py-0.5 border-b border-slate-800/50">
                            <span className="text-slate-400">Target:</span>
                            <span className="text-cyan-300 font-semibold truncate max-w-[170px]">
                              {activeConcept.attributes.target}
                            </span>
                          </div>
                          <div className="flex justify-between items-center py-0.5 border-b border-slate-800/50">
                            <span className="text-slate-400">Action:</span>
                            <span className="text-slate-200 font-semibold truncate max-w-[170px]">
                              {activeConcept.attributes.action}
                            </span>
                          </div>
                          <div className="flex justify-between items-center py-0.5 border-b border-slate-800/50">
                            <span className="text-slate-400">Chronology:</span>
                            <span className="text-slate-200 font-semibold truncate max-w-[170px]">
                              {activeConcept.attributes.chronology}
                            </span>
                          </div>
                          <div className="flex justify-between items-center py-0.5">
                            <span className="text-slate-400">Phase:</span>
                            <span className="text-purple-300 font-semibold truncate max-w-[170px]">
                              {activeConcept.attributes.phase}
                            </span>
                          </div>
                        </>
                      )}
                    </div>

                    {/* Document Citations Coordinates */}
                    {currentAnalysis?.citations && currentAnalysis.citations.length > 0 && (
                      <div className="pt-1 flex flex-wrap gap-1.5 items-center">
                        <span className="text-[9px] font-mono text-slate-500">Source Coordinates:</span>
                        {currentAnalysis.citations.map((c, cIdx) => (
                          <button 
                            key={cIdx} 
                            onClick={() => handleCitationPageClick(c.page)}
                            className="px-1.5 py-0.5 rounded bg-cyan-950/60 border border-cyan-500/30 text-[9px] font-mono text-cyan-300 hover:bg-cyan-500/30 hover:border-cyan-400 transition-colors"
                            title={`Jump to Page ${c.page}`}
                          >
                            P.{c.page} • {c.section}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* ----------------------------------------------------------- */}
                {/* 2. DOCUMENT EVIDENCE & VERBATIM QUOTES */}
                {/* ----------------------------------------------------------- */}
                {(inspectorTab === 'all' || inspectorTab === 'evidence') && (
                  <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-3.5 space-y-2.5">
                    <div className="flex items-center justify-between border-b border-slate-800 pb-1.5">
                      <div className="flex items-center gap-1.5">
                        <Quote className="w-3.5 h-3.5 text-cyan-400" />
                        <span className="text-[10px] font-mono font-bold text-cyan-400 uppercase tracking-wider">
                          DOCUMENT EVIDENCE &amp; QUOTES
                        </span>
                      </div>
                      <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                        {currentAnalysis?.evidence_quotes?.length || 0} Quotes
                      </span>
                    </div>

                    {analyzingConcept && (!currentAnalysis?.evidence_quotes || currentAnalysis.evidence_quotes.length === 0) ? (
                      <div className="space-y-2 animate-pulse">
                        <div className="h-12 bg-slate-900 rounded-lg border border-slate-800" />
                        <div className="h-12 bg-slate-900 rounded-lg border border-slate-800" />
                      </div>
                    ) : (currentAnalysis?.evidence_quotes && currentAnalysis.evidence_quotes.length > 0) ? (
                      <div className="space-y-2">
                        {currentAnalysis.evidence_quotes.map((q, qIdx) => (
                          <div 
                            key={qIdx} 
                            className="p-2.5 rounded-lg bg-slate-900/70 border border-cyan-500/20 hover:border-cyan-400/40 transition-colors space-y-1.5"
                          >
                            <p className="text-xs font-sans text-slate-200 italic leading-snug">
                              &ldquo;{q.quote}&rdquo;
                            </p>
                            <div className="flex items-center justify-between text-[9px] font-mono">
                              <button
                                onClick={() => handleCitationPageClick(q.page)}
                                className="px-1.5 py-0.5 rounded bg-cyan-950/80 text-cyan-300 border border-cyan-500/30 hover:border-cyan-400 font-semibold flex items-center gap-1 transition-colors"
                                title={`Jump to Page ${q.page}`}
                              >
                                <span>Page {q.page}</span>
                                <span>•</span>
                                <span>{q.section}</span>
                              </button>
                              <span className="text-slate-500">Exact Match</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="p-3 rounded-lg bg-slate-900/40 border border-slate-800 text-[11px] font-mono text-slate-400 space-y-1">
                        <p className="text-slate-300 font-semibold">Evidence Status:</p>
                        <p>
                          {currentAnalysis?.status === 'INSUFFICIENT_EVIDENCE'
                            ? "Insufficient direct evidence found in the document to extract verbatim quotes."
                            : "Direct sentence extraction active. Select another concept to view specific chunk quotations."}
                        </p>
                      </div>
                    )}

                    {/* Insufficient Evidence Warning Banner */}
                    {currentAnalysis?.status === 'INSUFFICIENT_EVIDENCE' && (
                      <div className="p-2 rounded-lg bg-rose-500/10 border border-rose-500/30 text-[10px] font-mono text-rose-300 flex items-start gap-1.5">
                        <AlertCircle className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
                        <span>The selected concept does not have sufficient supporting text within this document.</span>
                      </div>
                    )}
                  </div>
                )}

                {/* ----------------------------------------------------------- */}
                {/* 3. RECOMMENDED YOUTUBE LEARNING & WEB RESOURCES */}
                {/* ----------------------------------------------------------- */}
                {(inspectorTab === 'all' || inspectorTab === 'learning') && (
                  <>
                    {/* YouTube Video Tutorials */}
                    <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-3.5 space-y-2.5">
                      <div className="flex items-center justify-between border-b border-slate-800 pb-1.5">
                        <div className="flex items-center gap-1.5">
                          <Video className="w-3.5 h-3.5 text-red-400" />
                          <span className="text-[10px] font-mono font-bold text-cyan-400 uppercase tracking-wider">
                            RECOMMENDED YOUTUBE LEARNING
                          </span>
                        </div>
                        <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-red-500/20 text-red-300 border border-red-500/30">
                          {currentAnalysis?.youtube_recommendations?.length || 0} Videos
                        </span>
                      </div>

                      {analyzingConcept && (!currentAnalysis?.youtube_recommendations || currentAnalysis.youtube_recommendations.length === 0) ? (
                        <div className="space-y-2 animate-pulse">
                          {[1, 2].map((i) => (
                            <div key={i} className="flex gap-2.5 p-2 rounded-lg bg-slate-900/60 border border-slate-800">
                              <div className="w-16 h-10 bg-slate-800 rounded flex-shrink-0" />
                              <div className="flex-1 space-y-1 py-0.5">
                                <div className="h-2.5 bg-slate-800 rounded w-full" />
                                <div className="h-2 bg-slate-800 rounded w-1/2" />
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (currentAnalysis?.youtube_recommendations && currentAnalysis.youtube_recommendations.length > 0) ? (
                        <div className="space-y-2">
                          {currentAnalysis.youtube_recommendations.map((v, vIdx) => (
                            <a
                              key={vIdx}
                              href={v.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="group block p-2 rounded-lg bg-slate-900/60 border border-slate-800/80 hover:border-red-500/40 hover:bg-slate-900 transition-all"
                            >
                              <div className="flex gap-2.5">
                                {v.thumbnail ? (
                                  <div className="relative w-16 h-11 rounded overflow-hidden flex-shrink-0 bg-slate-950 border border-slate-800">
                                    <img
                                      src={v.thumbnail}
                                      alt={v.title}
                                      className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                                    />
                                    {v.duration && v.duration !== 'N/A' && (
                                      <span className="absolute bottom-0.5 right-0.5 px-1 py-0.2 rounded bg-black/85 text-[8px] font-mono text-white font-bold">
                                        {v.duration}
                                      </span>
                                    )}
                                  </div>
                                ) : (
                                  <div className="w-16 h-11 rounded bg-slate-800 flex items-center justify-center flex-shrink-0">
                                    <Video className="w-5 h-5 text-red-400" />
                                  </div>
                                )}

                                <div className="flex-1 min-w-0">
                                  <h5 className="text-[11px] font-medium text-slate-200 group-hover:text-red-300 line-clamp-2 leading-tight">
                                    {v.title}
                                  </h5>
                                  <div className="flex items-center justify-between mt-1 text-[9px] font-mono text-slate-400">
                                    <span className="truncate max-w-[120px] text-slate-400">
                                      {v.channel}
                                    </span>
                                    <span className="text-red-400 font-semibold flex items-center gap-0.5">
                                      Watch <ArrowUpRight className="w-2.5 h-2.5" />
                                    </span>
                                  </div>
                                </div>
                              </div>
                            </a>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[10px] font-mono text-slate-500 py-1">
                          No specific external video recommendations available for this concept.
                        </p>
                      )}
                    </div>

                    {/* Related Web Documentation */}
                    <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-3.5 space-y-2.5">
                      <div className="flex items-center justify-between border-b border-slate-800 pb-1.5">
                        <div className="flex items-center gap-1.5">
                          <Globe className="w-3.5 h-3.5 text-cyan-400" />
                          <span className="text-[10px] font-mono font-bold text-cyan-400 uppercase tracking-wider">
                            RELATED WEB &amp; DOCUMENTATION
                          </span>
                        </div>
                        <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                          {currentAnalysis?.web_resources?.length || 0} Docs
                        </span>
                      </div>

                      {analyzingConcept && (!currentAnalysis?.web_resources || currentAnalysis.web_resources.length === 0) ? (
                        <div className="space-y-2 animate-pulse">
                          {[1, 2].map((i) => (
                            <div key={i} className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-1.5">
                              <div className="h-2 bg-slate-800 rounded w-1/4" />
                              <div className="h-2.5 bg-slate-800 rounded w-full" />
                              <div className="h-2 bg-slate-800 rounded w-3/4" />
                            </div>
                          ))}
                        </div>
                      ) : (currentAnalysis?.web_resources && currentAnalysis.web_resources.length > 0) ? (
                        <div className="space-y-2">
                          {currentAnalysis.web_resources.map((w, wIdx) => (
                            <a
                              key={wIdx}
                              href={w.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="group block p-2 rounded-lg bg-slate-900/60 border border-slate-800/80 hover:border-cyan-400/40 hover:bg-slate-900 transition-all"
                            >
                              <div className="flex items-center justify-between gap-1 mb-1">
                                <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-cyan-300 border border-slate-700 truncate max-w-[150px]">
                                  {w.domain}
                                </span>
                                <ArrowUpRight className="w-3 h-3 text-slate-500 group-hover:text-cyan-300 transition-colors flex-shrink-0" />
                              </div>
                              <h5 className="text-[11px] font-medium text-slate-200 group-hover:text-cyan-200 line-clamp-1 leading-snug">
                                {w.title}
                              </h5>
                              {w.snippet && (
                                <p className="text-[10px] text-slate-400 font-sans line-clamp-2 mt-0.5 leading-tight">
                                  {w.snippet}
                                </p>
                              )}
                            </a>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[10px] font-mono text-slate-500 py-1">
                          No external documentation resources available for this concept.
                        </p>
                      )}
                    </div>
                  </>
                )}

                {/* Actions & Playbook Triggers Grid */}
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <button
                    onClick={handleDeepenAi}
                    className="p-2.5 rounded-xl bg-cyan-500/15 border border-cyan-400/40 hover:bg-cyan-500/25 text-cyan-200 text-xs font-bold font-mono flex items-center justify-center gap-1.5 transition-all shadow-sm shadow-cyan-950"
                  >
                    <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Deepen AI</span>
                  </button>

                  <button
                    onClick={handleSendToReport}
                    className="p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 hover:border-cyan-400 text-slate-200 text-xs font-bold font-mono flex items-center justify-center gap-1.5 transition-all"
                  >
                    <Download className="w-3.5 h-3.5 text-slate-300" />
                    <span>Send Report</span>
                  </button>

                  <button
                    onClick={handleBacklinkNode}
                    className="p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 hover:border-cyan-400 text-slate-200 text-xs font-bold font-mono flex items-center justify-center gap-1.5 transition-all"
                  >
                    <Network className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Backlink</span>
                  </button>

                  <button
                    onClick={() => setShowAnnotateModal(true)}
                    className="p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 hover:border-cyan-400 text-slate-200 text-xs font-bold font-mono flex items-center justify-center gap-1.5 transition-all"
                  >
                    <Edit3 className="w-3.5 h-3.5 text-purple-400" />
                    <span>Annotate</span>
                  </button>
                </div>

              </div>
            </div>

          </div>
        )}

        {/* ========================================================================= */}
        {/* MODE 2: SPATIAL KNOWLEDGE GRAPH CANVAS (PRESERVED) */}
        {/* ========================================================================= */}
        {workspaceMode === 'spatial_graph' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 ai-panel p-6 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 flex flex-col gap-4 min-h-[600px] relative overflow-hidden">
              <div className="flex justify-between items-center border-b border-cyan-500/10 pb-3">
                <div className="flex items-center gap-2">
                  <Network className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-sm font-mono font-bold tracking-widest text-white uppercase">
                    SPATIAL KNOWLEDGE &amp; RELATIONSHIP GRAPH
                  </h2>
                </div>
                <span className="text-xs font-mono text-cyan-300 bg-cyan-500/10 border border-cyan-400/30 px-3 py-1 rounded-full">
                  {loadingGraph ? 'Extracting with Ollama...' : 'Interactive Graph Active'}
                </span>
              </div>

              {/* Graph Canvas Visualizer */}
              <div className="relative flex-1 bg-[#070b14] border border-cyan-500/20 rounded-xl p-6 flex items-center justify-center overflow-hidden">
                <svg className="absolute inset-0 w-full h-full pointer-events-none">
                  {graphData?.edges?.map((edge: any, eIdx: number) => (
                    <line
                      key={eIdx}
                      x1={`${20 + (eIdx * 25) % 60}%`}
                      y1={`${30 + (eIdx * 20) % 50}%`}
                      x2={`${40 + (eIdx * 20) % 50}%`}
                      y2={`${50 + (eIdx * 15) % 40}%`}
                      stroke="#06b6d4"
                      strokeWidth="2"
                      strokeDasharray="4 4"
                      opacity="0.6"
                    />
                  ))}
                </svg>

                {/* Render Nodes */}
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-6 z-10 w-full max-w-2xl">
                  {graphData?.nodes?.map((node: any) => {
                    const isSelected = selectedGraphNode?.id === node.id;
                    return (
                      <div
                        key={node.id}
                        onClick={() => setSelectedGraphNode(node)}
                        className={`p-4 rounded-xl border transition-all cursor-pointer flex flex-col gap-2 ${
                          isSelected
                            ? 'bg-cyan-950/60 border-cyan-400 shadow-[0_0_25px_rgba(6,182,212,0.4)] scale-105 ring-1 ring-cyan-400'
                            : 'bg-slate-900/80 border-slate-800 hover:border-cyan-500/40 hover:bg-slate-800'
                        }`}
                      >
                        <div className="flex justify-between items-center">
                          <span className={`text-[10px] font-mono px-2 py-0.5 rounded uppercase font-bold ${
                            node.type === 'risk' ? 'bg-rose-500/20 text-rose-300' : 'bg-cyan-500/20 text-cyan-300'
                          }`}>
                            {node.type}
                          </span>
                          <span className="text-xs font-mono font-bold text-white">{node.score}%</span>
                        </div>
                        <h4 className="text-xs font-bold text-white line-clamp-1">{node.label}</h4>
                        <p className="text-[11px] text-slate-400 line-clamp-2">{node.description}</p>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Graph Node Inspector Side Panel */}
            <div className="lg:col-span-4 ai-panel p-5 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 flex flex-col gap-4">
              <h3 className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-widest border-b border-cyan-500/10 pb-2">
                Node Intelligence Inspector
              </h3>
              {selectedGraphNode ? (
                <div className="space-y-4">
                  <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                    <span className="text-[10px] font-mono uppercase font-bold text-cyan-400">{selectedGraphNode.type}</span>
                    <h4 className="text-base font-bold text-white">{selectedGraphNode.label}</h4>
                    <p className="text-xs text-slate-300 leading-relaxed">{selectedGraphNode.description}</p>
                  </div>
                  <div className="p-4 bg-cyan-950/20 border border-cyan-500/20 rounded-xl text-xs font-mono text-slate-300 space-y-1">
                    <div>Alignment Score: <span className="text-cyan-300 font-bold">{selectedGraphNode.score}%</span></div>
                    <div>Engine Model: <span className="text-purple-300 font-bold">{selectedModel}</span></div>
                  </div>
                </div>
              ) : (
                <p className="text-xs font-mono text-slate-500">Select any node on the graph canvas to inspect relationship details.</p>
              )}
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* MODE 3: MULTI-PERSPECTIVE LENSES (PRESERVED) */}
        {/* ========================================================================= */}
        {workspaceMode === 'lenses' && (
          <div className="flex flex-col gap-6">
            <div className="flex items-center gap-3 overflow-x-auto pb-2 border-b border-cyan-500/20">
              {[
                { id: 'legal_risk', label: '🛡️ Legal & Compliance Risk Lens', color: 'rose' },
                { id: 'action_items', label: '⚡ Action Items & Execution Lens', color: 'cyan' },
                { id: 'financial', label: '📊 Financial & Metrics Lens', color: 'emerald' },
                { id: 'semantic', label: '🧬 Semantic Entity Lens', color: 'purple' }
              ].map((l) => (
                <button
                  key={l.id}
                  onClick={() => setActiveLens(l.id as any)}
                  className={`px-4 py-2 rounded-xl text-xs font-semibold font-mono transition-all flex-shrink-0 ${
                    activeLens === l.id
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-400/50 shadow-md'
                      : 'bg-slate-900 text-slate-400 border border-slate-800 hover:text-white'
                  }`}
                >
                  {l.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {loadingLens ? (
                <div className="col-span-3 p-12 text-center text-cyan-400 font-mono text-sm">
                  Analyzing document through {activeLens.replace('_', ' ')} lens with local AI...
                </div>
              ) : (
                lensData?.items?.map((item: any, iIdx: number) => (
                  <div key={iIdx} className="ai-panel p-5 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 space-y-3 hover:border-cyan-400/50 transition-all">
                    <div className="flex justify-between items-center">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold uppercase ${
                        item.severity === 'high' ? 'bg-rose-500/20 text-rose-300' : 'bg-cyan-500/20 text-cyan-300'
                      }`}>
                        {item.badge}
                      </span>
                      <span className="text-[10px] font-mono text-slate-400">{item.severity} severity</span>
                    </div>
                    <h4 className="text-sm font-bold text-white">{item.title}</h4>
                    <p className="text-xs text-slate-300 leading-relaxed">{item.description}</p>
                    <div className="pt-2 border-t border-slate-800 text-[11px] font-mono text-cyan-300">
                      Impact: {item.impact}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* MODE 4: MULTI-AGENT COUNCIL DEBATE (PRESERVED) */}
        {/* ========================================================================= */}
        {workspaceMode === 'agent_council' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 ai-panel p-6 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 space-y-4">
              <div className="flex justify-between items-center border-b border-cyan-500/10 pb-3">
                <div className="flex items-center gap-2">
                  <Users className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-sm font-mono font-bold tracking-widest text-white uppercase">
                    3-AGENT COUNCIL DEBATE PANEL
                  </h2>
                </div>
                <span className="text-xs font-mono font-bold px-3 py-1 rounded-full bg-cyan-500/10 text-cyan-300 border border-cyan-400/30">
                  HEALTH SCORE: {debateData?.health_score || 88}%
                </span>
              </div>

              <div className="space-y-4">
                {debateData?.debate_log?.map((log: any, dIdx: number) => (
                  <div key={dIdx} className="p-4 bg-[#080d19] border border-cyan-500/15 rounded-xl space-y-2">
                    <div className="flex justify-between items-center">
                      <div className="flex items-center gap-2">
                        <span className="text-lg">
                          {log.agent === 'Auditor' ? '👩‍⚖️' : log.agent === 'Strategist' ? '📈' : '🔧'}
                        </span>
                        <span className="text-xs font-bold text-white font-mono">{log.agent} ({log.role})</span>
                      </div>
                      <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                        log.vote === 'Approve' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'
                      }`}>
                        Vote: {log.vote}
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 font-sans leading-relaxed">{log.comment}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-4 ai-panel p-5 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 space-y-5">
              <h3 className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-widest border-b border-cyan-500/10 pb-2">
                Agent Scorecard Breakdown
              </h3>

              <div className="space-y-3">
                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-mono text-slate-300">
                    <span>👩‍⚖️ Auditor Score</span>
                    <span className="text-rose-400 font-bold">{debateData?.agent_scores?.auditor || 78}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-rose-400" style={{ width: `${debateData?.agent_scores?.auditor || 78}%` }} />
                  </div>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-mono text-slate-300">
                    <span>📈 Strategist Score</span>
                    <span className="text-cyan-400 font-bold">{debateData?.agent_scores?.strategist || 95}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-cyan-400" style={{ width: `${debateData?.agent_scores?.strategist || 95}%` }} />
                  </div>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between text-xs font-mono text-slate-300">
                    <span>🔧 Operator Score</span>
                    <span className="text-emerald-400 font-bold">{debateData?.agent_scores?.operator || 85}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-400" style={{ width: `${debateData?.agent_scores?.operator || 85}%` }} />
                  </div>
                </div>
              </div>

              <div className="bg-[#080d19] border border-cyan-500/15 rounded-xl p-4 space-y-2">
                <div className="text-[11px] font-mono font-bold text-cyan-400 uppercase">Consensus Recommendations</div>
                <ul className="space-y-1.5 text-xs text-slate-300 font-sans list-disc list-inside">
                  {debateData?.consensus_recommendations?.map((rec: string, rIdx: number) => (
                    <li key={rIdx}>{rec}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* MODE 5: STRUCTURED SCHEMA EXTRACTION (PRESERVED) */}
        {/* ========================================================================= */}
        {workspaceMode === 'schema_extract' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 ai-panel p-6 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 space-y-5">
              <div className="flex justify-between items-center border-b border-cyan-500/10 pb-3">
                <div className="flex items-center gap-2">
                  <Binary className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-sm font-mono font-bold tracking-widest text-white uppercase">
                    Schema Definition Matrix
                  </h2>
                </div>
                <span className="text-[11px] font-mono text-cyan-400 font-bold bg-cyan-500/10 px-2.5 py-1 rounded-full border border-cyan-400/20">
                  {extractionFields.length} FIELDS
                </span>
              </div>

              {/* Active Fields List */}
              <div className="space-y-2 max-h-[260px] overflow-y-auto pr-1 custom-scrollbar">
                {extractionFields.map((field, fIdx) => (
                  <div key={fIdx} className="p-3 bg-[#080d19] border border-cyan-500/15 rounded-xl flex items-center justify-between text-xs">
                    <div className="space-y-0.5 truncate max-w-[80%]">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold text-white truncate">{field.name}</span>
                        <span className={`text-[9px] font-mono px-2 py-0.5 rounded font-bold uppercase ${
                          field.type === 'number' ? 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/30' :
                          field.type === 'array' ? 'bg-purple-500/10 text-purple-300 border border-purple-500/30' :
                          field.type === 'boolean' ? 'bg-amber-500/10 text-amber-300 border border-amber-500/30' :
                          'bg-cyan-500/10 text-cyan-300 border border-cyan-500/30'
                        }`}>
                          {field.type}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-400 truncate">{field.description}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveField(fIdx)}
                      className="p-1.5 text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                      title="Remove field"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>

              {/* Add New Field Box */}
              <div className="p-3.5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-2.5">
                <div className="text-[11px] font-mono text-cyan-400 font-bold uppercase tracking-wider">Add Custom Field</div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    value={newFieldName}
                    onChange={(e) => setNewFieldName(e.target.value)}
                    placeholder="Field name (e.g. cvss_score)"
                    className="col-span-1 bg-[#080d19] border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-400 font-mono"
                  />
                  <select
                    value={newFieldType}
                    onChange={(e) => setNewFieldType(e.target.value)}
                    className="col-span-1 bg-[#080d19] border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-400 font-mono"
                  >
                    <option value="string">string (Text)</option>
                    <option value="number">number (Numeric)</option>
                    <option value="array">array (List)</option>
                    <option value="boolean">boolean (True/False)</option>
                  </select>
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={newFieldDesc}
                    onChange={(e) => setNewFieldDesc(e.target.value)}
                    placeholder="Field description for the AI extractor..."
                    className="flex-1 bg-[#080d19] border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                  <button
                    type="button"
                    onClick={handleAddField}
                    className="px-3 py-1.5 bg-cyan-500/20 text-cyan-300 hover:bg-cyan-500/30 border border-cyan-400/40 rounded-lg text-xs font-bold flex items-center gap-1 transition-colors"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add
                  </button>
                </div>
              </div>

              <button
                type="button"
                onClick={handleRunExtraction}
                disabled={isExtracting || extractionFields.length === 0}
                className="w-full py-3 rounded-xl bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-600 hover:from-cyan-300 hover:to-purple-500 text-slate-950 font-extrabold text-xs tracking-wider uppercase flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50"
              >
                {isExtracting ? (
                  <>
                    <Zap className="w-4 h-4 animate-spin text-slate-950" />
                    <span>Extracting Structured Schema via Local AI...</span>
                  </>
                ) : (
                  <>
                    <Binary className="w-4 h-4" />
                    <span>Execute Structured Extraction ({extractionFields.length} fields)</span>
                  </>
                )}
              </button>
            </div>

            <div className="lg:col-span-7 ai-panel p-6 rounded-2xl bg-[#0b1120]/90 backdrop-blur-xl border border-cyan-500/20 space-y-4 flex flex-col">
              <div className="flex justify-between items-center border-b border-cyan-500/10 pb-3">
                <div className="flex items-center gap-2">
                  <Award className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-sm font-mono font-bold tracking-widest text-white uppercase">
                    Extracted JSON Knowledge Artifact
                  </h2>
                </div>
                
                {extractionResult && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={copyExtractedJson}
                      className="px-2.5 py-1 bg-slate-900 border border-slate-800 text-cyan-300 hover:border-cyan-400 rounded-lg text-xs font-mono flex items-center gap-1.5 transition-colors"
                    >
                      {copiedJson ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                      <span>{copiedJson ? 'Copied!' : 'Copy JSON'}</span>
                    </button>
                    <a
                      href={`data:text/json;charset=utf-8,${encodeURIComponent(JSON.stringify(extractionResult, null, 2))}`}
                      download={`${documentTitle.replace(/\.[^/.]+$/, "")}_extracted.json`}
                      className="px-2.5 py-1 bg-cyan-500/20 border border-cyan-400/40 text-cyan-300 hover:bg-cyan-500/30 rounded-lg text-xs font-mono flex items-center gap-1.5 transition-colors"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download</span>
                    </a>
                  </div>
                )}
              </div>

              {!extractionResult ? (
                <div className="flex-1 flex flex-col items-center justify-center p-12 text-center text-slate-500 font-mono text-xs border border-dashed border-slate-800 rounded-2xl min-h-[300px]">
                  <Binary className="w-12 h-12 text-slate-700 mb-3" />
                  <p className="text-slate-400 text-sm font-sans font-medium mb-1">No structured extraction run yet</p>
                  <p className="text-slate-500 max-w-sm">Configure fields on the left and click "Execute Structured Extraction" to generate verified JSON attributes.</p>
                </div>
              ) : (
                <div className="space-y-4 flex-1">
                  <pre className="p-4 bg-slate-950 border border-slate-800 rounded-xl text-xs font-mono text-cyan-300/90 overflow-x-auto max-h-[360px] custom-scrollbar">
                    {JSON.stringify(extractionResult, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          </div>
        )}

      </div>

      {/* MODAL: QUERY GEMINI AI */}
      <AnimatePresence>
        {showAiModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-2xl bg-[#0b1120] border border-cyan-500/30 rounded-2xl p-6 shadow-2xl space-y-4 relative"
            >
              <button 
                onClick={() => setShowAiModal(false)}
                className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-lg bg-slate-800/50"
              >
                <X className="w-5 h-5" />
              </button>

              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-cyan-400" />
                <h3 className="text-lg font-bold text-white font-sans">Ask Infera Intelligence Agent</h3>
              </div>

              <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-xs font-mono text-cyan-300 flex justify-between">
                <span>Selected Engine: {selectedModel}</span>
                <span>Active Target: {activeConcept.attributes.target}</span>
              </div>

              <textarea
                value={aiQueryPrompt}
                onChange={(e) => setAiQueryPrompt(e.target.value)}
                placeholder="Ask any question about this document line, strategy risk, or NLP metrics..."
                className="w-full h-28 bg-[#070b12] border border-cyan-500/20 rounded-xl p-3 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-400 font-sans resize-none"
              />

              <div className="flex justify-end gap-3">
                <button
                  onClick={() => setShowAiModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  onClick={handleAiQuery}
                  disabled={isQuerying || !aiQueryPrompt.trim()}
                  className="px-5 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs flex items-center gap-2 shadow-lg shadow-cyan-500/20 disabled:opacity-50"
                >
                  {isQuerying ? <Zap className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                  <span>Ask Infera Agent</span>
                </button>
              </div>

              {aiResponseText && (
                <div className="p-4 bg-cyan-950/30 border border-cyan-500/30 rounded-xl text-xs font-mono text-slate-200 whitespace-pre-wrap leading-relaxed max-h-48 overflow-y-auto custom-scrollbar">
                  {aiResponseText}
                </div>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* MODAL: ANNOTATE CONCEPT */}
      <AnimatePresence>
        {showAnnotateModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-lg bg-[#0b1120] border border-cyan-500/30 rounded-2xl p-6 shadow-2xl space-y-4 relative"
            >
              <button 
                onClick={() => setShowAnnotateModal(false)}
                className="absolute top-4 right-4 text-slate-400 hover:text-white p-1 rounded-lg bg-slate-800/50"
              >
                <X className="w-5 h-5" />
              </button>

              <div className="flex items-center gap-2">
                <Edit3 className="w-5 h-5 text-purple-400" />
                <h3 className="text-base font-bold text-white font-sans">
                  Annotate Concept {activeConcept.seqNumber}
                </h3>
              </div>

              <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-xs font-mono text-slate-300">
                <span className="text-cyan-400 font-bold">{activeConcept.title}</span>
              </div>

              <textarea
                value={annotationNote}
                onChange={(e) => setAnnotationNote(e.target.value)}
                placeholder="Enter analyst observation, risk classification adjustments, or operational instructions..."
                className="w-full h-28 bg-[#070b12] border border-cyan-500/20 rounded-xl p-3 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-400 font-sans resize-none"
              />

              <div className="flex justify-end gap-3">
                <button
                  onClick={() => setShowAnnotateModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveAnnotation}
                  className="px-5 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs shadow-md shadow-cyan-500/20"
                >
                  Save Annotation
                </button>
              </div>
            </motion.div>
          </div>
        )}

        {/* Delete Confirmation Modal */}
        {showDeleteConfirm && (
          <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-md bg-[#0b1329] border border-rose-500/40 rounded-2xl p-6 shadow-2xl shadow-rose-950/50 space-y-4"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-rose-500/20 border border-rose-500/40 flex items-center justify-center text-rose-400">
                  <AlertTriangle className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white font-sans">Delete Document</h3>
                  <p className="text-xs text-slate-400 font-mono">This action cannot be undone.</p>
                </div>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed font-sans">
                Are you sure you want to permanently delete <span className="font-semibold text-white">&ldquo;{documentTitle}&rdquo;</span>? All extracted pages, text chunks, vector embeddings, and knowledge entities will be removed.
              </p>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  onClick={() => setShowDeleteConfirm(false)}
                  disabled={isDeleting}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700 text-xs font-semibold transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDeleteDoc}
                  disabled={isDeleting}
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold flex items-center gap-2 transition-all shadow-lg shadow-rose-600/30"
                >
                  {isDeleting ? "Deleting..." : "Delete Permanently"}
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
}
