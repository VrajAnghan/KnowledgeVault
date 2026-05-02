// frontend/src/components/SummarizePanel.jsx
import { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { getDocuments, summarize } from '../api/client';

export default function SummarizePanel() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState('');
  const [mode, setMode] = useState('short');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getDocuments().then((docs) => {
      setDocuments(docs);
      if (docs.length > 0) setSelectedDoc(docs[0].source);
    }).catch(() => setDocuments([]));
  }, []);

  const handleSummarize = async () => {
    if (!selectedDoc) return;
    setLoading(true); setError(null); setResult(null);
    try {
      setResult(await summarize(selectedDoc, mode));
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  };

  if (documents.length === 0) {
    return (
      <div className="text-center py-24 text-olive-400 text-sm animate-fade-in">
        <div className="text-4xl mb-3 opacity-30">✨</div>
        Ingest documents to summarize.
      </div>
    );
  }

  return (
    <div className="max-w-[700px] mx-auto px-6 py-8 animate-fade-in">
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{ background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))', border: '1px solid rgba(107,142,35,0.15)' }}>
          <span className="text-2xl">✨</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Smart Summarization</h2>
        <p className="text-olive-400 text-sm">Get AI-powered summaries of your documents</p>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <label className="block text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">Document</label>
          <select value={selectedDoc} onChange={(e) => setSelectedDoc(e.target.value)} className="input-field w-full px-4 py-3 text-sm">
            {documents.map((d) => <option key={d.source} value={d.source}>{d.source}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">Mode</label>
          <select value={mode} onChange={(e) => setMode(e.target.value)} className="input-field w-full px-4 py-3 text-sm">
            <option value="short">Short Summary</option>
            <option value="bullets">Bullet Points</option>
            <option value="highlights">Key Highlights</option>
          </select>
        </div>
      </div>

      <button onClick={handleSummarize} disabled={loading || !selectedDoc} className="btn-primary w-full py-3 text-sm">
        {loading ? <span className="flex items-center justify-center gap-2"><span className="animate-spin">⏳</span> Summarizing…</span> : 'Generate Summary'}
      </button>

      {error && <div className="mt-4 bg-red-900/20 border border-red-500/20 text-red-300 rounded-xl px-4 py-3 text-sm">❌ {error}</div>}

      {result && (
        <div className="mt-6 glass-card rounded-2xl px-6 py-5 animate-fade-in">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em]">{result.mode} — {result.source}</span>
            <span className="text-xs text-olive-500">{result.duration_s}s • {result.chunks_used} chunks</span>
          </div>
          <div className="prose-olive text-sm text-olive-200">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.summary}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
