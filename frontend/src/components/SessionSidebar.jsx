import { useState, useEffect } from 'react';
import { listSessions } from '../api/client';

export default function SessionSidebar({ currentSessionId, onSelectSession, onNewChat }) {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSessions();
  }, []);

  const fetchSessions = async () => {
    setLoading(true);
    try {
      const data = await listSessions();
      setSessions(data.sessions || []);
    } catch (err) {
      console.error('Failed to load sessions:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="w-64 flex flex-col h-full glass-dark border-r border-olive-900/50 animate-slide-in-left">
      <div className="p-4 border-b border-olive-900/30">
        <button
          onClick={onNewChat}
          className="w-full btn-primary flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-bold"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          New Chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto py-2 custom-scrollbar">
        <div className="px-4 mb-2">
          <span className="text-[10px] font-bold uppercase tracking-widest text-olive-600">History</span>
        </div>

        {loading && sessions.length === 0 ? (
          <div className="flex flex-col gap-2 px-2">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="flex flex-col gap-2 px-3 py-3 rounded-xl border border-olive-850 bg-olive-900/10 relative overflow-hidden">
                <div className="absolute inset-0 animate-shimmer" />
                <div className="w-3/4 h-3.5 bg-olive-800/40 rounded-full" />
                <div className="w-1/2 h-2.5 bg-olive-900/40 rounded-full" />
              </div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col gap-0.5 px-2">
            {sessions.map((session) => (
              <button
                key={session.id}
                onClick={() => onSelectSession(session.id)}
                className={`flex flex-col gap-1 px-3 py-3 rounded-xl text-left transition-all group ${
                  currentSessionId === session.id 
                    ? 'bg-olive-800/40 border border-olive-700/50' 
                    : 'hover:bg-olive-900/40 border border-transparent hover:border-olive-800/30'
                }`}
              >
                <span className={`text-[13px] font-medium truncate ${
                  currentSessionId === session.id ? 'text-olive-100' : 'text-olive-300 group-hover:text-olive-200'
                }`}>
                  {session.title || 'Untitled Conversation'}
                </span>
                <span className="text-[10px] text-olive-600 font-medium">
                  {formatDate(session.updated_at)}
                </span>
              </button>
            ))}

            {sessions.length === 0 && !loading && (
              <div className="px-4 py-8 text-center">
                <p className="text-xs text-olive-600 italic">No previous sessions found.</p>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="p-4 border-t border-olive-900/30 bg-olive-950/20">
        <button 
          onClick={fetchSessions}
          className="text-[10px] font-bold uppercase tracking-widest text-olive-500 hover:text-olive-300 transition-colors flex items-center gap-2"
        >
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
            <path d="M23 4v6h-6"></path>
            <path d="M1 20v-6h6"></path>
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
          </svg>
          Sync History
        </button>
      </div>
    </div>
  );
}
