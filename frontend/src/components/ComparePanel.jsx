// frontend/src/components/ComparePanel.jsx
import { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { getDocuments, compare } from '../api/client';

export default function ComparePanel() {
  const [documents, setDocuments] = useState([]);
  const [docA, setDocA] = useState('');
  const [docB, setDocB] = useState('');
  const [focus, setFocus] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getDocuments()
      .then((docs) => {
        setDocuments(docs);
        if (docs.length >= 1) setDocA(docs[0].source);
        if (docs.length >= 2) setDocB(docs[1].source);
      })
      .catch(() => setDocuments([]));
  }, []);

  const handleCompare = async () => {
    if (!docA || !docB) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await compare(docA, docB, focus || 'general overview');
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-[700px] mx-auto px-6 py-8 animate-fade-in">
      <h2 className="text-2xl font-semibold text-olive-100 text-center mb-6">
        ⚖️ Multi-Document Comparison
      </h2>

      {documents.length < 2 ? (
        <div className="text-center py-16 text-olive-400 text-sm">
          Ingest at least 2 documents to compare.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-xs font-medium text-olive-400 uppercase tracking-wider mb-1.5">
                Document A
              </label>
              <select
                value={docA}
                onChange={(e) => setDocA(e.target.value)}
                className="w-full bg-olive-700 border border-olive-500 rounded-lg px-3 py-2.5 text-sm text-olive-100 focus:outline-none focus:border-olive-accent focus:ring-1 focus:ring-olive-accent"
              >
                {documents.map((d) => (
                  <option key={d.source} value={d.source}>
                    {d.source}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-olive-400 uppercase tracking-wider mb-1.5">
                Document B
              </label>
              <select
                value={docB}
                onChange={(e) => setDocB(e.target.value)}
                className="w-full bg-olive-700 border border-olive-500 rounded-lg px-3 py-2.5 text-sm text-olive-100 focus:outline-none focus:border-olive-accent focus:ring-1 focus:ring-olive-accent"
              >
                {documents.map((d) => (
                  <option key={d.source} value={d.source}>
                    {d.source}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="mb-4">
            <label className="block text-xs font-medium text-olive-400 uppercase tracking-wider mb-1.5">
              Focus (optional)
            </label>
            <input
              type="text"
              value={focus}
              onChange={(e) => setFocus(e.target.value)}
              placeholder="e.g. pricing, methodology, key findings…"
              className="w-full bg-olive-700 border border-olive-500 rounded-lg px-3 py-2.5 text-sm text-olive-100 placeholder:text-olive-400 focus:outline-none focus:border-olive-accent focus:ring-1 focus:ring-olive-accent"
            />
          </div>

          <button
            onClick={handleCompare}
            disabled={loading || !docA || !docB}
            className="w-full py-2.5 bg-olive-accent text-olive-900 font-semibold text-sm rounded-lg hover:bg-olive-accent-dark transition-colors disabled:opacity-50 cursor-pointer border-none"
          >
            {loading ? 'Comparing…' : 'Compare Documents'}
          </button>

          {error && (
            <div className="mt-4 bg-red-900/30 border border-red-500/50 text-red-300 rounded-lg px-4 py-3 text-sm">
              {error}
            </div>
          )}

          {result && (
            <div className="mt-6 bg-olive-700 border border-olive-600 rounded-xl px-6 py-5">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-medium text-olive-400 uppercase tracking-wider">
                  {result.source_a} vs {result.source_b}
                </span>
                <span className="text-xs text-olive-400">{result.duration_s}s</span>
              </div>
              <div className="prose-olive text-sm text-olive-100">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {result.comparison}
                </ReactMarkdown>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
