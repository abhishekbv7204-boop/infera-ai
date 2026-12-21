const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

function getAuthToken() {
  if (typeof window !== 'undefined') {
    const match = document.cookie.match(new RegExp('(^| )token=([^;]+)'));
    if (match && match[2] && match[2] !== 'undefined' && match[2] !== 'null') {
      return match[2];
    }
    const localToken = localStorage.getItem('token');
    if (localToken && localToken !== 'undefined' && localToken !== 'null') {
      return localToken;
    }
  }
  return null;
}

function getAuthHeaders(existingHeaders: any = {}) {
  const token = getAuthToken();
  if (token) {
    return {
      ...existingHeaders,
      'Authorization': `Bearer ${token}`
    };
  }
  return existingHeaders;
}

export function getApiUrl() {
  return API_URL;
}

export function getDocumentFileUrl(id: string) {
  return `${API_URL}/documents/${id}/file`;
}

export async function uploadDocumentsBatch(files: File[]) {
  try {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });
    
    const response = await fetch(`${API_URL}/documents/batch`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: response.statusText }));
      const msg = err.detail || err.error || err.message || (response.status === 401 ? "Session expired or not signed in. Please sign in." : "Batch upload failed.");
      return { success: false, documents: [], errors: [{ error: msg, detail: msg, status: response.status }] };
    }
    return response.json();
  } catch (error: any) {
    console.error("uploadDocumentsBatch network error:", error);
    return { success: false, documents: [], errors: [{ error: error.message || "Failed to transmit files to backend.", detail: error.message }] };
  }
}

export async function uploadDocument(file: File) {
  try {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch(`${API_URL}/documents/`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: response.statusText }));
      const msg = err.detail || err.error || err.message || (response.status === 401 ? "Session expired or not signed in. Please sign in." : "Upload failed.");
      return { success: false, error: { detail: msg, status: response.status } };
    }
    const resData = await response.json();
    // Normalize return so both res.id and res.data.id are accessible
    if (resData && resData.data && !resData.id) {
      return { ...resData.data, ...resData, id: resData.data.id };
    }
    return resData;
  } catch (error: any) {
    console.error("uploadDocument network error:", error);
    return { success: false, error: { detail: error.message || "Failed to transmit file to backend." } };
  }
}

export async function getDocument(id: string) {
  if (!id || id === 'undefined' || id === 'null') {
    return null;
  }
  try {
    const response = await fetch(`${API_URL}/documents/${id}`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) throw new Error("Document not found or unauthorized");
    return response.json();
  } catch (error: any) {
    console.warn(`getDocument error for id ${id}:`, error?.message || error);
    return null;
  }
}

export async function getDocumentStatus(id: string) {
  if (!id || id === 'undefined' || id === 'null') {
    return null;
  }
  try {
    const response = await fetch(`${API_URL}/documents/${id}/status`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return null;
    return response.json();
  } catch (error: any) {
    console.warn(`getDocumentStatus error for id ${id}:`, error?.message || error);
    return null;
  }
}

export async function retryDocumentProcessing(id: string) {
  if (!id || id === 'undefined' || id === 'null') {
    return null;
  }
  try {
    const response = await fetch(`${API_URL}/documents/${id}/retry`, {
      method: 'POST',
      headers: getAuthHeaders(),
    });
    if (!response.ok) return null;
    return response.json();
  } catch (error) {
    console.error(`retryDocumentProcessing error for id ${id}:`, error);
    return null;
  }
}

export async function getDocumentDetails(id: string) {
  if (!id || id === 'undefined' || id === 'null') {
    return null;
  }
  try {
    const response = await fetch(`${API_URL}/documents/${id}/details`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      const errData = await response.json().catch(() => ({ detail: "Failed to fetch details" }));
      console.warn(`getDocumentDetails response not ok for id ${id}:`, errData);
      return null;
    }
    return response.json();
  } catch (error: any) {
    console.warn(`getDocumentDetails error for id ${id}:`, error?.message || error);
    return null;
  }
}

export async function deleteDocument(id: string) {
  try {
    const response = await fetch(`${API_URL}/documents/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: response.statusText }));
      return { success: false, error: err?.detail || "Failed to delete document" };
    }
    return { success: true };
  } catch (error: any) {
    console.error(`deleteDocument error for id ${id}:`, error);
    return { success: false, error: error.message || "Failed to delete document" };
  }
}

export async function getDocumentStructure(id: string) {
  try {
    const response = await fetch(`${API_URL}/documents/${id}/structure`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: "Failed to load structure" }));
      return { success: false, error: err.detail };
    }
    return response.json();
  } catch (error: any) {
    console.error(`getDocumentStructure error for id ${id}:`, error);
    return { success: false, error: error.message };
  }
}

export async function getDocumentKnowledge(id: string) {
  try {
    const response = await fetch(`${API_URL}/documents/${id}/knowledge`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: "Failed to load knowledge" }));
      return { success: false, error: err.detail };
    }
    return response.json();
  } catch (error: any) {
    console.warn(`getDocumentKnowledge error for id ${id}:`, error);
    return { success: false, error: error.message };
  }
}

export async function extractSchema(payload: {
  document_id?: string;
  text?: string;
  preset?: string;
  custom_schema?: any;
}) {
  try {
    const response = await fetch(`${API_URL}/extract/schema`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload)
    });
    return response.json();
  } catch (error: any) {
    console.error("extractSchema error:", error);
    return { success: false, error: error.message };
  }
}

export async function extractTables(document_id: string, page_number?: number, output_format: string = "json") {
  try {
    const response = await fetch(`${API_URL}/extract/tables`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ document_id, page_number, output_format })
    });
    return response.json();
  } catch (error: any) {
    console.error("extractTables error:", error);
    return { success: false, error: error.message };
  }
}

export async function extractEntities(document_id?: string, text?: string, page_number?: number) {
  try {
    const response = await fetch(`${API_URL}/extract/entities`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ document_id, text, page_number })
    });
    return response.json();
  } catch (error: any) {
    console.error("extractEntities error:", error);
    return { success: false, error: error.message };
  }
}

export async function getPresetSchemas() {
  try {
    const response = await fetch(`${API_URL}/extract/schemas/presets`, {
      headers: getAuthHeaders()
    });
    return response.json();
  } catch (error: any) {
    console.error("getPresetSchemas error:", error);
    return { success: false, error: error.message };
  }
}

export async function verifyOcrModels(params: {
  file?: File;
  document_id?: string;
  document_type?: string;
}) {
  try {
    const formData = new FormData();
    if (params.file) formData.append("file", params.file);
    if (params.document_id) formData.append("document_id", params.document_id);
    if (params.document_type) formData.append("document_type", params.document_type);

    const response = await fetch(`${API_URL}/ocr/verify`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: formData,
    });
    return response.json();
  } catch (error: any) {
    console.error("verifyOcrModels error:", error);
    return { success: false, error: error.message };
  }
}

export async function analyzePrescription(params: {
  file?: File;
  document_id?: string;
}) {
  try {
    const formData = new FormData();
    if (params.file) formData.append("file", params.file);
    if (params.document_id) formData.append("document_id", params.document_id);

    const response = await fetch(`${API_URL}/ocr/prescriptions/analyze`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: formData,
    });
    return response.json();
  } catch (error: any) {
    console.error("analyzePrescription error:", error);
    return { success: false, error: error.message };
  }
}

export async function getDocumentAnalysis(documentId: string, forceRefresh = false) {
  try {
    const response = await fetch(`${API_URL}/documents/${documentId}/analysis${forceRefresh ? '?force_refresh=true' : ''}`, {
      headers: getAuthHeaders(),
    });
    return response.json();
  } catch (error: any) {
    console.warn(`getDocumentAnalysis error for ${documentId}:`, error?.message || error);
    return { success: false, error: error.message };
  }
}

export async function submitHumanVerification(
  documentId: string,
  payload: {
    is_approved: boolean;
    reviewer_notes?: string;
    override_fields?: any;
  }
) {
  try {
    const response = await fetch(`${API_URL}/ocr/documents/${documentId}/clinical-verification`, {
      method: "POST",
      headers: getAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(payload),
    });
    return response.json();
  } catch (error: any) {
    console.error(`submitHumanVerification error for ${documentId}:`, error);
    return { success: false, error: error.message };
  }
}

export async function getDocuments() {
  try {
    const response = await fetch(`${API_URL}/documents/`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) {
      console.warn("getDocuments failed with status:", response.status);
      return [];
    }
    const data = await response.json();
    return Array.isArray(data) ? data : (data?.data || []);
  } catch (error: any) {
    console.warn("getDocuments network error:", error?.message || error);
    return [];
  }
}

export async function askQuestion(query: string, documentIds?: string[]) {
  try {
    const response = await fetch(`${API_URL}/query/`, {
      method: 'POST',
      headers: getAuthHeaders({
        'Content-Type': 'application/json',
      }),
      body: JSON.stringify({
        query,
        document_ids: documentIds,
      }),
    });
    return response.json();
  } catch (error: any) {
    console.error("askQuestion error:", error);
    return { answer: "Unable to process query due to network error.", evidence: [] };
  }
}

async function handleSSEStream(
  url: string,
  body: any,
  onChunk: (chunk: string) => void,
  onStart?: (evidence: any[]) => void,
  onDone?: (data: { answer: string; status: string; evidence: any[] }) => void,
  onError?: (error: string) => void,
  signal?: AbortSignal
): Promise<void> {
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: getAuthHeaders({
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      }),
      body: JSON.stringify(body),
      signal,
    });

    if (!response.ok) {
      const errJson = await response.json().catch(() => ({ detail: response.statusText }));
      const msg = errJson.detail || `Server returned ${response.status}`;
      if (onError) onError(msg);
      return;
    }

    if (!response.body) {
      if (onError) onError("No response body available for streaming");
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith('data: ')) {
          try {
            const data = JSON.parse(trimmed.slice(6));
            if (data.event === 'start' && onStart) {
              onStart(data.evidence || []);
            } else if (data.event === 'chunk' && onChunk) {
              onChunk(data.text || '');
            } else if (data.event === 'done' && onDone) {
              onDone(data);
            } else if (data.event === 'error' && onError) {
              onError(data.message || 'Stream generation error');
            }
          } catch (e) {
            // ignore partial line JSON parse
          }
        }
      }
    }
  } catch (err: any) {
    if (signal?.aborted) return;
    console.error("SSE stream error:", err);
    if (onError) onError(err.message || "Network error during streaming");
  }
}

export async function streamAskQuestion(
  query: string,
  documentIds?: string[],
  onChunk: (chunk: string) => void = () => {},
  onStart?: (evidence: any[]) => void,
  onDone?: (data: { answer: string; status: string; evidence: any[] }) => void,
  onError?: (error: string) => void,
  signal?: AbortSignal
): Promise<void> {
  return handleSSEStream(
    `${API_URL}/query/stream`,
    { query, document_ids: documentIds },
    onChunk,
    onStart,
    onDone,
    onError,
    signal
  );
}

export async function streamMessageToConversation(
  convId: string,
  content: string,
  attachments: any[] = [],
  onChunk: (chunk: string) => void = () => {},
  onStart?: (evidence: any[]) => void,
  onDone?: (data: { answer: string; status: string; evidence: any[]; suggested_chips?: string[] }) => void,
  onError?: (error: string) => void,
  signal?: AbortSignal
): Promise<void> {
  return handleSSEStream(
    `${API_URL}/conversations/${convId}/messages/stream`,
    { content, attachments },
    onChunk,
    onStart,
    onDone,
    onError,
    signal
  );
}

export async function getCurrentUser() {
  try {
    const response = await fetch(`${API_URL}/auth/me`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return null;
    return response.json();
  } catch (error) {
    return null;
  }
}

export async function getCollections() {
  try {
    const response = await fetch(`${API_URL}/collections/`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return [];
    const data = await response.json();
    return Array.isArray(data) ? data : (data?.data || []);
  } catch (error) {
    console.error("getCollections error:", error);
    return [];
  }
}

export async function createCollection(name: string, description?: string) {
  try {
    const response = await fetch(`${API_URL}/collections/`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ name, description }),
    });
    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || "Failed to create collection");
    }
    return response.json();
  } catch (error: any) {
    console.error("createCollection error:", error);
    throw error;
  }
}

export async function getCollectionDetails(id: string) {
  try {
    const response = await fetch(`${API_URL}/collections/${id}`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return null;
    const res = await response.json();
    return res.data;
  } catch (error) {
    console.error("getCollectionDetails error:", error);
    return null;
  }
}

export async function deleteCollection(id: string) {
  try {
    const response = await fetch(`${API_URL}/collections/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    return response.ok;
  } catch (error) {
    console.error("deleteCollection error:", error);
    return false;
  }
}

export async function addDocumentToCollection(collectionId: string, documentId: string) {
  try {
    const response = await fetch(`${API_URL}/collections/${collectionId}/documents/${documentId}`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    return response.json();
  } catch (error) {
    console.error("addDocumentToCollection error:", error);
    return { success: false };
  }
}

export async function removeDocumentFromCollection(collectionId: string, documentId: string) {
  try {
    const response = await fetch(`${API_URL}/collections/${collectionId}/documents/${documentId}`, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    return response.json();
  } catch (error) {
    console.error("removeDocumentFromCollection error:", error);
    return { success: false };
  }
}

export async function extractStructuredData(documentId: string, fields: Array<{ name: string; description: string; type: string }>) {
  try {
    const response = await fetch(`${API_URL}/extract/`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ document_id: documentId, fields }),
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: "Extraction failed" }));
      throw new Error(err.detail || "Extraction failed");
    }
    return response.json();
  } catch (error: any) {
    console.error("extractStructuredData error:", error);
    throw error;
  }
}

export async function compareDocuments(documentIds: string[]) {
  try {
    const response = await fetch(`${API_URL}/compare/`, {
      method: 'POST',
      headers: getAuthHeaders({
        'Content-Type': 'application/json',
      }),
      body: JSON.stringify({
        document_ids: documentIds,
      }),
    });
    return response.json();
  } catch (error: any) {
    console.error("compareDocuments error:", error);
    return { success: false, error: { detail: "Network error during document comparison." } };
  }
}

export async function createConversation(documentIdOrIds?: string | string[], title: string = 'New Conversation') {
  try {
    const payload: any = { title };
    if (Array.isArray(documentIdOrIds)) {
      payload.document_ids = documentIdOrIds;
      if (documentIdOrIds.length > 0) payload.document_id = documentIdOrIds[0];
    } else if (documentIdOrIds) {
      payload.document_id = documentIdOrIds;
      payload.document_ids = [documentIdOrIds];
    }

    const response = await fetch(`${API_URL}/conversations/`, {
      method: 'POST',
      headers: getAuthHeaders({
        'Content-Type': 'application/json',
      }),
      body: JSON.stringify(payload),
    });
    return response.json();
  } catch (error: any) {
    console.error("createConversation error:", error);
    return { id: `conv_${Date.now()}`, title: 'New Conversation', document_ids: [] };
  }
}

export async function attachDocumentsToConversation(convId: string, documentIds: string[]) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}/documents`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ document_ids: documentIds }),
    });
    return response.json();
  } catch (error: any) {
    console.error("attachDocumentsToConversation error:", error);
    return { success: false };
  }
}

export async function detachDocumentFromConversation(convId: string, documentId: string) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}/documents/${documentId}`, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    });
    return response.json();
  } catch (error: any) {
    console.error("detachDocumentFromConversation error:", error);
    return { success: false };
  }
}

export async function updateConversationTitle(convId: string, title: string) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}`, {
      method: 'PATCH',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ title }),
    });
    return response.json();
  } catch (error: any) {
    console.error("updateConversationTitle error:", error);
    return { success: false };
  }
}

export async function deleteConversation(convId: string) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}`, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    });
    return response.json();
  } catch (error: any) {
    console.error("deleteConversation error:", error);
    return { success: false };
  }
}

export async function generateProactiveSummary(convId: string, documentIds?: string[]) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}/proactive-summary`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ document_ids: documentIds || [] }),
    });
    if (!response.ok) return null;
    return response.json();
  } catch (error: any) {
    console.error("generateProactiveSummary error:", error);
    return null;
  }
}

export async function getConversationMessages(convId: string) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}/messages`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return [];
    return response.json();
  } catch (error) {
    console.error("getConversationMessages error:", error);
    return [];
  }
}

export async function sendMessageToConversation(convId: string, content: string, attachments: any[] = []) {
  try {
    const response = await fetch(`${API_URL}/conversations/${convId}/messages`, {
      method: 'POST',
      headers: getAuthHeaders({
        'Content-Type': 'application/json',
      }),
      body: JSON.stringify({
        content,
        attachments
      }),
    });
    return response.json();
  } catch (error: any) {
    console.error("sendMessageToConversation error:", error);
    return { answer: "Network error sending message.", evidence: [] };
  }
}

export async function fetchConversations() {
  try {
    const response = await fetch(`${API_URL}/conversations/`, {
      headers: getAuthHeaders()
    });
    if (!response.ok) return [];
    const data = await response.json();
    return Array.isArray(data) ? data : (data?.data || []);
  } catch (error) {
    console.error("fetchConversations error:", error);
    return [];
  }
}

export async function getOllamaStatus() {
  try {
    const response = await fetch(`${API_URL}/ollama/status`);
    return response.json();
  } catch (error) {
    return { online: false, available_models: [] };
  }
}

export async function getOllamaGraph(text: string, documentTitle?: string) {
  try {
    const response = await fetch(`${API_URL}/ollama/graph`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ text, document_title: documentTitle || "Document" })
    });
    return response.json();
  } catch (error) {
    return { success: false };
  }
}

export async function getOllamaLens(text: string, lensType: string) {
  try {
    const response = await fetch(`${API_URL}/ollama/lens`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ text, lens_type: lensType })
    });
    return response.json();
  } catch (error) {
    return { success: false };
  }
}

export async function getOllamaDebate(text: string, documentTitle?: string) {
  try {
    const response = await fetch(`${API_URL}/ollama/debate`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ text, document_title: documentTitle || "Document" })
    });
    return response.json();
  } catch (error) {
    return { success: false };
  }
}

export async function configureGemini(apiKey: string, model: string = "gemini-1.5-flash") {
  try {
    const response = await fetch(`${API_URL}/ollama/configure-gemini`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ api_key: apiKey, model })
    });
    return response.json();
  } catch (error) {
    return { success: false };
  }
}

export interface ConceptAttribute {
  key: string;
  value: string;
}

export interface ConceptCitation {
  page: number;
  section: string;
}

export interface YouTubeRecommendation {
  title: string;
  channel: string;
  duration: string;
  thumbnail: string;
  url: string;
}

export interface WebResource {
  title: string;
  domain: string;
  snippet: string;
  url: string;
}

export interface EvidenceQuote {
  quote: string;
  page: number;
  section: string;
}

export interface ConceptAnalysisResponse {
  concept_title: string;
  explanation: string;
  risk_or_significance: string;
  attributes: ConceptAttribute[];
  citations: ConceptCitation[];
  evidence_quotes?: EvidenceQuote[];
  status: 'SUPPORTED' | 'PARTIALLY_SUPPORTED' | 'INSUFFICIENT_EVIDENCE' | string;
  search_queries: string[];
  youtube_recommendations: YouTubeRecommendation[];
  web_resources: WebResource[];
}

export async function exploreConcept(
  documentId: string,
  selectedText: string,
  chunkId?: string
): Promise<ConceptAnalysisResponse | null> {
  try {
    const response = await fetch(`${API_URL}/documents/${documentId}/explore-concept`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({
        selected_text: selectedText,
        chunk_id: chunkId || null,
      }),
    });
    if (!response.ok) {
      console.warn('exploreConcept notice:', response.statusText);
      return null;
    }
    return response.json();
  } catch (error) {
    console.warn('exploreConcept network notice:', error);
    return null;
  }
}

// --- OCR & Visual Evidence APIs ---
export interface OCRRegionData {
  id: string;
  document_id: string;
  page_number: number;
  text: string;
  region_type: string;
  confidence: number;
  x: number;
  y: number;
  width: number;
  height: number;
  metadata?: Record<string, any>;
}

export async function getOCRRegions(documentId: string, pageNumber?: number): Promise<OCRRegionData[]> {
  try {
    const url = pageNumber 
      ? `${API_URL}/ocr/documents/${documentId}/regions?page_number=${pageNumber}`
      : `${API_URL}/ocr/documents/${documentId}/regions`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  } catch (err: any) {
    console.warn("getOCRRegions error:", err?.message || err);
    return [];
  }
}

export async function askVisualEvidence(documentId: string, question: string, pageNumber: number = 1) {
  try {
    const res = await fetch(`${API_URL}/ocr/documents/${documentId}/ask`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ question, page_number: pageNumber })
    });
    if (!res.ok) throw new Error("Visual QA failed");
    return res.json();
  } catch (err) {
    console.error("askVisualEvidence error:", err);
    return null;
  }
}

export interface PreprocessingOptions {
  remove_shadows?: boolean;
  enhance_contrast?: boolean;
  deskew?: boolean;
  denoise?: boolean;
  sharpen?: boolean;
  binarize?: boolean;
  auto_crop?: boolean;
}

export interface ImageQualityReport {
  overall_score: number;
  quality_grade: string;
  is_blurry: boolean;
  blur_score: number;
  is_low_res: boolean;
  resolution_megapixels: number;
  width: number;
  height: number;
  has_uneven_lighting: boolean;
  lighting_variance: number;
  has_shadows: boolean;
  shadow_coverage_pct: number;
  is_overexposed: boolean;
  is_underexposed: boolean;
  is_rotated: boolean;
  estimated_skew_angle: number;
  is_border_cut: boolean;
  has_excessive_noise: boolean;
  noise_sigma: number;
  issues: string[];
  recommendations: string[];
}

export interface DocumentClassificationResult {
  category: string;
  confidence: number;
  rationale: string;
  sub_category?: string;
  is_medical?: boolean;
  is_handwritten?: boolean;
  has_tabular_data?: boolean;
}

export const DOCUMENT_CATEGORIES = [
  { id: 'medical_prescription', label: 'Medical Prescription', icon: 'Pill', color: 'text-rose-400 border-rose-500/40 bg-rose-500/10' },
  { id: 'medical_report', label: 'Medical Report', icon: 'Activity', color: 'text-red-400 border-red-500/40 bg-red-500/10' },
  { id: 'handwritten_notes', label: 'Handwritten Notes', icon: 'PenTool', color: 'text-amber-400 border-amber-500/40 bg-amber-500/10' },
  { id: 'printed_document', label: 'Printed Document', icon: 'FileText', color: 'text-blue-400 border-blue-500/40 bg-blue-500/10' },
  { id: 'invoice', label: 'Invoice', icon: 'Receipt', color: 'text-emerald-400 border-emerald-500/40 bg-emerald-500/10' },
  { id: 'receipt', label: 'Receipt', icon: 'CreditCard', color: 'text-teal-400 border-teal-500/40 bg-teal-500/10' },
  { id: 'identity_document', label: 'Identity Document', icon: 'Shield', color: 'text-indigo-400 border-indigo-500/40 bg-indigo-500/10' },
  { id: 'table_document', label: 'Table / Grid', icon: 'Grid', color: 'text-cyan-400 border-cyan-500/40 bg-cyan-500/10' },
  { id: 'chart_document', label: 'Chart / Graph', icon: 'BarChart2', color: 'text-violet-400 border-violet-500/40 bg-violet-500/10' },
  { id: 'technical_diagram', label: 'Technical Diagram', icon: 'Cpu', color: 'text-purple-400 border-purple-500/40 bg-purple-500/10' },
  { id: 'general_text_image', label: 'General Text Image', icon: 'Image', color: 'text-slate-400 border-slate-500/40 bg-slate-500/10' },
];

export async function analyzeImageQuality(file: File): Promise<ImageQualityReport | null> {
  try {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_URL}/ocr/quality`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    if (!res.ok) throw new Error("Image quality analysis failed");
    return res.json();
  } catch (err) {
    console.warn("analyzeImageQuality error:", err);
    return null;
  }
}

export async function classifyDocumentImage(file: File): Promise<DocumentClassificationResult | null> {
  try {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_URL}/ocr/classify`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    if (!res.ok) throw new Error("Document classification failed");
    return res.json();
  } catch (err) {
    console.warn("classifyDocumentImage error:", err);
    return null;
  }
}

export async function updateDocumentCategory(
  documentId: string, 
  category: string, 
  confidence: number = 1.0, 
  rationale: string = "User manual category selection"
) {
  try {
    const res = await fetch(`${API_URL}/documents/${documentId}/classification`, {
      method: 'PATCH',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ category, confidence, rationale })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Failed to update document category");
    }
    return res.json();
  } catch (err) {
    console.error("updateDocumentCategory error:", err);
    throw err;
  }
}

export async function preprocessImageWithVariants(file: File, options?: PreprocessingOptions) {
  try {
    const formData = new FormData();
    formData.append('file', file);

    const params = new URLSearchParams();
    params.append('generate_variants', 'true');
    if (options) {
      if (options.remove_shadows !== undefined) params.append('remove_shadows', String(options.remove_shadows));
      if (options.enhance_contrast !== undefined) params.append('enhance_contrast', String(options.enhance_contrast));
      if (options.deskew !== undefined) params.append('deskew', String(options.deskew));
      if (options.denoise !== undefined) params.append('denoise', String(options.denoise));
      if (options.sharpen !== undefined) params.append('sharpen', String(options.sharpen));
      if (options.binarize !== undefined) params.append('binarize', String(options.binarize));
      if (options.auto_crop !== undefined) params.append('auto_crop', String(options.auto_crop));
    }

    const res = await fetch(`${API_URL}/ocr/preprocess?${params.toString()}`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    if (!res.ok) throw new Error("Preprocessing variants failed");
    return res.json();
  } catch (err) {
    console.error("preprocessImageWithVariants error:", err);
    return null;
  }
}

export async function checkOCRHealth() {
  try {
    const res = await fetch(`${API_URL}/ocr/health`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) return { status: 'degraded' };
    return res.json();
  } catch (err) {
    return { status: 'offline' };
  }
}

export async function preprocessPrescriptionImage(file: File, options?: PreprocessingOptions) {
  try {
    const formData = new FormData();
    formData.append('file', file);

    const params = new URLSearchParams();
    if (options) {
      if (options.remove_shadows !== undefined) params.append('remove_shadows', String(options.remove_shadows));
      if (options.enhance_contrast !== undefined) params.append('enhance_contrast', String(options.enhance_contrast));
      if (options.deskew !== undefined) params.append('deskew', String(options.deskew));
      if (options.denoise !== undefined) params.append('denoise', String(options.denoise));
      if (options.sharpen !== undefined) params.append('sharpen', String(options.sharpen));
      if (options.binarize !== undefined) params.append('binarize', String(options.binarize));
      if (options.auto_crop !== undefined) params.append('auto_crop', String(options.auto_crop));
    }

    const res = await fetch(`${API_URL}/ocr/preprocess?${params.toString()}`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    if (!res.ok) throw new Error("Preprocessing failed");
    return res.json();
  } catch (err) {
    console.error("preprocessPrescriptionImage error:", err);
    return null;
  }
}

export function getPreprocessedDocumentImageUrl(documentId: string): string {
  return `${API_URL}/ocr/documents/${documentId}/preprocessed`;
}

// --- Learning Agent APIs ---
export interface QuizQuestion {
  id: string;
  question: string;
  options: string[];
  correct_index: number;
  explanation?: string;
  user_selected_index?: number;
  is_correct?: boolean;
}

export interface LearningSessionData {
  id: string;
  user_id: string;
  document_id?: string;
  title: string;
  difficulty: string;
  summary?: string;
  simple_explanation?: string;
  deep_dive?: string;
  key_terms?: Array<{ term: string; definition: string }>;
  real_world_examples?: string[];
  learning_sequence?: string[];
  created_at: string;
  quizzes: QuizQuestion[];
}

export async function createLearningSession(payload: {
  document_id?: string;
  custom_text?: string;
  difficulty?: string;
  topic_hint?: string;
}): Promise<LearningSessionData | null> {
  try {
    const res = await fetch(`${API_URL}/learning/create`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("Failed to create learning session");
    return res.json();
  } catch (err) {
    console.error("createLearningSession error:", err);
    return null;
  }
}

export async function getLearningSessions(documentId?: string): Promise<LearningSessionData[]> {
  try {
    const url = documentId
      ? `${API_URL}/learning/sessions?document_id=${documentId}`
      : `${API_URL}/learning/sessions`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  } catch (err) {
    console.error("getLearningSessions error:", err);
    return [];
  }
}

export async function getLearningSession(sessionId: string): Promise<LearningSessionData | null> {
  try {
    const res = await fetch(`${API_URL}/learning/sessions/${sessionId}`, { headers: getAuthHeaders() });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    console.error("getLearningSession error:", err);
    return null;
  }
}

export async function submitQuizAnswer(sessionId: string, quizId: string, selectedIndex: number) {
  try {
    const res = await fetch(`${API_URL}/learning/sessions/${sessionId}/quizzes/${quizId}/submit`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ selected_index: selectedIndex })
    });
    if (!res.ok) throw new Error("Failed to submit quiz answer");
    return res.json();
  } catch (err) {
    console.error("submitQuizAnswer error:", err);
    return null;
  }
}

// --- Research & YouTube APIs ---
export interface VideoRecommendation {
  title: string;
  url: string;
  thumbnail_url?: string;
  channel?: string;
  duration?: string;
  relevance_explanation?: string;
  difficulty?: string;
}

export async function searchResearchVideos(topic: string, documentId?: string, difficulty: string = "all"): Promise<VideoRecommendation[]> {
  try {
    let url = `${API_URL}/research/videos?topic=${encodeURIComponent(topic)}&difficulty=${difficulty}`;
    if (documentId) url += `&document_id=${documentId}`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  } catch (err) {
    console.error("searchResearchVideos error:", err);
    return [];
  }
}

export async function getResearchStatus() {
  try {
    const res = await fetch(`${API_URL}/research/status`);
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    return null;
  }
}

// --- Video Studio APIs ---
export interface VideoSceneData {
  id: string;
  scene_order: number;
  scene_type: string;
  title: string;
  narration: string;
  on_screen_text?: string[];
  visual_description?: string;
  visual_type?: string;
  visual_svg?: string;
  duration: number;
  asset_url?: string;
}

export interface VideoJobData {
  id: string;
  user_id: string;
  document_id?: string;
  title: string;
  topic: string;
  requested_duration: number;
  difficulty: string;
  visual_style: string;
  status: string;
  progress: number;
  error_message?: string;
  script_text?: string;
  video_url?: string;
  thumbnail_url?: string;
  created_at: string;
  scenes: VideoSceneData[];
}

export async function createVideoJob(payload: {
  topic: string;
  document_id?: string;
  requested_duration?: number;
  difficulty?: string;
  visual_style?: string;
}) {
  try {
    const res = await fetch(`${API_URL}/videos/create`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("Failed to create video job");
    return res.json();
  } catch (err) {
    console.error("createVideoJob error:", err);
    return null;
  }
}

export async function getVideoJobs(): Promise<VideoJobData[]> {
  try {
    const res = await fetch(`${API_URL}/videos/`, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  } catch (err) {
    console.error("getVideoJobs error:", err);
    return [];
  }
}

export async function getVideoJob(videoId: string): Promise<VideoJobData | null> {
  try {
    const res = await fetch(`${API_URL}/videos/${videoId}`, { headers: getAuthHeaders() });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    console.error("getVideoJob error:", err);
    return null;
  }
}

export async function getVideoStatus(videoId: string) {
  try {
    const res = await fetch(`${API_URL}/videos/${videoId}/status`, { headers: getAuthHeaders() });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    return null;
  }
}

export async function cancelVideoJob(videoId: string) {
  try {
    const res = await fetch(`${API_URL}/videos/${videoId}/cancel`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    return res.json();
  } catch (err) {
    return null;
  }
}

export async function exportVideoMp4(videoId: string) {
  try {
    const res = await fetch(`${API_URL}/videos/${videoId}/export-mp4`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    return res.json();
  } catch (err) {
    return { success: false, status: 'ERROR', message: String(err) };
  }
}

export function getVideoMp4Url(videoId: string) {
  return `${API_URL}/videos/${videoId}/mp4`;
}

export interface TopicData {
  id: string;
  topic_id: string;
  title: string;
  module: string;
  order: number;
  start_page: number;
  end_page: number;
  page_range: string;
  source_chunk_count: number;
  summary?: string;
  prerequisites: string[];
  related_topics: string[];
  difficulty: string;
  estimated_learning_time: string;
  visual_type: string;
  is_validated: boolean;
  evidence_snippet?: string;
}

export interface DocumentTopicsData {
  document_id: string;
  course_title: string;
  source_file: string;
  page_count: number;
  total_topics: number;
  modules: Record<string, TopicData[]>;
  learning_path: Array<{
    step: number;
    topic_id: string;
    title: string;
    module: string;
    page_range: string;
    visual_type: string;
  }>;
  topics: TopicData[];
}

export interface TopicYouTubeRecommendation {
  id: string;
  title: string;
  url: string;
  thumbnail_url?: string;
  channel?: string;
  duration?: string;
  category: string;
  relevance_explanation?: string;
  why_recommended: string[];
}

export interface TopicYouTubeResponse {
  document_id: string;
  topic_id: string;
  topic_title: string;
  module: string;
  page_range: string;
  categories: {
    LEARN_THIS: TopicYouTubeRecommendation[];
    BEFORE_THIS: TopicYouTubeRecommendation[];
    GO_DEEPER: TopicYouTubeRecommendation[];
    NEXT_TOPIC: TopicYouTubeRecommendation[];
  };
  total_recommendations: number;
}

export async function getDocumentTopics(documentId: string, forceRefresh = false): Promise<DocumentTopicsData | null> {
  try {
    const res = await fetch(`${API_URL}/documents/${documentId}/topics${forceRefresh ? '?force_refresh=true' : ''}`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    console.warn("getDocumentTopics error:", err);
    return null;
  }
}

export async function forceExtractTopics(documentId: string): Promise<DocumentTopicsData | null> {
  try {
    const res = await fetch(`${API_URL}/documents/${documentId}/extract-topics`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    console.error("forceExtractTopics error:", err);
    return null;
  }
}

export async function getTopicYouTubeRecommendations(documentId: string, topicId: string): Promise<TopicYouTubeResponse | null> {
  try {
    const res = await fetch(`${API_URL}/documents/${documentId}/topics/${topicId}/recommendations`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) return null;
    return res.json();
  } catch (err) {
    console.error("getTopicYouTubeRecommendations error:", err);
    return null;
  }
}

export async function generateTopicVideo(topicId: string, duration = 60, visualStyle = "cosmic_dark") {
  try {
    const res = await fetch(`${API_URL}/videos/topics/${topicId}/generate`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ requested_duration: duration, visual_style: visualStyle })
    });
    if (!res.ok) throw new Error("Failed to generate topic video");
    return res.json();
  } catch (err) {
    console.error("generateTopicVideo error:", err);
    return null;
  }
}

export async function generateCourseVideo(documentId: string, duration = 180, visualStyle = "cosmic_dark") {
  try {
    const res = await fetch(`${API_URL}/videos/create`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({
        document_id: documentId,
        topic: "Complete Syllabus & Module Walkthrough",
        requested_duration: duration,
        visual_style: visualStyle,
        difficulty: "intermediate"
      })
    });
    if (!res.ok) throw new Error("Failed to generate course video");
    return res.json();
  } catch (err) {
    console.error("generateCourseVideo error:", err);
    return null;
  }
}

// --- VIVA ORAL EXAM SIMULATOR ---
export async function startVivaSession(documentId: string, difficulty: string = "external_examiner", totalRounds: number = 5) {
  const res = await fetch(`${API_URL}/viva/start`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ document_id: documentId, difficulty, total_rounds: totalRounds })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to start viva session');
  }
  return res.json();
}

export async function evaluateVivaRound(sessionId: string, round: number, userAnswer: string) {
  const res = await fetch(`${API_URL}/viva/evaluate`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ session_id: sessionId, round, user_answer: userAnswer })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to evaluate viva round');
  }
  return res.json();
}

export async function finishVivaSession(sessionId: string) {
  const res = await fetch(`${API_URL}/viva/finish`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ session_id: sessionId })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to finish viva session');
  }
  return res.json();
}

// --- EXAM REVISION & FORMULA CHEATSHEET ---
export async function getExamCheatsheet(documentId: string) {
  const res = await fetch(`${API_URL}/cheatsheet/${documentId}`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to generate exam cheatsheet');
  }
  return res.json();
}

// --- AI IMAGE GENERATION (DALL-E / GEMINI STYLE) ---
export async function generateAIImage(prompt: string, style: string = "technical_diagram", width: number = 1024, height: number = 1024) {
  const res = await fetch(`${API_URL}/images/generate`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ prompt, style, width, height })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to generate image');
  }
  return res.json();
}

// --- PHASE 5: REAL-TIME DASHBOARD METRICS & OCR WORKSPACE ---

export interface DashboardOverviewStats {
  success: boolean;
  total_documents: number;
  ready_documents: number;
  failed_documents: number;
  processing_documents: number;
  verification_required_count: number;
  average_quality_score: number;
  average_processing_time_sec: number;
  document_categories: Record<string, number>;
  ocr_model_usage: Record<string, number>;
  recent_activity: Array<{
    id: string;
    name: string;
    status: string;
    document_type: string;
    page_count: number;
    quality_score?: number | null;
    created_at?: string | null;
    error_message?: string | null;
  }>;
}

export async function getDashboardStats(): Promise<DashboardOverviewStats> {
  const res = await fetch(`${API_URL}/documents/stats/overview`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to fetch dashboard stats');
  }
  return res.json();
}

export function getDocumentPageImageUrl(documentId: string, pageNumber: number = 1): string {
  return `${API_URL}/documents/${documentId}/pages/${pageNumber}/image`;
}

export interface OCRCorrectionPayload {
  region_id?: string;
  page_number: number;
  original_text: string;
  corrected_text: string;
  reviewer_role?: string;
  notes?: string;
}

export async function saveOCRCorrection(documentId: string, payload: OCRCorrectionPayload) {
  const res = await fetch(`${API_URL}/ocr/documents/${documentId}/corrections`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to save OCR correction');
  }
  return res.json();
}

export async function getOCRCorrections(documentId: string) {
  const res = await fetch(`${API_URL}/ocr/documents/${documentId}/corrections`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to fetch OCR corrections');
  }
  return res.json();
}

// ==========================================
// Phase 6: Live Intelligence Trace Telemetry
// ==========================================

export interface TraceStageInfo {
  stage_id: number;
  stage_name: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
  started_at?: number;
  completed_at?: number;
  duration_ms?: number;
  model_name?: string;
  confidence?: number;
  warning?: string;
  error?: string;
  metrics?: Record<string, any>;
  output_summary?: Record<string, any>;
}

export interface LiveTraceSnapshot {
  trace_title: string;
  document_id: string;
  stages_count: number;
  stages: TraceStageInfo[];
}

export async function getLiveTrace(documentId: string): Promise<LiveTraceSnapshot> {
  const res = await fetch(`${API_URL}/ocr/trace/${documentId}`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to fetch live trace');
  }
  return res.json();
}

export function getTraceStreamUrl(documentId: string): string {
  return `${API_URL}/ocr/trace/${documentId}/stream`;
}

// ==========================================
// Phase 5 & 8: AI Model Training Studio
// ==========================================

export interface HardwareStatus {
  cuda_available: boolean;
  cuda_device_name?: string;
  cuda_device_count?: number;
  vram_allocated_gb?: number;
  vram_total_gb?: number;
  cpu_count: number;
  ram_total_gb: number;
  ram_available_gb: number;
  recommended_batch_size: number;
}

export interface TrainingDatasetInfo {
  id: string;
  name: string;
  description?: string;
  target_model_type: string;
  language_script: string;
  created_at: string;
  sample_count: number;
  annotated_sample_count: number;
  train_count: number;
  val_count: number;
  test_count: number;
}

export async function getHardwareStatus(): Promise<HardwareStatus> {
  const res = await fetch(`${API_URL}/training/hardware`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch hardware status');
  return res.json();
}

export async function listDatasets(): Promise<TrainingDatasetInfo[]> {
  const res = await fetch(`${API_URL}/training/datasets`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch training datasets');
  return res.json();
}

export async function createDataset(payload: {
  name: string;
  description?: string;
  target_model_type: string;
  language_script?: string;
}): Promise<TrainingDatasetInfo> {
  const res = await fetch(`${API_URL}/training/datasets`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to create dataset');
  }
  return res.json();
}

export async function getDataset(datasetId: string): Promise<any> {
  const res = await fetch(`${API_URL}/training/datasets/${datasetId}`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch dataset');
  return res.json();
}

export async function uploadDatasetSample(
  datasetId: string,
  file: File,
  groundTruthText?: string,
  isMedicineName: boolean = false,
  isDosage: boolean = false
): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  if (groundTruthText) formData.append('ground_truth_text', groundTruthText);
  formData.append('is_medicine_name', String(isMedicineName));
  formData.append('is_dosage', String(isDosage));

  const res = await fetch(`${API_URL}/training/datasets/${datasetId}/samples`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to upload dataset sample');
  }
  return res.json();
}

export async function generateDatasetSplits(
  datasetId: string,
  valRatio: number = 0.15,
  testRatio: number = 0.15
): Promise<any> {
  const res = await fetch(`${API_URL}/training/datasets/${datasetId}/splits?val_ratio=${valRatio}&test_ratio=${testRatio}`, {
    method: 'POST',
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to generate splits');
  return res.json();
}

export async function saveSampleAnnotations(
  sampleId: string,
  annotations: Array<{
    bbox: number[];
    text: string;
    is_medicine_name?: boolean;
    is_dosage?: boolean;
    confidence?: number;
  }>
): Promise<any> {
  const res = await fetch(`${API_URL}/training/samples/${sampleId}/annotations`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(annotations)
  });
  if (!res.ok) throw new Error('Failed to save sample annotations');
  return res.json();
}

export async function getSampleAnnotations(sampleId: string): Promise<any> {
  const res = await fetch(`${API_URL}/training/samples/${sampleId}/annotations`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch sample annotations');
  return res.json();
}

export interface TrainingJobConfig {
  dataset_id: string;
  model_name: string;
  epochs?: number;
  batch_size?: number;
  learning_rate?: number;
}

export async function startTrainingJob(payload: TrainingJobConfig): Promise<any> {
  const res = await fetch(`${API_URL}/training/jobs`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to start training job');
  }
  return res.json();
}

export async function getTrainingJob(jobId: string): Promise<any> {
  const res = await fetch(`${API_URL}/training/jobs/${jobId}`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch job');
  return res.json();
}

export async function controlTrainingJob(jobId: string, action: 'pause' | 'resume' | 'cancel'): Promise<any> {
  const res = await fetch(`${API_URL}/training/jobs/${jobId}/action`, {
    method: 'POST',
    headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ action })
  });
  if (!res.ok) throw new Error(`Failed to ${action} job`);
  return res.json();
}

export async function getTrainingJobEval(jobId: string): Promise<any> {
  const res = await fetch(`${API_URL}/training/jobs/${jobId}/eval`, {
    headers: getAuthHeaders()
  });
  if (!res.ok) throw new Error('Failed to fetch job evaluation');
  return res.json();
}






