// frontend/src/components/GraphPanel.jsx
import { useState, useEffect, useRef, useCallback } from 'react';
import cytoscape from 'cytoscape';
import { buildGraph, getDocuments } from '../api/client';

export default function GraphPanel() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState('All Documents');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const containerRef = useRef(null);
  const cyRef = useRef(null);

  useEffect(() => {
    getDocuments()
      .then(setDocuments)
      .catch(() => setDocuments([]));
  }, []);

  useEffect(() => {
    if (!graphData || !containerRef.current) return;

    const elements = [
      ...graphData.nodes.map((n) => ({
        data: { id: n.id, label: n.label },
      })),
      ...graphData.edges.map((e, i) => ({
        data: { id: `e${i}`, source: e.source, target: e.target, label: e.label },
      })),
    ];

    if (cyRef.current) cyRef.current.destroy();

    cyRef.current = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: 'node',
          style: {
            'background-color': '#6B8E23',
            'background-opacity': 0.85,
            'border-color': 'rgba(141,180,54,0.5)',
            'border-width': 2,
            label: 'data(label)',
            color: '#E6EAD1',
            'font-size': '14px',
            'font-family': 'Inter, sans-serif',
            'font-weight': 500,
            'text-wrap': 'wrap',
            'text-max-width': '120px',
            'text-valign': 'bottom',
            'text-margin-y': 10,
            width: 48,
            height: 48,
            'overlay-opacity': 0,
            'text-background-color': '#0a0f0a',
            'text-background-opacity': 0.7,
            'text-background-padding': '4px',
            'text-background-shape': 'roundrectangle',
          },
        },
        {
          selector: 'node:hover',
          style: {
            'background-color': '#8DB436',
            'border-color': '#E6EAD1',
            'border-width': 3,
            width: 56,
            height: 56,
            'font-size': '16px',
            'z-index': 999,
          },
        },
        {
          selector: 'edge',
          style: {
            width: 1.2,
            'line-color': 'rgba(107,142,35,0.3)',
            'target-arrow-color': 'rgba(107,142,35,0.4)',
            'target-arrow-shape': 'triangle',
            'arrow-scale': 0.8,
            'curve-style': 'bezier',
            label: 'data(label)',
            color: 'rgba(163,177,138,0.9)',
            'font-size': '12px',
            'font-family': 'Inter, sans-serif',
            'font-weight': 500,
            'text-rotation': 'autorotate',
            'text-margin-y': -10,
            'text-background-color': '#0a0f0a',
            'text-background-opacity': 0.85,
            'text-background-padding': '4px',
          },
        },
        {
          selector: 'node:selected',
          style: {
            'background-color': '#E6EAD1',
            'border-color': '#6B8E23',
            'border-width': 3,
            color: '#0a0f0a',
          },
        },
      ],
      layout: {
        name: 'cose',
        animate: true,
        animationDuration: 800,
        nodeRepulsion: function( node ){ return 400000; },
        nodeOverlap: 20,
        idealEdgeLength: function( edge ){ return 250; },
        edgeElasticity: function( edge ){ return 100; },
        nestingFactor: 5,
        gravity: 80,
        numIter: 1000,
        initialTemp: 200,
        coolingFactor: 0.95,
        minTemp: 1.0,
        padding: 50,
      },
      minZoom: 0.2,
      maxZoom: 4,
      wheelSensitivity: 0.25,
    });

    return () => {
      if (cyRef.current) {
        cyRef.current.destroy();
        cyRef.current = null;
      }
    };
  }, [graphData]);

  const handleBuildGraph = useCallback(async () => {
    setLoading(true);
    setError(null);
    setGraphData(null);

    try {
      const source = selectedDoc === 'All Documents' ? null : selectedDoc;
      const result = await buildGraph(source);
      if (result.error) setError(result.error);
      else setGraphData(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [selectedDoc]);

  return (
    <div className="max-w-[1100px] mx-auto px-6 py-8 animate-fade-in">
      {/* Header */}
      <div className="text-center mb-6">
        <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl mb-4 animate-float"
          style={{ background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))', border: '1px solid rgba(107,142,35,0.15)' }}>
          <span className="text-2xl">🧬</span>
        </div>
        <h2 className="text-2xl font-bold gradient-text mb-1">Knowledge Graph</h2>
        <p className="text-olive-400 text-sm">Visualize entity relationships from your documents</p>
      </div>

      {/* Controls */}
      <div className="flex items-end gap-4 mb-6">
        <div className="flex-1">
          <label className="block text-[10px] font-semibold text-olive-500 uppercase tracking-[0.1em] mb-2">
            Source Document
          </label>
          <select
            value={selectedDoc}
            onChange={(e) => setSelectedDoc(e.target.value)}
            className="input-field w-full px-4 py-3 text-sm"
          >
            <option value="All Documents">All Documents</option>
            {documents.map((d) => (
              <option key={d.source} value={d.source}>{d.source}</option>
            ))}
          </select>
        </div>
        <button
          onClick={handleBuildGraph}
          disabled={loading}
          className="btn-primary px-8 py-3 text-sm"
        >
          {loading ? (
            <span className="flex items-center gap-2"><span className="animate-spin">⏳</span> Building…</span>
          ) : 'Build Graph'}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-900/20 border border-red-500/20 text-red-300 rounded-xl px-4 py-3 text-sm mb-4 animate-fade-in">
          ❌ {error}
        </div>
      )}

      {/* Stats */}
      {graphData && (
        <div className="flex gap-6 mb-4 animate-fade-in">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full" style={{ background: 'linear-gradient(135deg, #6B8E23, #8DB436)' }} />
            <span className="text-sm text-olive-300">
              <span className="font-bold text-olive-accent">{graphData.node_count}</span> entities
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-6 h-[2px] rounded-full bg-olive-accent opacity-50" />
            <span className="text-sm text-olive-300">
              <span className="font-bold text-olive-accent">{graphData.edge_count}</span> relationships
            </span>
          </div>
        </div>
      )}

      {/* Graph container */}
      <div
        ref={containerRef}
        className="w-full rounded-2xl"
        style={{
          height: '550px',
          display: graphData ? 'block' : 'none',
          background: 'linear-gradient(135deg, rgba(8,13,8,0.9), rgba(15,26,15,0.8))',
          border: '1px solid rgba(107,142,35,0.1)',
          boxShadow: '0 8px 40px rgba(0,0,0,0.3)',
        }}
      />

      {!graphData && !loading && !error && (
        <div
          className="w-full rounded-2xl flex items-center justify-center"
          style={{
            height: '550px',
            background: 'linear-gradient(135deg, rgba(8,13,8,0.9), rgba(15,26,15,0.8))',
            border: '1px solid rgba(107,142,35,0.08)',
          }}
        >
          <div className="text-center">
            <div className="text-5xl mb-4 opacity-30">🧬</div>
            <p className="text-olive-500 text-sm">Select a source and click "Build Graph"</p>
          </div>
        </div>
      )}

      {loading && (
        <div
          className="w-full rounded-2xl flex items-center justify-center"
          style={{
            height: '550px',
            background: 'linear-gradient(135deg, rgba(8,13,8,0.9), rgba(15,26,15,0.8))',
            border: '1px solid rgba(107,142,35,0.08)',
          }}
        >
          <div className="text-center animate-fade-in">
            <div className="text-4xl mb-3 animate-spin">🧬</div>
            <p className="text-olive-300 text-sm font-medium">Extracting entities…</p>
            <p className="text-olive-500 text-xs mt-1">This may take a moment</p>
          </div>
        </div>
      )}
    </div>
  );
}
