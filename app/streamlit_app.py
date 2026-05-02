# knowledge_vault/app/streamlit_app.py
import sys, shutil, tempfile, json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import importlib, sys, config
if "config" in sys.modules:
    importlib.reload(sys.modules["config"])
if "ingestion.ingestor" in sys.modules:
    importlib.reload(sys.modules["ingestion.ingestor"])
if "ingestion.url_ingestor" in sys.modules:
    importlib.reload(sys.modules["ingestion.url_ingestor"])
if "retrieval.prompt_templates" in sys.modules:
    importlib.reload(sys.modules["retrieval.prompt_templates"])
if "retrieval.graph_builder" in sys.modules:
    importlib.reload(sys.modules["retrieval.graph_builder"])
if "retrieval.query_engine" in sys.modules:
    importlib.reload(sys.modules["retrieval.query_engine"])
from config import APP_TITLE, APP_TAGLINE, CORE_LEDGER_DIR, SUPPORTED_EXTENSIONS, LLM_OLLAMA_MODEL

st.set_page_config(page_title="Knowledge Vault", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")

# ── Theme tokens (Olive Green) ───────────────────────────────
_OLIVE = {
    "bg":        "#0F1A0F",
    "sidebar":   "#1A231A",
    "card":      "#1F2D1F",
    "border":    "#2A3D2A",
    "border2":   "#354B35",
    "text":      "#E6EAD1",
    "muted":     "#A3B18A",
    "subtle":    "#80956B",
    "accent":    "#6B8E23",
    "accent2":   "#556B2F",
    "accent_bg": "#1F2D1F",
    "accent_bd": "#556B2F",
    "accent_t":  "#E6EAD1",
    "user_msg":  "#2A3D2A",
    "asst_msg":  "#1F2D1F",
    "green":     "#6B8E23",
    "red":       "#ef4444",
    "yellow":    "#eab308",
}

def _init_state():
    defaults = {
        "messages": [], "engine": None, "vault_stats": None, "engine_error": None,
        "pending_question": None, "sidebar_collapsed": False, "doc_list": [],
        "current_page": "Home"
    }
    for k, v in defaults.items():
        if k not in st.session_state: st.session_state[k] = v

_init_state()

@st.cache_resource(show_spinner="Loading models into memory…")
def load_engine():
    from retrieval.query_engine import QueryEngine
    return QueryEngine()

def get_engine():
    if "cache_cleared_once" not in st.session_state:
        st.cache_resource.clear()
        st.session_state.cache_cleared_once = True
        st.session_state.engine = None
    if st.session_state.engine is None and st.session_state.engine_error is None:
        try:
            st.session_state.engine = load_engine()
            st.session_state.vault_stats = st.session_state.engine.get_vault_stats()
            st.session_state.doc_list = st.session_state.engine.get_documents_list()
        except Exception as e:
            st.session_state.engine_error = str(e)
    return st.session_state.engine

@st.cache_resource
def get_tag_manager():
    from ingestion.tag_manager import TagManager
    return TagManager()

def _render_source_pills(sources: list):
    if not sources: return
    pills_html = "".join(f'<span class="kv-src-pill">📄 {s["source"]}</span>' for s in sources)
    st.markdown(f'<div class="kv-sources">{pills_html}</div>', unsafe_allow_html=True)

def _render_followups(followups: list, msg_index: int):
    if not followups: return
    st.markdown('<div class="kv-fu-label">Suggested follow-ups</div>', unsafe_allow_html=True)
    cols = st.columns(min(len(followups), 3))
    for i, q in enumerate(followups[:3]):
        with cols[i]:
            if st.button(f"↗ {q}", key=f"fu_{msg_index}_{i}"):
                st.session_state.pending_question = q
                st.rerun()

def _highlight_keywords(text: str) -> str: return text

def _inject_css():
    T = _OLIVE
    collapsed = st.session_state.sidebar_collapsed
    sb_width = "88px" if collapsed else "260px"
    hide_text_css = "display: none !important;" if collapsed else ""
    icon_justify = "center" if collapsed else "flex-start"
    align_text = "center" if collapsed else "left"
    
    st.markdown(f'''
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{{box-sizing:border-box;}}
html,body,[data-testid="stAppViewContainer"]{{
font-family:'Inter',system-ui,sans-serif!important;
background:{T['bg']}!important;color:{T['text']}!important;
}}
header,[data-testid="collapsedControl"]{{display:none!important;}}
[data-testid="stSidebar"]{{
background:{T['sidebar']}!important;border-right:1px solid {T['border2']}!important;
min-width:{sb_width}!important;max-width:{sb_width}!important;
transform:none!important;margin-left:0!important;
transition:min-width .3s,max-width .3s;
}}
[data-testid="stSidebar"]>div:first-child{{padding:1.25rem .75rem 2rem;overflow-x:hidden;}}
.kv-brand{{display:flex;align-items:center;gap:.625rem;margin-bottom:2rem;justify-content:{icon_justify};}}
.kv-brand-icon{{width:32px;height:32px;border-radius:8px;
background:{T['accent']};color:{T['bg']};
display:flex;align-items:center;justify-content:center;
font-size:1.1rem;flex-shrink:0;}}
.kv-brand-text{{display:flex;flex-direction:column;{hide_text_css}}}
.kv-brand-name{{font-size:.95rem;font-weight:700;color:{T['text']};white-space:nowrap;}}
.nav-item-btn{{width:100%;text-align:left;background:transparent;border:none;
color:{T['muted']};padding:.6rem .5rem;border-radius:8px;
display:flex;align-items:center;gap:.75rem;cursor:pointer;
font-size:.9rem;font-family:'Inter',sans-serif;margin-bottom:.25rem;
transition:background .2s,color .2s;justify-content:{icon_justify};}}
.nav-item-btn:hover{{background:{T['card']};color:{T['text']};}}
.nav-item-btn.active{{background:{T['card']};color:{T['accent']};font-weight:600;}}
.nav-icon{{font-size:1.1rem;flex-shrink:0;}}
.nav-label{{white-space:nowrap;{hide_text_css}}}
.top-bar{{display:flex;align-items:center;justify-content:space-between;
padding:1rem 2rem;background:{T['sidebar']};border-bottom:1px solid {T['border2']};}}
.top-bar-left{{display:flex;align-items:center;gap:1rem;}}
.top-bar-title{{font-size:1.1rem;font-weight:600;color:{T['text']};}}
.top-bar-right{{display:flex;align-items:center;gap:1rem;}}
.toggle-btn{{background:transparent;border:none;color:{T['muted']};font-size:1.2rem;cursor:pointer;}}
.toggle-btn:hover{{color:{T['text']};}}
.kv-chat-wrap{{max-width:800px;margin:0 auto;padding:2rem 1.5rem 8rem;display:flex;flex-direction:column;gap:1.5rem;}}
.kv-turn{{display:flex;flex-direction:column;gap:.3rem;}}
.kv-user-wrap{{display:flex;justify-content:flex-end;}}
.kv-user-msg{{background:{T['user_msg']};color:{T['text']};
border-radius:18px 18px 4px 18px;padding:.75rem 1rem;
font-size:.9rem;line-height:1.5;max-width:85%;}}
.kv-asst-wrap{{display:flex;justify-content:flex-start;gap:.75rem;}}
.kv-asst-avatar{{width:30px;height:30px;border-radius:50%;
background:{T['accent']};color:{T['bg']};
display:flex;align-items:center;justify-content:center;font-size:.8rem;flex-shrink:0;margin-top:2px;}}
.kv-asst-msg{{background:transparent;color:{T['text']};
padding:.75rem 0;font-size:.95rem;line-height:1.6;max-width:85%;}}
[data-testid="stChatInput"]{{background:transparent!important;border-top:1px solid {T['border2']}!important;padding:1rem 2rem!important;}}
[data-testid="stChatInput"] textarea{{background:transparent!important;border:none!important;color:{T['text']}!important;font-size:.95rem!important;padding:0!important;outline:none!important;box-shadow:none!important;}}
[data-testid="stChatInput"] button{{background:{T['accent']}!important;border-radius:50%!important;width:36px!important;height:36px!important;display:flex;align-items:center;justify-content:center;color:{T['bg']}!important;border:none!important;transition:transform .2s!important;}}
[data-testid="stChatInput"] button:hover{{transform:scale(1.05)!important;}}
[data-testid="stChatInput"] svg{{fill:{T['bg']}!important;}}
.kv-src-pill{{display:inline-flex;align-items:center;gap:.2rem;
background:{T['card']};border:1px solid {T['border']};
color:{T['muted']};font-size:.65rem;font-weight:500;
padding:.18rem .5rem;border-radius:99px;margin:.1rem;}}
.stButton button[kind="primary"]{{background:{T['accent']}!important;border:none!important;border-radius:10px!important;color:{T['bg']}!important;font-weight:600!important;}}
.stButton button[kind="secondary"],.stButton button:not([kind]){{background:{T['card']}!important;border:1px solid {T['border']}!important;border-radius:10px!important;color:{T['text']}!important;}}
[data-testid="stSidebar"] .stButton button {{ padding: 0.5rem !important; }}
[data-testid="stSidebar"] .stButton button div {{ justify-content: {icon_justify} !important; width: 100%; }}
[data-testid="stSidebar"] .stButton button p {{ text-align: {align_text} !important; margin: 0; }}
[data-testid="stFileUploader"]{{background:{T['card']}!important;border:1px dashed {T['border']}!important;border-radius:12px!important;}}
.stTextInput>div>div>input,.stSelectbox>div>div{{background:{T['card']}!important;border:1px solid {T['border']}!important;border-radius:10px!important;color:{T['text']}!important;}}
.stTextInput>div>div>input:focus,.stSelectbox>div>div:focus{{border-color:{T['accent']}!important;box-shadow:0 0 0 1px {T['accent']}!important;}}
/* Remove gaps from columns */
[data-testid="column"] {{ padding: 0 !important; }}
/* Welcome header */
.welcome-header {{ text-align:center; padding: 4rem 2rem; }}
.welcome-icon {{ font-size: 3rem; color: {T['accent']}; margin-bottom: 1rem; }}
.welcome-title {{ font-size: 1.8rem; font-weight: 600; color: {T['text']}; margin-bottom: .5rem; }}
.welcome-sub {{ font-size: .95rem; color: {T['muted']}; }}
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{ background: {T['bg']} !important; border: none !important; padding-bottom: 0 !important; }}
[data-testid="stChatInput"] {{ background: {T['bg']} !important; border: none !important; padding: 1rem 2rem 1rem !important; }}
[data-testid="stChatInput"] > div {{ background: {T['card']} !important; border: 1px solid {T['border2']} !important; border-radius: 24px !important; padding: 0.2rem 1rem !important; transition: border-color 0.2s, box-shadow 0.2s; }}
[data-testid="stChatInput"] > div:focus-within {{ border-color: {T['accent']} !important; box-shadow: 0 0 0 1px {T['accent']} !important; }}
[data-testid="stChatInput"] > div div {{ background: transparent !important; border: none !important; box-shadow: none !important; }}
[data-testid="stChatInput"] textarea {{ background: transparent !important; border: none !important; color: {T['text']} !important; font-size: .95rem !important; box-shadow: none !important; padding: 0.4rem 0 !important; margin: 0 !important; }}
[data-testid="stChatInput"] textarea::placeholder {{ color: {T['muted']} !important; opacity: 1 !important; font-weight: 500; }}
</style>
    ''', unsafe_allow_html=True)

_inject_css()
engine = get_engine()
tm = get_tag_manager()

# ── Sidebar Navigation ────────────────────────────────────────
with st.sidebar:
    st.markdown('''
    <div class="kv-brand">
      <div class="kv-brand-icon">🌿</div>
      <div class="kv-brand-text">
        <div class="kv-brand-name">Knowledge Vault</div>
      </div>
    </div>
    ''', unsafe_allow_html=True)
    
    nav_items = [
        {"id": "Home", "icon": "🏠", "label": "Home"},
        {"id": "Upload", "icon": "☁️", "label": "Upload"},
        {"id": "Documents", "icon": "📄", "label": "Documents"},
        {"id": "Summarize", "icon": "📝", "label": "Summarize"},
        {"id": "Compare", "icon": "⚖️", "label": "Compare"},
        {"id": "Graph", "icon": "🕸️", "label": "Graph"},
        {"id": "Analytics", "icon": "📊", "label": "Analytics"},
    ]
    
    for item in nav_items:
        is_active = st.session_state.current_page == item["id"]
        cls = "nav-item-btn active" if is_active else "nav-item-btn"
        label_html = f'<div class="nav-label">{item["label"]}</div>'
        html = f'<button class="{cls}" onclick="window.parent.postMessage({{type: \'nav\', id: \'{item["id"]}\'}}, \'*\')"><div class="nav-icon">{item["icon"]}</div>{label_html}</button>'
        
        # We use Streamlit buttons styled with invisible CSS hack so we can capture clicks
        btn_text = f"{item['icon']} {item['label']}" if not st.session_state.sidebar_collapsed else item['icon']
        if st.button(btn_text, key=f"nav_{item['id']}", use_container_width=True):
            st.session_state.current_page = item["id"]
            st.rerun()

# ── Top Bar ───────────────────────────────────────────────────
tcol1, tcol2, tcol3 = st.columns([1, 10, 1])
with tcol1:
    if st.button("☰", key="toggle_btn", help="Toggle Sidebar", type="primary"):
        st.session_state.sidebar_collapsed = not st.session_state.sidebar_collapsed
        st.rerun()
with tcol2:
    st.markdown(f"<div style='padding-top:0.2rem;font-weight:700;font-size:2.8rem;letter-spacing:1px;line-height:1.2;color:#E6EAD1;text-align:center;'>Knowledge Vault</div>", unsafe_allow_html=True)

st.markdown("<hr style='margin-top:0.5rem;margin-bottom:0;border-color:#354B35;'>", unsafe_allow_html=True)

# ── Main Content ──────────────────────────────────────────────
page = st.session_state.current_page

if page == "Home":
    st.markdown('<div class="kv-chat-wrap">', unsafe_allow_html=True)
    if not st.session_state.messages:
        st.markdown('''
        <div class="welcome-header">
          <div class="welcome-icon">🌿</div>
          <div class="welcome-title">Welcome to Knowledge Vault</div>
          <div class="welcome-sub">Ask questions, compare documents, or generate summaries locally.</div>
        </div>
        ''', unsafe_allow_html=True)

    for idx, msg in enumerate(st.session_state.messages):
        if msg["role"] == "user":
            st.markdown(f'<div class="kv-turn"><div class="kv-user-wrap"><div class="kv-user-msg">{msg["content"]}</div></div></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="kv-turn"><div class="kv-asst-wrap"><div class="kv-asst-avatar">🌿</div><div class="kv-asst-msg">{_highlight_keywords(msg["content"])}</div></div></div>', unsafe_allow_html=True)
            _render_source_pills(msg.get("sources", []))
            _render_followups(msg.get("followups", []), idx)
    st.markdown('</div>', unsafe_allow_html=True)

    prefill = st.session_state.pop("pending_question", None) or ""
    question = st.chat_input("Ask anything...", disabled=(engine is None))
    if prefill and not question: question = prefill

    if question and engine:
        st.session_state.messages.append({"role": "user", "content": question})
        st.rerun()

    if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
        q = st.session_state.messages[-1]["content"]
        hist = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
        
        asst_placeholder = st.empty()
        streamed = ""
        
        with st.spinner("Searching..."):
            res = engine.query(q, chat_history=hist)
        
        for token in engine.stream_query(q, chat_history=hist):
            streamed += token
            asst_placeholder.markdown(f'<div class="kv-turn"><div class="kv-asst-wrap"><div class="kv-asst-avatar">🌿</div><div class="kv-asst-msg">{streamed}▌</div></div></div>', unsafe_allow_html=True)
        
        asst_placeholder.markdown(f'<div class="kv-turn"><div class="kv-asst-wrap"><div class="kv-asst-avatar">🌿</div><div class="kv-asst-msg">{_highlight_keywords(streamed)}</div></div></div>', unsafe_allow_html=True)

        followups = []
        if streamed.strip():
            followups = engine.suggest_followups(q, streamed)

        st.session_state.messages.append({
            "role": "assistant", "content": streamed,
            "sources": res.get("sources", []), "followups": followups
        })
        st.rerun()

elif page == "Upload":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">☁️ Upload Documents</h3>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader("Drop files", type=[e.lstrip(".") for e in SUPPORTED_EXTENSIONS], accept_multiple_files=True)
    if uploaded_files and st.button("Ingest Files", type="primary"):
        from ingestion.ingestor import KnowledgeVaultIngestor
        ingestor = KnowledgeVaultIngestor(vector_store=engine.vector_store if engine else None)
        with st.spinner("Ingesting..."):
            for uploaded in uploaded_files:
                suffix = Path(uploaded.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uploaded.getbuffer())
                    tmp_path = Path(tmp.name)
                dest = CORE_LEDGER_DIR / uploaded.name
                shutil.copy(tmp_path, dest)
                tmp_path.unlink()
                ingestor.ingest_file(dest)
        if engine:
            st.session_state.vault_stats = engine.get_vault_stats()
            st.session_state.doc_list = engine.get_documents_list()
        st.success("Ingestion complete.")
    st.markdown('<hr style="border-color:#354B35;margin:2rem 0;"><h3 style="text-align:center;">🌐 Ingest URL</h3>', unsafe_allow_html=True)
    url_input = st.text_input("URL", placeholder="https://...")
    if st.button("Ingest URL", type="primary", disabled=not url_input.strip()):
        from ingestion.url_ingestor import URLIngestor
        url_ingestor = URLIngestor(vector_store=engine.vector_store if engine else None)
        with st.spinner("Fetching..."):
            res = url_ingestor.ingest_url(url_input.strip())
        if engine and res["status"] == "success":
            st.session_state.vault_stats = engine.get_vault_stats()
            st.session_state.doc_list = engine.get_documents_list()
            st.success("URL Ingresion complete.")
    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Documents":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">📄 Managed Documents</h3>', unsafe_allow_html=True)
    doc_list = st.session_state.doc_list or []
    if doc_list:
        for d in doc_list:
            src = d["source"]
            tags = tm.get_tags(src)
            tags_html = "".join(f'<span class="kv-src-pill">{t}</span>' for t in tags)
            
            with st.container():
                col1, col2 = st.columns([5, 1])
                with col1:
                    st.markdown(f'''
                    <div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1rem;border-radius:10px;margin-bottom:0.5rem;display:flex;justify-content:space-between;align-items:center;">
                      <div><strong style="color:#E6EAD1;">{src}</strong> <br><span style="color:#A3B18A;font-size:0.8rem;">{d["chunk_count"]} chunks</span></div>
                      <div>{tags_html}</div>
                    </div>
                    ''', unsafe_allow_html=True)
                with col2:
                    st.markdown("<div style='height: 1.1rem;'></div>", unsafe_allow_html=True)
                    if st.button("🗑️ Remove", key=f"del_{src}", use_container_width=True):
                        if engine:
                            success = engine.delete_document(src)
                            if success:
                                st.session_state.doc_list = engine.get_documents_list()
                                st.session_state.vault_stats = engine.get_vault_stats()
                                st.rerun()
                            else:
                                st.error(f"Failed to delete {src}")
    else:
        st.info("No documents ingested yet.")
    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Summarize":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">📝 Smart Summarization</h3>', unsafe_allow_html=True)
    doc_list = st.session_state.doc_list or []
    if doc_list:
        s_doc = st.selectbox("Document", [d["source"] for d in doc_list])
        s_mode = st.selectbox("Mode", ["short", "bullets", "highlights"])
        if st.button("Generate Summary", type="primary"):
            with st.spinner("Summarizing..."):
                res = engine.summarize(s_doc, s_mode)
            st.markdown(f'<div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1.5rem;border-radius:12px;margin-top:1rem;color:#E6EAD1;white-space:pre-wrap;">{res["summary"]}</div>', unsafe_allow_html=True)
    else:
        st.info("Ingest documents to summarize.")
    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Compare":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">⚖️ Multi-Document Comparison</h3>', unsafe_allow_html=True)
    doc_list = st.session_state.doc_list or []
    if len(doc_list) >= 2:
        c_doc1 = st.selectbox("Document A", [d["source"] for d in doc_list])
        c_doc2 = st.selectbox("Document B", [d["source"] for d in doc_list], index=1)
        c_focus = st.text_input("Focus (optional)", placeholder="e.g. pricing, terms...")
        if st.button("Compare", type="primary"):
            with st.spinner("Comparing..."):
                res = engine.compare_documents(c_doc1, c_doc2, c_focus or "general overview")
            st.markdown(f'<div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1.5rem;border-radius:12px;margin-top:1rem;color:#E6EAD1;white-space:pre-wrap;">{res["comparison"]}</div>', unsafe_allow_html=True)
    else:
        st.info("Ingest at least 2 documents to compare.")
    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Graph":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">🕸️ Knowledge Graph</h3>', unsafe_allow_html=True)
    doc_list = st.session_state.doc_list or []
    if doc_list:
        g_doc = st.selectbox("Source", ["All Documents"] + [d["source"] for d in doc_list])
        if st.button("Build Graph", type="primary"):
            with st.spinner("Extracting entities..."):
                src = None if g_doc == "All Documents" else g_doc
                res = engine.build_knowledge_graph(src)
            if res["error"]: st.error(res["error"])
            else:
                st.success(f"Extracted {res['node_count']} nodes & {res['edge_count']} edges.")
                
                col1, col2 = st.columns([1, 4])
                with col1:
                    st.markdown("##### Node Legend")
                    if "node_legend" in res:
                        legend_html = "<div style='max-height: 520px; overflow-y: auto; padding-right: 10px;'>"
                        for idx, name in res["node_legend"].items():
                            legend_html += f"<div style='margin-bottom: 6px;'><strong style='color:#6B8E23; font-size: 1.1rem;'>{idx}</strong> <span style='font-size:0.9rem;'>{name}</span></div>"
                        legend_html += "</div>"
                        st.markdown(legend_html, unsafe_allow_html=True)
                with col2:
                    components.html(res["html"], height=550)
    else:
        st.info("Ingest documents to build graph.")
    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Analytics":
    st.markdown('<div class="kv-chat-wrap"><h3 style="text-align:center;">📊 Analytics Dashboard</h3>', unsafe_allow_html=True)
    if engine:
        stats = engine.get_analytics_summary()
        c1, c2, c3 = st.columns(3)
        c1.markdown(f'<div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1rem;border-radius:10px;text-align:center;"><div style="font-size:2rem;color:#6B8E23;font-weight:700;">{stats["total_queries"]}</div><div style="color:#A3B18A;font-size:0.8rem;">Total Queries</div></div>', unsafe_allow_html=True)
        c2.markdown(f'<div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1rem;border-radius:10px;text-align:center;"><div style="font-size:2rem;color:#6B8E23;font-weight:700;">{stats["avg_response_s"]}s</div><div style="color:#A3B18A;font-size:0.8rem;">Avg Response</div></div>', unsafe_allow_html=True)
        c3.markdown(f'<div style="background:#1F2D1F;border:1px solid #2A3D2A;padding:1rem;border-radius:10px;text-align:center;"><div style="font-size:2rem;color:#6B8E23;font-weight:700;">{stats["context_hit_rate"]}%</div><div style="color:#A3B18A;font-size:0.8rem;">Hit Rate</div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
