// frontend/src/hooks/useHybridSearch.js
// Feature 2 — Hybrid search hook with debounced preview

import { useState, useCallback, useRef } from 'react';
import { hybridSearch, searchPreview, searchSuggest } from '../api/client';

/**
 * Full hybrid search hook.
 * @returns {{ results, loading, error, search, clear, mode, setMode }}
 */
export function useHybridSearch() {
  const [results, setResults]   = useState([]);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState(null);
  const [mode, setMode]         = useState('hybrid');

  const search = useCallback(async (query, topK = 5) => {
    if (!query?.trim()) { setResults([]); return; }
    setLoading(true);
    setError(null);
    try {
      const data = await hybridSearch(query.trim(), { topK, mode });
      setResults(data);
    } catch (err) {
      setError(err.message);
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, [mode]);

  const clear = useCallback(() => { setResults([]); setError(null); }, []);

  return { results, loading, error, search, clear, mode, setMode };
}

/**
 * Debounced semantic preview hook for real-time search suggestions.
 * @param {number} debounceMs
 */
export function useSearchPreview(debounceMs = 300) {
  const [previews, setPreviews] = useState([]);
  const [previewing, setPreviewing] = useState(false);
  const timerRef = useRef(null);

  const preview = useCallback((query) => {
    clearTimeout(timerRef.current);
    if (!query?.trim() || query.trim().length < 2) {
      setPreviews([]);
      return;
    }
    setPreviewing(true);
    timerRef.current = setTimeout(async () => {
      try {
        const data = await searchPreview(query.trim(), 3);
        setPreviews(data);
      } catch {
        setPreviews([]);
      } finally {
        setPreviewing(false);
      }
    }, debounceMs);
  }, [debounceMs]);

  const clearPreview = useCallback(() => {
    clearTimeout(timerRef.current);
    setPreviews([]);
  }, []);

  return { previews, previewing, preview, clearPreview };
}

/**
 * Tag/topic suggestion hook.
 */
export function useSearchSuggest() {
  const [suggestions, setSuggestions] = useState([]);

  const suggest = useCallback(async (query) => {
    if (!query?.trim()) { setSuggestions([]); return; }
    try {
      const data = await searchSuggest(query.trim());
      setSuggestions(data.suggestions || []);
    } catch {
      setSuggestions([]);
    }
  }, []);

  return { suggestions, suggest };
}
