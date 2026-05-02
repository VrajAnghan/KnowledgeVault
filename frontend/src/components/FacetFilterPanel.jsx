// frontend/src/components/FacetFilterPanel.jsx
// Feature 5 — Sidebar faceted filter panel
// Filters: doc_type, tags, sentiment, free-text search

import { useState, useEffect } from 'react';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const SENTIMENT_ICONS = {
  positive: { icon: '↑', color: '#4ade80' },
  negative: { icon: '↓', color: '#f87171' },
  neutral:  { icon: '—', color: '#94a3b8' },
  mixed:    { icon: '~', color: '#fbbf24' },
};

/**
 * @param {{ filters: object, onChange: Function }} props
 */
export default function FacetFilterPanel({ filters, onChange }) {
  const [facets, setFacets] = useState({ doc_types: [], tags: [], sentiments: [] });
  const [expanded, setExpanded] = useState({ types: true, tags: true, sentiments: false });

  useEffect(() => {
    fetch(`${API}/api/documents/facets`)
      .then((r) => r.json())
      .then(setFacets)
      .catch(() => {});
  }, []);

  const toggle = (key, value) => {
    const current = filters[key] || null;
    onChange({ ...filters, [key]: current === value ? null : value });
  };

  const toggleTag = (tag) => {
    const current = filters.tag || null;
    onChange({ ...filters, tag: current === tag ? null : tag });
  };

  const hasActiveFilters =
    filters.doc_type || filters.tag || filters.sentiment || filters.search;

  return (
    <div
      className="glass-card rounded-2xl p-4 space-y-4 text-sm"
      style={{ border: '1px solid rgba(107,142,35,0.15)', minWidth: 220 }}
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em]">
          Filters
        </span>
        {hasActiveFilters && (
          <button
            onClick={() => onChange({})}
            className="text-[10px] text-olive-accent hover:text-olive-300 bg-transparent border-none cursor-pointer"
          >
            Clear all
          </button>
        )}
      </div>

      {/* Search */}
      <div className="relative">
        <span className="absolute left-3 top-1/2 -translate-y-1/2 text-olive-600 text-xs">🔍</span>
        <input
          type="text"
          value={filters.search || ''}
          onChange={(e) => onChange({ ...filters, search: e.target.value })}
          placeholder="Search documents…"
          className="input-field w-full pl-8 pr-3 py-2 text-xs"
        />
      </div>

      {/* Doc Type */}
      {facets.doc_types.length > 0 && (
        <div>
          <button
            onClick={() => setExpanded((e) => ({ ...e, types: !e.types }))}
            className="flex items-center justify-between w-full text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] bg-transparent border-none cursor-pointer hover:text-olive-300 mb-2"
          >
            <span>Document Type</span>
            <span>{expanded.types ? '▲' : '▼'}</span>
          </button>
          {expanded.types && (
            <div className="space-y-1">
              {facets.doc_types.map((type) => (
                <button
                  key={type}
                  onClick={() => toggle('doc_type', type)}
                  className={`w-full text-left text-xs px-3 py-1.5 rounded-lg cursor-pointer border-none transition-all ${
                    filters.doc_type === type
                      ? 'text-olive-100 font-semibold'
                      : 'text-olive-400 hover:text-olive-200'
                  }`}
                  style={{
                    background: filters.doc_type === type
                      ? 'rgba(107,142,35,0.2)'
                      : 'transparent',
                  }}
                >
                  {type}
                  {filters.doc_type === type && <span className="float-right text-olive-accent">✓</span>}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Sentiment */}
      {facets.sentiments.length > 0 && (
        <div>
          <button
            onClick={() => setExpanded((e) => ({ ...e, sentiments: !e.sentiments }))}
            className="flex items-center justify-between w-full text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] bg-transparent border-none cursor-pointer hover:text-olive-300 mb-2"
          >
            <span>Sentiment</span>
            <span>{expanded.sentiments ? '▲' : '▼'}</span>
          </button>
          {expanded.sentiments && (
            <div className="flex flex-wrap gap-1.5">
              {facets.sentiments.map((s) => {
                const cfg = SENTIMENT_ICONS[s] || { icon: '?', color: '#94a3b8' };
                return (
                  <button
                    key={s}
                    onClick={() => toggle('sentiment', s)}
                    className="text-[10px] font-medium px-2.5 py-1 rounded-full cursor-pointer border-none transition-all"
                    style={{
                      color: cfg.color,
                      background: filters.sentiment === s ? `${cfg.color}22` : 'rgba(255,255,255,0.04)',
                      border: filters.sentiment === s ? `1px solid ${cfg.color}44` : '1px solid transparent',
                    }}
                  >
                    {cfg.icon} {s}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Tags */}
      {facets.tags.length > 0 && (
        <div>
          <button
            onClick={() => setExpanded((e) => ({ ...e, tags: !e.tags }))}
            className="flex items-center justify-between w-full text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] bg-transparent border-none cursor-pointer hover:text-olive-300 mb-2"
          >
            <span>Tags</span>
            <span>{expanded.tags ? '▲' : '▼'}</span>
          </button>
          {expanded.tags && (
            <div className="flex flex-wrap gap-1.5 max-h-40 overflow-y-auto">
              {facets.tags.slice(0, 30).map((tag) => (
                <button
                  key={tag}
                  onClick={() => toggleTag(tag)}
                  className="text-[10px] font-medium px-2 py-0.5 rounded-full cursor-pointer border-none transition-all"
                  style={{
                    color: filters.tag === tag ? '#8DB436' : '#6b7280',
                    background: filters.tag === tag
                      ? 'rgba(107,142,35,0.2)'
                      : 'rgba(255,255,255,0.04)',
                    border: filters.tag === tag
                      ? '1px solid rgba(107,142,35,0.3)'
                      : '1px solid rgba(255,255,255,0.06)',
                  }}
                >
                  #{tag}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
