// frontend/src/components/ReasoningAccordion.jsx
// Feature 4 — Expandable "How I reasoned" accordion below each AI answer

import { useState } from 'react';

const RELEVANCE_COLOR = (score) => {
  if (score >= 0.7) return '#4ade80';
  if (score >= 0.4) return '#fbbf24';
  return '#f87171';
};

/**
 * @param {{ trace: { rewritten_queries: string[], evidence_scores: object[], reasoning_summary: string, duration_ms: number } }} props
 */
export default function ReasoningAccordion({ trace }) {
  const [open, setOpen] = useState(false);

  if (!trace || (!trace.rewritten_queries?.length && !trace.evidence_scores?.length)) {
    return null;
  }

  return (
    <div
      className="mt-3 rounded-xl overflow-hidden"
      style={{ border: '1px solid rgba(107,142,35,0.15)' }}
    >
      {/* Toggle header */}
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-4 py-2.5 text-left cursor-pointer bg-transparent border-none"
        style={{ background: 'rgba(107,142,35,0.06)' }}
      >
        <span className="flex items-center gap-2 text-[11px] font-semibold text-olive-400 uppercase tracking-[0.08em]">
          <span style={{ fontSize: 14 }}>🧠</span>
          How I reasoned
          {trace.duration_ms > 0 && (
            <span className="text-olive-600 font-normal normal-case tracking-normal">
              · {Math.round(trace.duration_ms)}ms
            </span>
          )}
        </span>
        <span
          className="text-olive-600 text-xs transition-transform duration-200"
          style={{ transform: open ? 'rotate(180deg)' : 'rotate(0deg)' }}
        >
          ▼
        </span>
      </button>

      {/* Body */}
      {open && (
        <div className="px-4 py-3 space-y-4" style={{ background: 'rgba(0,0,0,0.15)' }}>

          {/* Rewritten queries */}
          {trace.rewritten_queries?.length > 0 && (
            <div>
              <div className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">
                Query expansions
              </div>
              <div className="space-y-1">
                {trace.rewritten_queries.map((q, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-2 text-xs text-olive-300"
                  >
                    <span className="text-olive-600 mt-0.5 shrink-0">→</span>
                    <span>{q}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Evidence scores */}
          {trace.evidence_scores?.length > 0 && (
            <div>
              <div className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">
                Evidence evaluation
              </div>
              <div className="space-y-2">
                {trace.evidence_scores.map((ev, i) => {
                  const color = RELEVANCE_COLOR(ev.relevance);
                  const pct = Math.round(ev.relevance * 100);
                  return (
                    <div key={i} className="space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] text-olive-400 truncate max-w-[240px]">
                          {ev.chunk_preview}…
                        </span>
                        <div className="flex items-center gap-2 shrink-0 ml-3">
                          <span
                            className="text-[10px] font-bold"
                            style={{ color }}
                          >
                            {pct}%
                          </span>
                          <span
                            className="text-[9px] px-1.5 py-0.5 rounded"
                            style={{
                              background: ev.used ? 'rgba(74,222,128,0.1)' : 'rgba(248,113,113,0.1)',
                              color: ev.used ? '#4ade80' : '#f87171',
                            }}
                          >
                            {ev.used ? 'USED' : 'SKIPPED'}
                          </span>
                        </div>
                      </div>
                      <div className="w-full h-1 rounded-full bg-olive-900/60 overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all duration-500"
                          style={{ width: `${pct}%`, background: color }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Reasoning summary */}
          {trace.reasoning_summary && (
            <div>
              <div className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">
                Reasoning
              </div>
              <p className="text-xs text-olive-400 leading-relaxed whitespace-pre-wrap">
                {trace.reasoning_summary}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
