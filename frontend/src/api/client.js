// frontend/src/api/client.js
// ============================================================
// Centralized API Client for Knowledge Vault Backend
// ============================================================

const BASE_URL = '/api';

async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    if (res.status === 401) {
      window.dispatchEvent(new CustomEvent('auth-unauthorized'));
    }
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

// ── Chat ─────────────────────────────────────────────────────

/**
 * @param {string} question
 * @param {Array}  chatHistory
 * @param {{ enableCot?: boolean, searchMode?: string }} opts
 */
export async function listSessions() {
  return request('/sessions/');
}

export async function getSessionHistory(sessionId) {
  return request(`/sessions/${sessionId}/history`);
}

export async function createSession(title) {
  return request('/sessions/', {
    method: 'POST',
    params: { title },
  });
}

export async function queryChat(question, chatHistory = [], opts = {}) {
  return request('/query', {
    method: 'POST',
    body: JSON.stringify({
      question,
      chat_history: chatHistory,
      enable_cot: opts.enableCot ?? false,
      enable_agentic: opts.enableAgentic ?? false,
      search_mode: opts.searchMode ?? 'semantic',
      session_id: opts.sessionId,
    }),
  });
}

/**
 * Streaming chat with cache hit support and optional CoT.
 * @param {string}   question
 * @param {Array}    chatHistory
 * @param {Function} onToken
 * @param {Function} onSources
 * @param {Function} onDone      — called with (followups[], cacheHit)
 * @param {Function} onError
 * @param {{ enableCot?: boolean, enableAgentic?: boolean, searchMode?: string }} opts
 * @param {Function} onCacheHit  — called with cache tier string
 */
export function streamChat(
  question,
  chatHistory = [],
  onToken,
  onSources,
  onDone,
  onError,
  opts = {},
  onCacheHit = null,
) {
  const controller = new AbortController();

  fetch(`${BASE_URL}/query/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      chat_history: chatHistory,
      enable_cot: opts.enableCot ?? false,
      enable_agentic: opts.enableAgentic ?? false,
      search_mode: opts.searchMode ?? 'semantic',
      session_id: opts.sessionId,
    }),
    signal: controller.signal,
  })
    .then(async (response) => {
      if (response.status === 401) {
        window.dispatchEvent(new CustomEvent('auth-unauthorized'));
        throw new Error('Unauthorized');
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
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              if (data.type === 'token')        onToken(data.token);
              else if (data.type === 'sources') onSources(data.sources);
              else if (data.type === 'session_id') onDone?.(null, false, null, data.session_id);
              else if (data.type === 'cache_hit') onCacheHit?.(data.tier);
              else if (data.type === 'done')    onDone(data.followups || [], data.cache_hit || false, data.reasoning_trace || null);
            } catch {
              // skip malformed lines
            }
          }
        }
      }
      onDone([], false);
    })
    .catch((err) => {
      if (err.name !== 'AbortError') onError(err);
    });

  return controller;
}

// ── Documents ────────────────────────────────────────────────

/**
 * @param {{ docType?: string, tag?: string, sentiment?: string, search?: string }} filters
 */
export async function getDocuments(filters = {}) {
  const params = new URLSearchParams();
  if (filters.docType)   params.set('doc_type', filters.docType);
  if (filters.tag)       params.set('tag', filters.tag);
  if (filters.sentiment) params.set('sentiment', filters.sentiment);
  if (filters.search)    params.set('search', filters.search);
  const qs = params.toString();
  return request(`/documents${qs ? `?${qs}` : ''}`);
}

export async function getDocumentFacets() {
  return request('/documents/facets');
}

export async function uploadFile(file) {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${BASE_URL}/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    if (res.status === 401) {
      window.dispatchEvent(new CustomEvent('auth-unauthorized'));
    }
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function uploadUrl(url) {
  return request('/upload-url', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

export async function deleteDocument(source) {
  return request(`/documents/${encodeURIComponent(source)}`, {
    method: 'DELETE',
  });
}

// ── Hybrid Search (Feature 2) ─────────────────────────────────

/**
 * @param {string} q
 * @param {{ topK?: number, mode?: 'semantic'|'keyword'|'hybrid' }} opts
 */
export async function hybridSearch(q, opts = {}) {
  const params = new URLSearchParams({ q, top_k: opts.topK ?? 5, mode: opts.mode ?? 'hybrid' });
  return request(`/search?${params}`);
}

export async function searchPreview(q, topK = 3) {
  const params = new URLSearchParams({ q, top_k: topK });
  return request(`/search/preview?${params}`);
}

export async function searchSuggest(q) {
  const params = new URLSearchParams({ q });
  return request(`/search/suggest?${params}`);
}

// ── Graph ────────────────────────────────────────────────────

export async function buildGraph(source = null) {
  return request('/graph', {
    method: 'POST',
    body: JSON.stringify({ source }),
  });
}

// ── Summarize ────────────────────────────────────────────────

export async function summarize(source, mode = 'short') {
  return request('/summarize', {
    method: 'POST',
    body: JSON.stringify({ source, mode }),
  });
}

// ── Compare ──────────────────────────────────────────────────

export async function compare(sourceA, sourceB, focus = 'general overview') {
  return request('/compare', {
    method: 'POST',
    body: JSON.stringify({ source_a: sourceA, source_b: sourceB, focus }),
  });
}

// ── Analytics ────────────────────────────────────────────────

export async function getAnalytics() {
  return request('/analytics');
}

// ── Auth ─────────────────────────────────────────────────────

export async function getAuthConfig() {
  return request('/auth/config');
}

export async function getAuthUser() {
  return request('/auth/me');
}

export async function logout() {
  return request('/auth/logout', { method: 'POST' });
}

export async function loginCredentials(email, password) {
  return request('/auth/login/credentials', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function registerCredentials(email, password, name = null) {
  return request('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, name }),
  });
}

