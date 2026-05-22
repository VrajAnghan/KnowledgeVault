// frontend/src/components/SearchPanel.jsx
// Feature 2 — Hybrid search UI with mode toggle and debounced preview

import { useState } from 'react';
import { useHybridSearch, useSearchPreview } from '../hooks/useHybridSearch';
import SearchResultCard from './SearchResultCard';

export default function SearchPanel() {
  const [query, setQuery] = useState('');
  const { results, loading, search, clear, mode, setMode } = useHybridSearch();
  const { previews, preview, clearPreview } = useSearchPreview(250);

  const handleSearch = () => {
    clearPreview();
    search(query);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSearch();
  };

  const handleInputChange = (e) => {
    const val = e.target.value;
    setQuery(val);
    if (!val.trim()) {
      clear();
      clearPreview();
    } else {
      preview(val);
    }
  };

  return (
    <div className="max-w-[850px] mx-auto px-6 py-8 animate-fade-in flex flex-col h-full">
      {/* Header */}
      <div className="text-center mb-8 shrink-0">
        <div
          className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{
            background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))',
            border: '1px solid rgba(107,142,35,0.15)',
          }}
        >
          <span className="text-2xl">⚡</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Hybrid Search</h2>
        <p className="text-olive-400 text-sm">Find needles in the haystack.</p>
      </div>

      {/* Search Box */}
      <div className="relative mb-6 shrink-0 z-10">
        <div className="glass-card rounded-2xl p-2 flex items-center gap-2 relative">
          <input
            type="text"
            value={query}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder="Search keywords or semantic meaning..."
            className="input-field flex-1 px-4 py-3 text-[15px] border-none bg-transparent"
            autoFocus
          />
          <button
            onClick={handleSearch}
            disabled={loading || !query.trim()}
            className="btn-primary px-6 py-3 rounded-xl disabled:opacity-50 h-full font-semibold border-none cursor-pointer"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>

        {/* Live Previews Dropdown */}
        {previews.length > 0 && !results.length && (
          <div className="absolute top-full left-0 right-0 mt-2 glass-card rounded-xl overflow-hidden shadow-2xl animate-fade-in z-20">
            <div className="px-4 py-2 text-[10px] font-semibold text-olive-500 uppercase tracking-widest bg-black/20">
              Live Suggestions
            </div>
            {previews.map((p, i) => (
              <div
                key={i}
                className="px-4 py-3 hover:bg-olive-800/40 cursor-pointer border-b border-olive-900/30 last:border-0"
                onClick={() => {
                  setQuery(p.preview);
                  clearPreview();
                  search(p.preview);
                }}
              >
                <div className="text-sm text-olive-200 truncate">{p.preview}</div>
                <div className="text-[10px] text-olive-500 mt-1">{p.source}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Controls: Top K & Mode */}
      <div className="flex items-center justify-between mb-6 shrink-0">
        <div className="flex items-center gap-2">
          <span className="text-xs text-olive-500 font-medium uppercase tracking-wider">Mode:</span>
          <div className="glass rounded-lg p-1 flex">
            {['hybrid', 'semantic', 'keyword'].map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`px-4 py-1.5 rounded-md text-xs font-semibold capitalize border-none cursor-pointer transition-all ${
                  mode === m ? 'text-olive-100 bg-olive-700/50' : 'text-olive-400 bg-transparent hover:text-olive-200'
                }`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>

        {results.length > 0 && (
          <div className="text-xs text-olive-500">
            Found {results.length} results
          </div>
        )}
      </div>

      {/* Results Area */}
      <div className="flex-1 overflow-y-auto space-y-4 pb-12">
        {loading ? (
          [1, 2, 3].map((i) => (
            <div
              key={i}
              className="glass-card rounded-xl p-4 relative overflow-hidden bg-olive-900/10"
              style={{ border: '1px solid rgba(107,142,35,0.12)' }}
            >
              <div className="absolute inset-0 animate-shimmer" />
              <div className="flex items-start justify-between gap-3 mb-4">
                <div className="flex-1 min-w-0">
                  <div className="w-1/3 h-3.5 bg-olive-800/40 rounded-full mb-2" />
                  <div className="w-1/5 h-2.5 bg-olive-900/40 rounded-full" />
                </div>
                <div className="w-16 h-5 bg-olive-800/30 rounded-full shrink-0" />
              </div>
              <div className="mb-4 space-y-2">
                <div className="w-full h-3 bg-olive-800/20 rounded-full" />
                <div className="w-11/12 h-3 bg-olive-800/20 rounded-full" />
                <div className="w-4/5 h-3 bg-olive-800/20 rounded-full" />
              </div>
              <div className="flex items-center gap-3">
                <div className="flex-1 h-2 bg-olive-900/50 rounded-full" />
                <div className="w-8 h-3.5 bg-olive-800/40 rounded-full shrink-0" />
              </div>
            </div>
          ))
        ) : results.length > 0 ? (
          results.map((res, i) => (
            <SearchResultCard key={`${res.source}-${res.chunk_index}`} result={res} index={i} />
          ))
        ) : query && !previews.length ? (
          <div className="text-center py-16 text-olive-500">
            No results found for "{query}". Try a different search term or mode.
          </div>
        ) : null}
      </div>
    </div>
  );
}
