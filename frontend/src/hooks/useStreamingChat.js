// frontend/src/hooks/useStreamingChat.js
// ============================================================
// Custom hook for SSE-based streaming chat
// Feature 11: cache hit metadata surfaced on messages
// Feature 4:  enable_cot + reasoning_trace pass-through
// ============================================================

import { useState, useCallback, useRef } from 'react';
import { streamChat } from '../api/client';

/**
 * @param {{ 
 *   enableCot?: boolean, 
 *   enableAgentic?: boolean, 
 *   searchMode?: string, 
 *   sessionId?: string,
 *   onNewSession?: (id: string) => void
 * }} opts
 */
export function useStreamingChat(opts = {}) {
  const [messages, setMessages]   = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const controllerRef = useRef(null);

  const sendMessage = useCallback((question) => {
    if (!question.trim() || isStreaming) return;

    const userMsg = { role: 'user', content: question };
    const history = [...messages, userMsg].map((m) => ({
      role: m.role,
      content: m.content,
    }));

    setMessages((prev) => [...prev, userMsg]);
    setIsStreaming(true);

    let streamedContent  = '';
    let sources          = [];
    let cacheHit         = false;
    let cacheTier        = null;
    let assistantAdded   = false;

    const controller = streamChat(
      question,
      history.slice(0, -1),
      // onToken
      (token) => {
        streamedContent += token;
        if (!assistantAdded) {
          assistantAdded = true;
          setMessages((prev) => [
            ...prev,
            {
              role: 'assistant',
              content: streamedContent,
              sources,
              followups: [],
              streaming: true,
              cacheHit,
              cacheTier,
            },
          ]);
        } else {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = {
              ...updated[updated.length - 1],
              content: streamedContent,
              cacheHit,
              cacheTier,
            };
            return updated;
          });
        }
      },
      // onSources
      (srcList) => {
        sources = srcList || [];
      },
      // onDone
      (followups, isCacheHit, reasoningTrace, newSessionId) => {
        if (newSessionId) {
          opts.onNewSession?.(newSessionId);
          return; // The actual 'done' event will follow
        }

        cacheHit = isCacheHit;
        if (!assistantAdded) {
          assistantAdded = true;
          setMessages((prev) => [
            ...prev,
            {
              role: 'assistant',
              content: streamedContent || "I'm sorry, I couldn't generate a response based on the available information.",
              sources,
              followups: followups || [],
              streaming: false,
              cacheHit,
              cacheTier,
              reasoningTrace,
            },
          ]);
        } else {
          setMessages((prev) => {
            const updated = [...prev];
            if (updated.length > 0) {
              updated[updated.length - 1] = {
                ...updated[updated.length - 1],
                content: streamedContent || updated[updated.length - 1].content,
                sources,
                followups: followups || [],
                streaming: false,
                cacheHit,
                cacheTier,
                reasoningTrace,
              };
            }
            return updated;
          });
        }
        setIsStreaming(false);
      },
      // onError
      (err) => {
        console.error('Stream error:', err);
        if (!assistantAdded) {
          setMessages((prev) => [
            ...prev,
            {
              role: 'assistant',
              content: 'An error occurred. Please try again.',
              sources: [],
              followups: [],
              streaming: false,
            },
          ]);
        }
        setIsStreaming(false);
      },
      // opts
      { 
        enableCot: opts.enableCot, 
        enableAgentic: opts.enableAgentic, 
        searchMode: opts.searchMode,
        sessionId: opts.sessionId 
      },
      // onCacheHit
      (tier) => {
        cacheHit  = true;
        cacheTier = tier;
      },
    );

    controllerRef.current = controller;
  }, [messages, isStreaming, opts.enableCot, opts.enableAgentic, opts.searchMode, opts.sessionId, opts.onNewSession]);

  const clearMessages = useCallback(() => { setMessages([]); }, []);

  return { messages, setMessages, isStreaming, sendMessage, clearMessages };
}
