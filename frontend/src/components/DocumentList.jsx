// frontend/src/components/DocumentList.jsx
// Updated: uses DocumentCard + FacetFilterPanel (Feature 5)

import { useState, useEffect, useCallback } from 'react';
import { getDocuments, deleteDocument } from '../api/client';
import DocumentCard from './DocumentCard';
import FacetFilterPanel from './FacetFilterPanel';

export default function DocumentList() {
  const [documents, setDocuments]   = useState([]);
  const [loading, setLoading]       = useState(true);
  const [deleting, setDeleting]     = useState(null);
  const [filters, setFilters]       = useState({});
  const [viewMode, setViewMode]     = useState('grid'); // grid | list

  const fetchDocs = useCallback(async () => {
    setLoading(true);
    try {
      const docs = await getDocuments(filters);
      setDocuments(docs);
    } catch {
      setDocuments([]);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { fetchDocs(); }, [fetchDocs]);

  const handleDelete = async (source) => {
    if (!confirm(`Delete "${source}" and all its chunks?`)) return;
    setDeleting(source);
    try {
      await deleteDocument(source);
      setDocuments((prev) => prev.filter((d) => d.source !== source));
    } catch (err) {
      alert(`Failed to delete: ${err.message}`);
    } finally {
      setDeleting(null);
    }
  };

  const totalChunks = documents.reduce((sum, d) => sum + d.chunk_count, 0);
  const maxChunks   = Math.max(...documents.map((d) => d.chunk_count), 1);

  return (
    <div className="px-6 py-8 animate-fade-in">
      {/* Header */}
      <div className="text-center mb-8">
        <div
          className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{
            background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))',
            border: '1px solid rgba(107,142,35,0.15)',
          }}
        >
          <span className="text-2xl">📚</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Managed Documents</h2>
        <p className="text-olive-400 text-sm">
          {documents.length} documents · {totalChunks.toLocaleString()} chunks indexed
        </p>
      </div>

      <div className="max-w-[1100px] mx-auto flex gap-6">
        {/* Facet sidebar */}
        <div className="hidden lg:block w-56 shrink-0">
          <FacetFilterPanel filters={filters} onChange={setFilters} />
        </div>

        {/* Main content */}
        <div className="flex-1 min-w-0">
          {/* Toolbar: mobile filter toggle + view mode */}
          <div className="flex items-center justify-between mb-4">
            {/* Active filter chips */}
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(filters).filter(([, v]) => v).map(([k, v]) => (
                <span
                  key={k}
                  className="inline-flex items-center gap-1.5 text-[10px] font-semibold px-2.5 py-1 rounded-full cursor-pointer"
                  style={{ background: 'rgba(107,142,35,0.18)', color: '#8DB436' }}
                  onClick={() => setFilters((f) => ({ ...f, [k]: null }))}
                >
                  {String(v)} ✕
                </span>
              ))}
            </div>

            {/* View mode toggle */}
            <div className="flex items-center gap-1 glass rounded-lg p-1">
              {['grid', 'list'].map((m) => (
                <button
                  key={m}
                  onClick={() => setViewMode(m)}
                  className={`px-3 py-1 rounded-md text-xs font-medium border-none cursor-pointer transition-all ${
                    viewMode === m
                      ? 'text-olive-100'
                      : 'text-olive-500 bg-transparent'
                  }`}
                  style={viewMode === m ? { background: 'rgba(107,142,35,0.25)' } : {}}
                >
                  {m === 'grid' ? '⊞' : '≡'}
                </button>
              ))}
            </div>
          </div>

          {/* Loading skeletons */}
          {loading ? (
            <div className={viewMode === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 gap-4' : 'space-y-3'}>
              {[...Array(6)].map((_, i) => (
                <div
                  key={i}
                  className="glass-card rounded-2xl p-5 animate-shimmer"
                  style={{ animationDelay: `${i * 0.08}s`, minHeight: 140 }}
                >
                  <div className="h-4 w-2/3 bg-olive-800 rounded mb-3" />
                  <div className="h-3 w-1/3 bg-olive-900 rounded mb-4" />
                  <div className="flex gap-2">
                    <div className="h-5 w-16 bg-olive-900 rounded-full" />
                    <div className="h-5 w-12 bg-olive-900 rounded-full" />
                  </div>
                </div>
              ))}
            </div>
          ) : documents.length === 0 ? (
            <div className="text-center py-20">
              <div className="text-5xl mb-4 animate-float">📂</div>
              <p className="text-olive-300 text-base font-medium mb-1">
                {Object.values(filters).some(Boolean) ? 'No matching documents' : 'No documents yet'}
              </p>
              <p className="text-olive-500 text-sm">
                {Object.values(filters).some(Boolean)
                  ? 'Try clearing your filters'
                  : 'Upload files to start building your knowledge vault.'}
              </p>
            </div>
          ) : (
            <div className={viewMode === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 gap-4' : 'space-y-3'}>
              {documents.map((doc, i) => (
                <div
                  key={doc.source}
                  className="animate-slide-in"
                  style={{ animationDelay: `${i * 0.04}s` }}
                >
                  <DocumentCard
                    doc={doc}
                    maxChunks={maxChunks}
                    onDelete={handleDelete}
                    deleting={deleting === doc.source}
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
