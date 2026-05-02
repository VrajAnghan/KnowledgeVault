# ── Main UI (2 Panels) ────────────────────────────────────────
if st.session_state.engine_error:
    st.warning("Engine failed to start.")
    st.stop()

col_main, col_right = st.columns([2.5, 1], gap="large")

with col_main:
    tab_chat, tab_sum, tab_cmp, tab_kg, tab_viz = st.tabs(["💬 Chat", "📝 Summarize", "⚖️ Compare", "🕸️ Graph", "📊 Analytics"])

    with tab_chat:
        st.markdown('<div class="kv-chat-wrap">', unsafe_allow_html=True)
        if not st.session_state.messages:
            st.markdown("""
            <div class="kv-empty">
              <div class="kv-empty-icon">🔒</div>
              <div class="kv-empty-title">Knowledge Vault</div>
              <div class="kv-empty-sub">Ask questions, compare documents, or generate summaries locally.</div>
            </div>
            """, unsafe_allow_html=True)

        for idx, msg in enumerate(st.session_state.messages):
            if msg["role"] == "user":
                st.markdown(f'<div class="kv-turn"><div class="kv-user-wrap"><div class="kv-user-msg">{msg["content"]}</div></div></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="kv-turn"><div class="kv-asst-wrap"><div class="kv-asst-avatar">🔒</div><div class="kv-asst-msg">{_highlight_keywords(msg["content"])}</div></div></div>', unsafe_allow_html=True)
                _render_source_pills(msg.get("sources", []))
                _render_followups(msg.get("followups", []), idx)

        st.markdown('</div>', unsafe_allow_html=True)

        # Chat Input logic
        prefill = st.session_state.pop("pending_question", None) or ""
        question = st.chat_input("Ask anything...", disabled=(engine is None))
        if prefill and not question: question = prefill

        if question and engine:
            st.session_state.messages.append({"role": "user", "content": question})
            st.rerun() # let the normal loop render it and then process below

        # If last message is user, generate answer
        if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
            q = st.session_state.messages[-1]["content"]
            hist = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]

            # Active tags filter
            active_tags = st.session_state.get("active_filter_tags", [])
            tag_filter = tm.filter_sources(active_tags) if active_tags else None

            # Render assistant placeholder
            st.markdown('<div class="kv-chat-wrap" style="padding-top:0"><div class="kv-turn"><div class="kv-asst-wrap"><div class="kv-asst-avatar">🔒</div>', unsafe_allow_html=True)
            asst_placeholder = st.empty()
            streamed = ""
            
            # Fetch sources for right panel + context
            with st.spinner("Searching..."):
                res = engine.query(q, chat_history=hist, tag_filter=tag_filter)
            st.session_state.latest_sources = res.get("sources", [])

            with st.spinner(""):
                for token in engine.stream_query(q, chat_history=hist, tag_filter=tag_filter):
                    streamed += token
                    asst_placeholder.markdown(f'<div class="kv-asst-msg">{streamed}▌</div>', unsafe_allow_html=True)
            
            asst_placeholder.markdown(f'<div class="kv-asst-msg">{_highlight_keywords(streamed)}</div>', unsafe_allow_html=True)
            st.markdown('</div></div></div>', unsafe_allow_html=True)

            followups = []
            if streamed.strip():
                with st.spinner("Follow-ups..."):
                    followups = engine.suggest_followups(q, streamed)

            st.session_state.messages.append({
                "role": "assistant", "content": streamed,
                "sources": res.get("sources", []), "followups": followups
            })
            st.rerun()

    with tab_sum:
        st.markdown('<div class="kv-sh">Smart Summarization</div>', unsafe_allow_html=True)
        if doc_list:
            s_doc = st.selectbox("Document", [d["source"] for d in doc_list], key="sum_doc")
            s_mode = st.selectbox("Mode", ["short", "bullets", "highlights"], key="sum_mode")
            if st.button("Generate Summary", type="primary"):
                with st.spinner("Summarizing..."):
                    res = engine.summarize(s_doc, s_mode)
                st.markdown(f'<div class="kv-result-card">{res["summary"]}</div>', unsafe_allow_html=True)
        else:
            st.info("Ingest documents to summarize.")

    with tab_cmp:
        st.markdown('<div class="kv-sh">Multi-Document Comparison</div>', unsafe_allow_html=True)
        if len(doc_list) >= 2:
            c_doc1 = st.selectbox("Document A", [d["source"] for d in doc_list], key="cmp_d1")
            c_doc2 = st.selectbox("Document B", [d["source"] for d in doc_list], index=1, key="cmp_d2")
            c_focus = st.text_input("Focus (optional)", placeholder="e.g. pricing, terms...")
            if st.button("Compare", type="primary"):
                with st.spinner("Comparing..."):
                    res = engine.compare_documents(c_doc1, c_doc2, c_focus or "general overview")
                st.markdown(f'<div class="kv-result-card">{res["comparison"]}</div>', unsafe_allow_html=True)
        else:
            st.info("Ingest at least 2 documents to compare.")

    with tab_kg:
        st.markdown('<div class="kv-sh">Knowledge Graph</div>', unsafe_allow_html=True)
        if doc_list:
            g_doc = st.selectbox("Source", ["All Documents"] + [d["source"] for d in doc_list], key="kg_doc")
            if st.button("Build Graph", type="primary"):
                with st.spinner("Extracting entities..."):
                    src = None if g_doc == "All Documents" else g_doc
                    res = engine.build_knowledge_graph(src)
                if res["error"]: st.error(res["error"])
                else:
                    st.success(f"Extracted {res['node_count']} nodes & {res['edge_count']} edges.")
                    components.html(res["html"], height=550)
        else:
            st.info("Ingest documents to build graph.")

    with tab_viz:
        st.markdown('<div class="kv-sh">Analytics Dashboard</div>', unsafe_allow_html=True)
        if engine:
            stats = engine.get_analytics_summary()
            c1, c2, c3 = st.columns(3)
            c1.markdown(f'<div class="kv-metric"><div class="kv-metric-val">{stats["total_queries"]}</div><div class="kv-metric-lbl">Total Queries</div></div>', unsafe_allow_html=True)
            c2.markdown(f'<div class="kv-metric"><div class="kv-metric-val">{stats["avg_response_s"]}s</div><div class="kv-metric-lbl">Avg Response</div></div>', unsafe_allow_html=True)
            c3.markdown(f'<div class="kv-metric"><div class="kv-metric-val">{stats["context_hit_rate"]}%</div><div class="kv-metric-lbl">Context Hit Rate</div></div>', unsafe_allow_html=True)

            if stats["top_questions"]:
                st.markdown("##### Top Questions")
                import pandas as pd
                df = pd.DataFrame(stats["top_questions"])
                st.bar_chart(df.set_index("question"))

# ── Right Panel (Context & Filters) ───────────────────────────
with col_right:
    st.markdown('<div class="kv-sh" style="margin-top:2.5rem">Chat Filters</div>', unsafe_allow_html=True)
    all_tags = tm.get_all_unique_tags()
    if all_tags:
        active = st.multiselect("Filter by Tags", all_tags, key="active_filter_tags")
    else:
        st.caption("No tags available.")

    st.markdown('<div class="kv-sh">Source Viewer</div>', unsafe_allow_html=True)
    srcs = st.session_state.get("latest_sources", [])
    if srcs:
        for i, s in enumerate(srcs, 1):
            with st.expander(f"{i}. {s['source']} (chunk {s['chunk_index']})"):
                st.caption(s["preview"])
    else:
        st.caption("No sources retrieved yet. Ask a question to see them here.")
    
    st.markdown('<div class="kv-div"></div>', unsafe_allow_html=True)
    st.markdown('<div class="kv-sh">Actions</div>', unsafe_allow_html=True)
    if st.button("🖨️ Export to PDF", use_container_width=True):
        st.components.v1.html("<script>window.parent.print();</script>", height=0)
