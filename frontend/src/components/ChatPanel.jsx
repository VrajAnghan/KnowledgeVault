// frontend/src/components/ChatPanel.jsx
// Updated: Feature 4 toggle for Chain-of-Thought (enable_cot)

import { useState, useRef, useEffect } from 'react';
import { useStreamingChat } from '../hooks/useStreamingChat';
import MessageBubble from './MessageBubble';

const quickStarters = [
  { icon: '📖', label: 'Summarize my latest document' },
  { icon: '🔍', label: 'What topics are covered in my vault?' },
  { icon: '💡', label: 'Compare my two most recent uploads' },
];

export default function ChatPanel({ sessionId, onSessionChange }) {
  const [enableCot, setEnableCot] = useState(false);
  const [enableAgentic, setEnableAgentic] = useState(false);
  const [searchMode, setSearchMode] = useState('semantic'); // semantic | hybrid
  
  const { messages, setMessages, isStreaming, sendMessage, clearMessages } = useStreamingChat({ 
    enableCot, 
    enableAgentic,
    searchMode,
    sessionId,
    onNewSession: (id) => onSessionChange?.(id)
  });
  
  const [input, setInput] = useState('');
  const chatEndRef = useRef(null);
  const inputRef = useRef(null);

  // Fetch history when sessionId changes
  useEffect(() => {
    if (sessionId) {
      const loadHistory = async () => {
        try {
          const { getSessionHistory } = await import('../api/client');
          const data = await getSessionHistory(sessionId);
          setMessages(data.history || []);
        } catch (err) {
          console.error('Failed to load history:', err);
        }
      };
      loadHistory();
    } else {
      setMessages([]);
    }
  }, [sessionId, setMessages]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = () => {
    if (!input.trim() || isStreaming) return;
    sendMessage(input.trim());
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Top settings bar */}
      <div className="shrink-0 flex items-center justify-between px-6 py-3 border-b border-olive-900/30">
        <div className="flex items-center gap-4">
          {/* Feature 4 Toggle */}
          <label className="flex items-center gap-2 cursor-pointer group">
            <div className="relative">
              <input
                type="checkbox"
                className="sr-only"
                checked={enableCot}
                onChange={(e) => {
                  setEnableCot(e.target.checked);
                  if (e.target.checked) setEnableAgentic(false);
                }}
                disabled={isStreaming}
              />
              <div className={`w-8 h-4 rounded-full transition-colors ${enableCot ? 'bg-olive-600' : 'bg-olive-900'}`}></div>
              <div className={`absolute top-0.5 left-0.5 w-3 h-3 rounded-full bg-white transition-transform ${enableCot ? 'translate-x-4' : ''}`}></div>
            </div>
            <span className={`text-[10px] font-bold uppercase tracking-widest transition-colors ${enableCot ? 'text-olive-300' : 'text-olive-600 group-hover:text-olive-500'}`}>
              Deep Reasoning
            </span>
          </label>

          {/* Phase 2 Toggle */}
          <label className="flex items-center gap-2 cursor-pointer group">
            <div className="relative">
              <input
                type="checkbox"
                className="sr-only"
                checked={enableAgentic}
                onChange={(e) => {
                  setEnableAgentic(e.target.checked);
                  if (e.target.checked) setEnableCot(false);
                }}
                disabled={isStreaming}
              />
              <div className={`w-8 h-4 rounded-full transition-colors ${enableAgentic ? 'bg-emerald-600' : 'bg-olive-900'}`}></div>
              <div className={`absolute top-0.5 left-0.5 w-3 h-3 rounded-full bg-white transition-transform ${enableAgentic ? 'translate-x-4' : ''}`}></div>
            </div>
            <span className={`text-[10px] font-bold uppercase tracking-widest transition-colors ${enableAgentic ? 'text-emerald-400' : 'text-olive-600 group-hover:text-olive-500'}`}>
              Agentic Research
            </span>
          </label>
          
          <div className="w-px h-4 bg-olive-800"></div>
          
          {/* Search Mode Toggle */}
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase text-olive-600 font-bold tracking-widest">Search:</span>
            <select
              value={searchMode}
              onChange={(e) => setSearchMode(e.target.value)}
              disabled={isStreaming}
              className="bg-transparent border-none text-[10px] text-olive-400 font-bold uppercase tracking-wider cursor-pointer outline-none hover:text-olive-200"
            >
              <option value="semantic">Semantic</option>
              <option value="hybrid">Hybrid</option>
            </select>
          </div>
        </div>

        {messages.length > 0 && (
          <button
            onClick={clearMessages}
            disabled={isStreaming}
            className="text-[10px] uppercase tracking-wider font-bold text-olive-600 hover:text-olive-400 bg-transparent border-none cursor-pointer"
          >
            Clear Chat
          </button>
        )}
      </div>

      {/* Chat messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6">
        <div className="max-w-[800px] mx-auto flex flex-col gap-6">
          {messages.length === 0 ? (
            /* Welcome screen */
            <div className="flex flex-col items-center justify-center py-16 animate-fade-in">
              <div className="relative mb-6">
                <div
                  className="w-20 h-20 rounded-3xl flex items-center justify-center text-4xl animate-float"
                  style={{
                    background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.08))',
                    border: '1px solid rgba(107,142,35,0.15)',
                    boxShadow: '0 8px 40px rgba(107,142,35,0.12)',
                  }}
                >
                  🌿
                </div>
              </div>
              <h1 className="text-3xl font-bold gradient-text mb-2">Knowledge Vault</h1>
              <p className="text-olive-400 text-base mb-8 text-center max-w-md">
                Ask questions about your documents. Toggle "Deep Reasoning" for complex analytical queries.
              </p>

              {/* Quick starters */}
              <div className="flex flex-col sm:flex-row gap-3 w-full max-w-lg">
                {quickStarters.map((q, i) => (
                  <button
                    key={i}
                    onClick={() => sendMessage(q.label)}
                    className="flex-1 glass-card rounded-xl px-4 py-3.5 text-left cursor-pointer transition-all hover:scale-[1.02] border-none"
                    style={{ animationDelay: `${i * 0.1}s` }}
                  >
                    <div className="text-lg mb-1.5">{q.icon}</div>
                    <div className="text-xs text-olive-300 leading-snug">{q.label}</div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, idx) => (
              <MessageBubble
                key={idx}
                message={msg}
                index={idx}
                onFollowup={sendMessage}
              />
            ))
          )}

          {/* Loading indicator when waiting for first byte (especially during CoT) */}
          {isStreaming && messages.length > 0 && messages[messages.length - 1].role === 'user' && (
            <div className="flex justify-start animate-fade-in mb-4">
              <div className="bg-olive-900/20 border border-olive-800/40 rounded-2xl px-5 py-4 max-w-[85%]">
                <div className="flex items-center gap-3">
                  <div className="w-6 h-6 rounded-full bg-olive-800 flex items-center justify-center animate-pulse">
                    <span className="text-xs">🤖</span>
                  </div>
                  <span className="text-sm font-medium text-olive-400 animate-pulse">
                    {enableAgentic ? "Agentic Research: Orchestrating knowledge graph nodes..." : 
                     enableCot ? "Engaging deep reasoning (CoT)..." : "Thinking..."}
                  </span>
                </div>
              </div>
            </div>
          )}

          <div ref={chatEndRef} />
        </div>
      </div>

      {/* Input bar */}
      <div className="glass-dark px-6 py-4 shrink-0">
        <div className="max-w-[800px] mx-auto flex items-end gap-3">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={enableCot ? "Ask a complex question requiring deep reasoning..." : "Ask anything about your documents..."}
              disabled={isStreaming}
              rows={1}
              className="input-field w-full px-5 py-3.5 text-[15px] resize-none transition-all disabled:opacity-50 rounded-2xl"
              style={{ minHeight: '52px', maxHeight: '120px' }}
              onInput={(e) => {
                e.target.style.height = 'auto';
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
              }}
            />
          </div>
          <button
            onClick={handleSend}
            disabled={!input.trim() || isStreaming}
            className="btn-primary w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 border-none cursor-pointer"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
}
