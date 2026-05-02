// frontend/src/components/UploadPanel.jsx
import { useState, useRef } from 'react';
import { uploadFile, uploadUrl } from '../api/client';

export default function UploadPanel() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState([]);
  const [urlInput, setUrlInput] = useState('');
  const [urlLoading, setUrlLoading] = useState(false);
  const [urlResult, setUrlResult] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef(null);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const droppedFiles = Array.from(e.dataTransfer.files);
    setFiles((prev) => [...prev, ...droppedFiles]);
  };

  const handleFileSelect = (e) => {
    const selected = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...selected]);
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setResults([]);

    const uploadResults = [];
    for (const file of files) {
      try {
        const res = await uploadFile(file);
        uploadResults.push({ name: file.name, ...res });
      } catch (err) {
        uploadResults.push({ name: file.name, status: 'error', error: err.message });
      }
    }

    setResults(uploadResults);
    setFiles([]);
    setUploading(false);
  };

  const handleUrlIngest = async () => {
    if (!urlInput.trim()) return;
    setUrlLoading(true);
    setUrlResult(null);

    try {
      const res = await uploadUrl(urlInput.trim());
      setUrlResult(res);
      setUrlInput('');
    } catch (err) {
      setUrlResult({ status: 'error', error: err.message });
    } finally {
      setUrlLoading(false);
    }
  };

  const formatSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="max-w-[700px] mx-auto px-6 py-8 animate-fade-in">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{ background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))', border: '1px solid rgba(107,142,35,0.15)' }}>
          <span className="text-2xl">📤</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Upload Documents</h2>
        <p className="text-olive-400 text-sm">Feed your vault with knowledge</p>
      </div>

      {/* File Upload Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`glass-card rounded-2xl p-12 text-center cursor-pointer transition-all duration-300 ${
          dragOver ? 'scale-[1.01]' : ''
        }`}
        style={dragOver ? {
          borderColor: 'rgba(107,142,35,0.5)',
          background: 'linear-gradient(135deg, rgba(107,142,35,0.08), rgba(85,107,47,0.04))',
          boxShadow: '0 8px 40px rgba(107,142,35,0.15)',
        } : {}}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.docx,.html"
          onChange={handleFileSelect}
          className="hidden"
        />
        <div className="relative inline-block mb-4">
          <div className="text-5xl animate-float">📁</div>
          <div className="absolute -bottom-1 -right-2 w-6 h-6 rounded-full flex items-center justify-center text-xs"
            style={{ background: 'linear-gradient(135deg, #6B8E23, #556B2F)' }}>
            +
          </div>
        </div>
        <p className="text-olive-200 text-sm font-medium mb-1">
          Drop files here or click to browse
        </p>
        <p className="text-olive-500 text-xs">
          PDF • TXT • MD • DOCX • HTML
        </p>
      </div>

      {/* Selected files list */}
      {files.length > 0 && (
        <div className="mt-5 space-y-2 animate-fade-in">
          {files.map((f, i) => (
            <div
              key={i}
              className="glass-card flex items-center justify-between rounded-xl px-4 py-3 w-full"
            >
              <div className="flex items-center gap-3 min-w-0 flex-1">
                <span className="text-olive-accent shrink-0">📄</span>
                <div className="min-w-0 flex-1">
                  <span className="text-sm text-olive-200 truncate block">{f.name}</span>
                  <span className="text-[11px] text-olive-500">{formatSize(f.size)}</span>
                </div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setFiles((prev) => prev.filter((_, idx) => idx !== i));
                }}
                className="text-olive-500 hover:text-red-400 text-sm cursor-pointer bg-transparent border-none transition-colors"
              >
                ✕
              </button>
            </div>
          ))}
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="btn-primary w-full py-3 text-sm mt-3"
          >
            {uploading ? (
              <span className="flex items-center justify-center gap-2">
                <span className="animate-spin">⏳</span> Ingesting…
              </span>
            ) : (
              `Ingest ${files.length} file${files.length > 1 ? 's' : ''}`
            )}
          </button>
        </div>
      )}

      {/* Upload results */}
      {results.length > 0 && (
        <div className="mt-5 space-y-2 animate-fade-in">
          {results.map((r, i) => (
            <div
              key={i}
              className={`rounded-xl px-4 py-3 text-sm flex items-center gap-3 ${
                r.status === 'success'
                  ? 'bg-green-900/20 border border-green-500/20 text-green-300'
                  : r.status === 'skipped'
                  ? 'bg-yellow-900/20 border border-yellow-500/20 text-yellow-300'
                  : 'bg-red-900/20 border border-red-500/20 text-red-300'
              }`}
            >
              <span>{r.status === 'success' ? '✅' : r.status === 'skipped' ? '⏭️' : '❌'}</span>
              <div>
                <span className="font-medium">{r.name}</span>
                {r.chunks_added > 0 && <span className="text-olive-400 ml-2">+{r.chunks_added} chunks</span>}
                {r.error && <span className="block text-xs mt-0.5 opacity-75">{r.error}</span>}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Divider */}
      <div className="flex items-center gap-4 my-8">
        <div className="flex-1 border-t border-olive-700" />
        <span className="text-xs text-olive-500 uppercase tracking-wider">or</span>
        <div className="flex-1 border-t border-olive-700" />
      </div>

      {/* URL Ingestion */}
      <div className="text-center mb-5">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl mb-3"
          style={{ background: 'linear-gradient(135deg, rgba(107,142,35,0.15), rgba(85,107,47,0.08))', border: '1px solid rgba(107,142,35,0.1)' }}>
          <span className="text-xl">🌐</span>
        </div>
        <h3 className="text-lg font-semibold text-olive-100">Ingest from URL</h3>
        <p className="text-olive-500 text-xs mt-0.5">Extract and index web page content</p>
      </div>

      <div className="flex gap-3">
        <input
          type="url"
          value={urlInput}
          onChange={(e) => setUrlInput(e.target.value)}
          placeholder="https://example.com/article"
          className="input-field flex-1 px-4 py-3 text-sm"
          onKeyDown={(e) => e.key === 'Enter' && handleUrlIngest()}
        />
        <button
          onClick={handleUrlIngest}
          disabled={!urlInput.trim() || urlLoading}
          className="btn-primary px-6 py-3 text-sm whitespace-nowrap"
        >
          {urlLoading ? '⏳' : 'Ingest'}
        </button>
      </div>

      {urlResult && (
        <div
          className={`mt-3 rounded-xl px-4 py-3 text-sm flex items-center gap-3 animate-fade-in ${
            urlResult.status === 'success'
              ? 'bg-green-900/20 border border-green-500/20 text-green-300'
              : 'bg-red-900/20 border border-red-500/20 text-red-300'
          }`}
        >
          <span>{urlResult.status === 'success' ? '✅' : '❌'}</span>
          <div>
            {urlResult.status === 'success'
              ? <span>{urlResult.source} <span className="text-olive-400">+{urlResult.chunks_added} chunks</span></span>
              : <span>{urlResult.error || 'Ingestion failed'}</span>}
          </div>
        </div>
      )}
    </div>
  );
}
