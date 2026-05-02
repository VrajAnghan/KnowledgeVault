# ── Session State ─────────────────────────────────────────────
def _init_state():
    defaults = {
        "messages": [], "engine": None, "vault_stats": None, "engine_error": None,
        "pending_question": None, "light_mode": False, "doc_list": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ── Engine Loader ─────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading models into memory…")
def load_engine():
    from retrieval.query_engine import QueryEngine
    return QueryEngine()

def get_engine():
    if st.session_state.engine is None and st.session_state.engine_error is None:
        try:
            st.session_state.engine = load_engine()
            st.session_state.vault_stats = st.session_state.engine.get_vault_stats()
            st.session_state.doc_list = st.session_state.engine.get_documents_list()
        except Exception as e:
            st.session_state.engine_error = str(e)
    return st.session_state.engine

# ── Helpers ───────────────────────────────────────────────────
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

def _highlight_keywords(text: str) -> str:
    # Extremely basic pseudo-highlight (real NLP is too heavy for UI thread)
    # Just a placeholder for visual effect if needed
    return text

# ── Voice I/O Injector ────────────────────────────────────────
def _inject_voice_io():
    st.components.v1.html("""
    <script>
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(SpeechRecognition){
        // We can communicate back via Streamlit custom components if needed,
        // but for now we'll just log or use window.parent
    }
    </script>
    """, height=0)

# ── Tag Manager Helper ────────────────────────────────────────
@st.cache_resource
def get_tag_manager():
    from ingestion.tag_manager import TagManager
    return TagManager()
