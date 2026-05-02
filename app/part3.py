_inject_css()
_inject_voice_io()

engine = get_engine()
tm = get_tag_manager()

# ── Sidebar (Left Panel) ──────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="kv-brand">
      <div class="kv-brand-icon">🔒</div>
      <div>
        <div class="kv-brand-name">Knowledge Vault</div>
        <div class="kv-brand-sub">Private · Local · Yours</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Theme Toggle
    lm = st.toggle("Light Mode", value=st.session_state.light_mode)
    if lm != st.session_state.light_mode:
        st.session_state.light_mode = lm
        st.rerun()

    st.markdown('<div class="kv-div"></div>', unsafe_allow_html=True)

    # Stats
    st.markdown('<div class="kv-sh">Core Ledger</div>', unsafe_allow_html=True)
    if st.session_state.engine_error:
        st.error(f"Engine Error: {st.session_state.engine_error}")
    else:
        stats = st.session_state.vault_stats or {}
        total = stats.get("total_chunks", 0)
        ms = LLM_OLLAMA_MODEL.split(":")[0]
        st.markdown(f"""
        <div class="kv-stat-row">
          <div class="kv-stat"><div class="kv-stat-label">Chunks</div><div class="kv-stat-value">{total:,}</div></div>
          <div class="kv-stat"><div class="kv-stat-label">Model</div><div class="kv-stat-value">{ms}</div></div>
        </div>
        """, unsafe_allow_html=True)

    # Document List
    st.markdown('<div class="kv-sh">Documents</div>', unsafe_allow_html=True)
    doc_list = st.session_state.doc_list or []
    if doc_list:
        for d in doc_list:
            src = d["source"]
            tags = tm.get_tags(src)
            tags_html = "".join(f'<span class="kv-tag">{t}</span>' for t in tags)
            st.markdown(f"""
            <div class="kv-doc-item">
              <div class="kv-doc-icon">📄</div>
              <div class="kv-doc-name" title="{src}">{src} {tags_html}</div>
              <div class="kv-doc-chunks">{d["chunk_count"]}</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.caption("No documents ingested yet.")

    st.markdown('<div class="kv-div"></div>', unsafe_allow_html=True)

    # Upload & URL
    st.markdown('<div class="kv-sh">Ingest Content</div>', unsafe_allow_html=True)
    with st.expander("Upload Files", expanded=False):
        uploaded_files = st.file_uploader("Drop files", type=[e.lstrip(".") for e in SUPPORTED_EXTENSIONS], accept_multiple_files=True, label_visibility="collapsed")
        if uploaded_files and st.button("Ingest Files", use_container_width=True, type="primary"):
            from ingestion.ingestor import KnowledgeVaultIngestor
            ingestor = KnowledgeVaultIngestor()
            results = []
            for uploaded in uploaded_files:
                suffix = Path(uploaded.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uploaded.getbuffer())
                    tmp_path = Path(tmp.name)
                dest = CORE_LEDGER_DIR / uploaded.name
                shutil.copy(tmp_path, dest)
                tmp_path.unlink()
                results.append(ingestor.ingest_file(dest))
            if engine:
                st.session_state.vault_stats = engine.get_vault_stats()
                st.session_state.doc_list = engine.get_documents_list()
            st.rerun()

    with st.expander("Ingest Web Page", expanded=False):
        url_input = st.text_input("URL", placeholder="https://...", label_visibility="collapsed")
        if st.button("Ingest URL", use_container_width=True, type="primary", disabled=not url_input.strip()):
            from ingestion.url_ingestor import URLIngestor
            with st.spinner("Fetching..."):
                res = URLIngestor().ingest_url(url_input.strip())
            if engine and res["status"] == "success":
                st.session_state.vault_stats = engine.get_vault_stats()
                st.session_state.doc_list = engine.get_documents_list()
                st.rerun()

    # Tag Management
    st.markdown('<div class="kv-sh">Tags</div>', unsafe_allow_html=True)
    with st.expander("Manage Tags", expanded=False):
        if doc_list:
            sel_doc = st.selectbox("Select Document", [d["source"] for d in doc_list])
            new_tag = st.text_input("Add Tag")
            if st.button("Add Tag", use_container_width=True) and new_tag:
                tm.add_tag(sel_doc, new_tag)
                st.rerun()
        else:
            st.caption("Upload documents to manage tags.")

    st.markdown('<div class="kv-div"></div>', unsafe_allow_html=True)
    if st.button("🗑 Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_question = None
        st.rerun()

    st.markdown("""<div class="kv-privacy"><div class="kv-priv-dot"></div>All processing is local</div>""", unsafe_allow_html=True)
