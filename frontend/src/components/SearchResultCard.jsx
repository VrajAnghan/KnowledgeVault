// frontend/src/components/SearchResultCard.jsx
// Feature 2 — Search result card with match-type badge + relevance score bar

const MATCH_TYPE_CONFIG = {
  semantic: { label: 'Semantic', color: '#818cf8', bg: 'rgba(129,140,248,0.12)', icon: '🧠' },
  keyword:  { label: 'Keyword',  color: '#fbbf24', bg: 'rgba(251,191,36,0.12)',  icon: '🔤' },
  hybrid:   { label: 'Hybrid',   color: '#4ade80', bg: 'rgba(74,222,128,0.12)',  icon: '⚡' },
};

/**
 * @param {{ result: { source: string, chunk_index: string|number, preview: string, match_type: string, relevance_score: number }, index: number, onSelect?: Function }} props
 */
export default function SearchResultCard({ result, index, onSelect }) {
  const cfg = MATCH_TYPE_CONFIG[result.match_type] || MATCH_TYPE_CONFIG.semantic;
  const scorePct = Math.round(
    result.relevance_score > 1
      ? Math.min(result.relevance_score * 10, 100)
      : result.relevance_score * 100
  );

  return (
    <div
      onClick={() => onSelect?.(result)}
      className="glass-card rounded-xl p-4 cursor-pointer transition-all duration-200 hover:border-olive-600/40 animate-slide-in"
      style={{
        animationDelay: `${index * 0.05}s`,
        border: '1px solid rgba(107,142,35,0.12)',
      }}
    >
      <div className="flex items-start justify-between gap-3 mb-2">
        {/* Source + chunk */}
        <div className="min-w-0">
          <div className="text-xs font-semibold text-olive-200 truncate">{result.source}</div>
          <div className="text-[10px] text-olive-600 mt-0.5">chunk #{result.chunk_index}</div>
        </div>

        {/* Match type badge */}
        <span
          className="text-[10px] font-bold px-2.5 py-1 rounded-full shrink-0 flex items-center gap-1.5"
          style={{ color: cfg.color, background: cfg.bg }}
        >
          <span>{cfg.icon}</span>
          {cfg.label}
        </span>
      </div>

      {/* Preview text */}
      <p className="text-xs text-olive-400 leading-relaxed line-clamp-3 mb-3">
        {result.preview}
      </p>

      {/* Relevance bar */}
      <div className="flex items-center gap-2">
        <div className="flex-1 h-1.5 bg-olive-900/60 rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-700"
            style={{
              width: `${scorePct}%`,
              background: `linear-gradient(90deg, ${cfg.color}88, ${cfg.color})`,
            }}
          />
        </div>
        <span className="text-[10px] font-bold shrink-0" style={{ color: cfg.color }}>
          {scorePct}%
        </span>
      </div>
    </div>
  );
}
