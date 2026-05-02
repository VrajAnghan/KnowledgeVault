// frontend/src/components/DocumentCard.jsx
// Feature 5 — Rich document card with auto-tags, entity chips, type badge, sentiment

const SENTIMENT_CONFIG = {
  positive: { color: '#4ade80', bg: 'rgba(74,222,128,0.1)', icon: '↑' },
  negative: { color: '#f87171', bg: 'rgba(248,113,113,0.1)', icon: '↓' },
  neutral:  { color: '#94a3b8', bg: 'rgba(148,163,184,0.1)', icon: '—' },
  mixed:    { color: '#fbbf24', bg: 'rgba(251,191,36,0.1)',  icon: '~' },
};

const DOC_TYPE_COLORS = {
  'research-paper': '#818cf8',
  'contract':       '#f59e0b',
  'report':         '#34d399',
  'news-article':   '#60a5fa',
  'tutorial':       '#a78bfa',
  'reference':      '#6B8E23',
  'email':          '#f472b6',
  'other':          '#94a3b8',
};

const FILE_ICONS = {
  pdf: '📕', docx: '📘', txt: '📝', md: '📓', html: '🌐', url: '🔗',
};

/**
 * @param {{ doc: import('../api/client').DocumentInfo, maxChunks: number, onDelete: Function, deleting: boolean }} props
 */
export default function DocumentCard({ doc, maxChunks, onDelete, deleting }) {
  const icon = FILE_ICONS[doc.file_type] || '📄';
  const sentiment = SENTIMENT_CONFIG[doc.sentiment] || SENTIMENT_CONFIG.neutral;
  const typeColor = DOC_TYPE_COLORS[doc.doc_type] || '#94a3b8';
  const chunkPct = maxChunks > 0 ? Math.min((doc.chunk_count / maxChunks) * 100, 100) : 0;

  // Flatten entity lists into chips (max 4)
  const entityChips = Object.values(doc.entities || {})
    .flat()
    .filter(Boolean)
    .slice(0, 4);

  return (
    <div
      className="glass-card rounded-2xl p-5 flex flex-col gap-3 transition-all duration-200 hover:border-olive-600/40"
      style={{ border: '1px solid rgba(107,142,35,0.15)' }}
    >
      {/* Top row: icon + title + badges */}
      <div className="flex items-start gap-3">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 text-lg"
          style={{ background: 'rgba(107,142,35,0.1)' }}
        >
          {icon}
        </div>

        <div className="flex-1 min-w-0">
          <div className="text-sm font-semibold text-olive-100 truncate">{doc.source}</div>
          <div className="flex items-center flex-wrap gap-2 mt-1.5">
            {/* Chunk count */}
            <span className="text-[10px] text-olive-400 font-medium">
              {doc.chunk_count} chunks
            </span>

            {/* Doc type badge */}
            {doc.doc_type && doc.doc_type !== 'unknown' && (
              <span
                className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full"
                style={{ color: typeColor, background: `${typeColor}18` }}
              >
                {doc.doc_type}
              </span>
            )}

            {/* Sentiment badge */}
            {doc.sentiment && (
              <span
                className="text-[10px] font-semibold px-2 py-0.5 rounded-full flex items-center gap-1"
                style={{ color: sentiment.color, background: sentiment.bg }}
              >
                <span>{sentiment.icon}</span>
                {doc.sentiment}
              </span>
            )}
          </div>
        </div>

        {/* Delete button */}
        <button
          onClick={() => onDelete(doc.source)}
          disabled={deleting}
          className="w-7 h-7 rounded-lg flex items-center justify-center text-olive-600 hover:text-red-400 hover:bg-red-500/10 transition-all cursor-pointer bg-transparent border-none disabled:opacity-30 shrink-0"
        >
          {deleting ? (
            <span className="animate-spin text-[10px]">⏳</span>
          ) : (
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="3 6 5 6 21 6" />
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            </svg>
          )}
        </button>
      </div>

      {/* Summary */}
      {doc.summary && (
        <p className="text-xs text-olive-400 leading-relaxed line-clamp-2">{doc.summary}</p>
      )}

      {/* Tags */}
      {doc.tags?.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {doc.tags.slice(0, 6).map((tag) => (
            <span
              key={tag}
              className="text-[10px] font-medium px-2 py-0.5 rounded-full"
              style={{
                background: 'rgba(107,142,35,0.12)',
                color: '#8DB436',
                border: '1px solid rgba(107,142,35,0.2)',
              }}
            >
              #{tag}
            </span>
          ))}
          {doc.tags.length > 6 && (
            <span className="text-[10px] text-olive-600">+{doc.tags.length - 6}</span>
          )}
        </div>
      )}

      {/* Entity chips */}
      {entityChips.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {entityChips.map((entity, i) => (
            <span
              key={i}
              className="text-[10px] text-olive-500 px-2 py-0.5 rounded-md"
              style={{ background: 'rgba(255,255,255,0.04)' }}
            >
              {entity}
            </span>
          ))}
        </div>
      )}

      {/* Chunk bar */}
      <div className="w-full h-1 bg-olive-900/60 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{
            width: `${chunkPct}%`,
            background: 'linear-gradient(90deg, #556B2F, #8DB436)',
          }}
        />
      </div>
    </div>
  );
}
