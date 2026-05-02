# knowledge_vault/retrieval/graph_builder.py
# ============================================================
# Knowledge Graph Builder — The Knowledge Vault
# Extracts entities + relationships from document chunks,
# builds a networkx graph, and renders it with pyvis.
# ============================================================

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import GRAPH_EXTRACT_TOP_K, GRAPH_MAX_ENTITIES

from langchain_core.prompts import ChatPromptTemplate

_SYSTEM_TMPL = """You are a data extraction assistant. Your task is to extract entities and relationships from document excerpts and output them as a structured JSON object.

Output format MUST be exactly this JSON schema:
{{
  "triples": [
    {{"from": "Entity A", "relation": "relates to", "to": "Entity B"}},
    {{"from": "Concept X", "relation": "is a type of", "to": "Category Y"}}
  ]
}}

Rules:
1. Output ONLY valid JSON.
2. Extract at most {max_entities} triples.
3. Entities must be specific nouns (people, places, concepts, technologies).
4. Keep relation labels short (2-5 words).
5. Do NOT include any explanations or markdown outside the JSON object.
"""

_HUMAN_TMPL = """Excerpts from "{source}":
{context}

Extract the entities and relationships and provide the JSON object:"""

_EXTRACT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", _SYSTEM_TMPL),
    ("human", _HUMAN_TMPL),
])
class KnowledgeGraphBuilder:
    """
    Builds an interactive knowledge graph from indexed documents.
    Uses the LLM to extract entity-relation triples, then renders
    them via pyvis into a self-contained HTML file.
    """

    def __init__(self, llm, vector_store):
        self.llm = llm
        self.vector_store = vector_store
        self._parser = StrOutputParser()

    def extract_only(self, text: str, source: str, max_entities: int = GRAPH_MAX_ENTITIES) -> List[Dict[str, str]]:
        """Extract triples from a block of text without rendering."""
        prompt = _EXTRACT_PROMPT.format_messages(
            source=source, context=text[:4000], max_entities=max_entities
        )
        try:
            llm_json = self.llm.bind(format="json") if hasattr(self.llm, "bind") else self.llm
            raw = (llm_json | self._parser).invoke(prompt).strip()
            
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start == -1 or end == 0:
                return []
            
            data = json.loads(raw[start:end])
            return data.get("triples", [])
        except Exception as exc:
            logger.warning(f"Triple extraction failed for '{source}': {exc}")
            return []

    def build_graph(
        self,
        source_name: str | None = None,
        top_k: int = GRAPH_EXTRACT_TOP_K,
        max_entities: int = GRAPH_MAX_ENTITIES,
    ) -> dict:
        """
        Extract triples and render a pyvis graph HTML.

        Args:
            source_name: If given, focus on one document. None = all docs.
            top_k:       Chunks to retrieve for extraction.
            max_entities: Max triples to extract.

        Returns:
            Dict with: html (str), triples (list), node_count, edge_count, error.
        """
        logger.info(f"Building knowledge graph for '{source_name or 'all docs'}'")

        # Get representative chunks
        try:
            if source_name:
                # Get all chunks for this document
                res = self.vector_store._store.get(where={"source": source_name})
                all_docs = res.get("documents", [])
                
                # Sample evenly across the document
                docs = []
                import math
                if all_docs:
                    step = max(1, len(all_docs) / top_k)
                    for i in range(min(top_k, len(all_docs))):
                        idx = math.floor(i * step)
                        docs.append(all_docs[idx])
            else:
                docs = self.vector_store._store.similarity_search(
                    query="main topics, concepts, summary", k=top_k)
        except Exception as exc:
            return self._err(f"Failed to retrieve chunks: {exc}")

        if not docs:
            return self._err("No documents found in the vault.")

        if source_name:
            context = "\n\n---\n\n".join(
                f"[{source_name}]\n{d.strip()}" for d in docs
            )
        else:
            context = "\n\n---\n\n".join(
                f"[{d.metadata.get('source', '?')}]\n{d.page_content.strip()}"
                for d in docs
            )
        label = source_name or "All Documents"

        prompt = _EXTRACT_PROMPT.format_messages(
            source=label, context=context, max_entities=max_entities)

        try:
            # Force JSON format if LLM supports it (Ollama does)
            llm_json = self.llm.bind(format="json") if hasattr(self.llm, "bind") else self.llm
            raw = (llm_json | self._parser).invoke(prompt).strip()
            
            # Extract JSON robustly
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start == -1 or end == 0:
                raise ValueError("No JSON object found in LLM output")
            
            data = json.loads(raw[start:end])
            triples = data.get("triples", [])
            
        except Exception as exc:
            logger.warning(f"Triple extraction failed: {exc}")
            return self._err(f"Could not extract entities: {exc}")

        if not triples:
            return self._err("No entities or relationships were extracted.")

        nodes = set()
        for t in triples:
            nodes.add(t.get("from", "")); nodes.add(t.get("to", ""))
        nodes.discard("")

        node_list = sorted(list(nodes))
        node_map = {name: str(i+1) for i, name in enumerate(node_list)}
        legend_map = {str(i+1): name for i, name in enumerate(node_list)}

        html = self._render_pyvis(triples, label, node_map)

        return {
            "html":       html,
            "triples":    triples,
            "node_count": len(nodes),
            "edge_count": len(triples),
            "node_legend": legend_map,
            "error":      None,
        }

    def _render_pyvis(self, triples: list, title: str, node_map: dict = None) -> str:
        try:
            from pyvis.network import Network
        except ImportError:
            return self._fallback_html(triples, title)

        net = Network(
            height="520px", width="100%",
            bgcolor="#0F1A0F", font_color="#E6EAD1",
            directed=True,
        )
        net.set_options("""{
          "physics": {
            "stabilization": {"iterations": 150},
            "solver": "repulsion",
            "repulsion": {
              "nodeDistance": 250,
              "springLength": 250,
              "centralGravity": 0.1,
              "springConstant": 0.05
            }
          },
          "edges": {
            "arrows": {"to": {"enabled": true, "scaleFactor": 0.5}},
            "color": {"color": "#80956B"},
            "font": {"size": 14, "color": "#E6EAD1", "background": "#1A231A", "strokeWidth": 0},
            "smooth": true
          },
          "nodes": {
            "shape": "dot", "size": 20,
            "color": {
              "background": "#6B8E23", "border": "#E6EAD1",
              "highlight": {"background": "#556B2F", "border": "#FFFFFF"}
            },
            "font": {"size": 16, "color": "#E6EAD1"}
          },
          "interaction": {"hover": true, "navigationButtons": true}
        }""")

        node_set = set()
        for t in triples:
            frm = t.get("from", "").strip()
            to_ = t.get("to", "").strip()
            rel = t.get("relation", "").strip()
            if not frm or not to_:
                continue
                
            frm_label = node_map[frm] if node_map and frm in node_map else frm
            to_label = node_map[to_] if node_map and to_ in node_map else to_

            if frm not in node_set:
                net.add_node(frm, label=frm_label, title=frm)
                node_set.add(frm)
            if to_ not in node_set:
                net.add_node(to_, label=to_label, title=to_)
                node_set.add(to_)
            net.add_edge(frm, to_, title=rel, label=rel)

        with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w") as f:
            net.save_graph(f.name)
            html = Path(f.name).read_text(encoding="utf-8")
            
        custom_css = """
        <style>
        .vis-network:focus { outline: none; }
        .vis-network .vis-navigation .vis-button {
            background-image: none !important;
            background-color: #1F2D1F !important;
            border: 1px solid #556B2F !important;
            border-radius: 8px !important;
            box-shadow: none !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            color: #A3B18A !important;
        }
        .vis-network .vis-navigation .vis-button:hover {
            background-color: #2A3D2A !important;
            border-color: #6B8E23 !important;
            color: #E6EAD1 !important;
        }
        .vis-network .vis-navigation .vis-button.vis-up::after { content: "▲"; }
        .vis-network .vis-navigation .vis-button.vis-down::after { content: "▼"; }
        .vis-network .vis-navigation .vis-button.vis-left::after { content: "◀"; }
        .vis-network .vis-navigation .vis-button.vis-right::after { content: "▶"; }
        .vis-network .vis-navigation .vis-button.vis-zoomIn::after { content: "+"; font-size: 18px; font-weight: bold; }
        .vis-network .vis-navigation .vis-button.vis-zoomOut::after { content: "−"; font-size: 18px; font-weight: bold; }
        .vis-network .vis-navigation .vis-button.vis-zoomExtends::after { content: "⛶"; font-size: 14px; }
        </style>
        """
        html = html.replace("</head>", f"{custom_css}\n</head>")
        return html

    def _fallback_html(self, triples: list, title: str) -> str:
        """Simple HTML table fallback when pyvis is not installed."""
        rows = "".join(
            f"<tr><td>{t.get('from','')}</td>"
            f"<td style='color:#6366f1'>{t.get('relation','')}</td>"
            f"<td>{t.get('to','')}</td></tr>"
            for t in triples
        )
        return f"""<div style='font-family:Inter,sans-serif;color:#e4e4e7;background:#0f0f12;padding:1rem;border-radius:12px'>
<h3 style='color:#a5b4fc'>Knowledge Graph — {title}</h3>
<p style='color:#71717a;font-size:.8rem'>Install <code>pyvis</code> for interactive graph. Showing triples:</p>
<table style='width:100%;border-collapse:collapse;font-size:.85rem'>
<tr style='color:#71717a'><th>From</th><th>Relation</th><th>To</th></tr>
{rows}</table></div>"""

    @staticmethod
    def _err(msg: str) -> dict:
        return {"html": f"<p style='color:#ef4444;padding:1rem'>{msg}</p>",
                "triples": [], "node_count": 0, "edge_count": 0, "error": msg}
