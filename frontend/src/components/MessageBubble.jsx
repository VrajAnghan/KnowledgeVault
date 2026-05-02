// frontend/src/components/MessageBubble.jsx
// Updated: Feature 11 cache badge + Feature 4 ReasoningAccordion

import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import ReasoningAccordion from './ReasoningAccordion';

export default function MessageBubble({ message, index, onFollowup }) {
  if (message.role === 'user') {
    return (
      <div className="flex justify-end animate-fade-in">
        <div
          className="max-w-[75%] rounded-2xl rounded-br-sm px-5 py-3.5 text-[15px] leading-relaxed text-white"
          style={{
            background: 'linear-gradient(135deg, rgba(107,142,35,0.4), rgba(85,107,47,0.3))',
            border: '1px solid rgba(107,142,35,0.2)',
          }}
        >
          {message.content}
        </div>
      </div>
    );
  }

  // Assistant message
  return (
    <div className="flex gap-3.5 animate-fade-in">
      {/* Avatar */}
      <div
        className="w-8 h-8 rounded-xl flex items-center justify-center text-sm shrink-0 mt-1"
        style={{
          background: 'linear-gradient(135deg, #6B8E23, #556B2F)',
          boxShadow: '0 2px 8px rgba(107,142,35,0.2)',
        }}
      >
        ✦
      </div>

      <div className="flex-1 min-w-0">
        {/* Cache hit badge — Feature 11 */}
        {message.cacheHit && !message.streaming && (
          <div className="flex items-center gap-2 mb-2">
            <span
              className="inline-flex items-center gap-1.5 text-[10px] font-bold px-2.5 py-1 rounded-full"
              style={{
                background: 'rgba(251,191,36,0.12)',
                color: '#fbbf24',
                border: '1px solid rgba(251,191,36,0.2)',
              }}
            >
              ⚡ Cache hit
              {message.cacheTier && (
                <span className="opacity-70">· {message.cacheTier}</span>
              )}
            </span>
            {message.latencyMs > 0 && (
              <span className="text-[10px] text-olive-600">
                {message.latencyMs < 1 ? '<1' : Math.round(message.latencyMs)}ms
              </span>
            )}
          </div>
        )}

        {/* Message content */}
        <div className="prose-olive text-[15px] text-olive-200">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
          {message.streaming && (
            <span className="inline-flex gap-0.5 ml-1 align-middle">
              <span className="w-1.5 h-1.5 rounded-full bg-olive-accent" style={{ animation: 'pulse-dot 1.2s infinite 0s' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-olive-accent" style={{ animation: 'pulse-dot 1.2s infinite 0.2s' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-olive-accent" style={{ animation: 'pulse-dot 1.2s infinite 0.4s' }} />
            </span>
          )}
        </div>

        {/* Source pills */}
        {message.sources?.length > 0 && !message.streaming && (
          <div className="flex flex-wrap gap-2 mt-3">
            {message.sources.map((src, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1.5 glass text-olive-300 text-xs font-medium px-3 py-1.5 rounded-full"
              >
                <span className="w-1 h-1 rounded-full bg-olive-accent" />
                {src.source}
              </span>
            ))}
          </div>
        )}

        {/* Feature 4: Reasoning accordion */}
        {message.reasoningTrace && !message.streaming && (
          <ReasoningAccordion trace={message.reasoningTrace} />
        )}

        {/* Follow-up suggestions */}
        {message.followups?.length > 0 && !message.streaming && (
          <div className="mt-5">
            <div className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2.5">
              Continue exploring
            </div>
            <div className="flex flex-wrap gap-2">
              {message.followups.slice(0, 3).map((q, i) => (
                <button
                  key={i}
                  onClick={() => onFollowup?.(q)}
                  className="glass-card text-sm text-olive-300 rounded-xl px-4 py-2 hover:text-olive-100 cursor-pointer transition-all border-none bg-transparent"
                >
                  <span className="text-olive-accent mr-1.5">→</span>{q}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
