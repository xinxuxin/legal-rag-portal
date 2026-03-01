"""
Query interface page - submit research questions and get grounded answers.
"""
import sys
from pathlib import Path

# Add project root to Python path (for imports to work)
project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st

from src.rag.generate import rag_answer
from src.threads.manager import save_thread
from src.threads.schema import Thread
from src.config import GENERATION_MODEL
from src.app.utils.styles import (
    get_custom_css,
    render_header,
    render_metric_card,
    render_citation_badge,
    render_trust_badge,
    render_loading_animation
)
from src.app.utils.caching import get_cached_retriever

# Warmup: Pre-load retriever in cache (runs only once)
@st.cache_resource
def warmup_retriever():
    """Pre-load retriever to speed up first query."""
    return get_cached_retriever("hybrid")

st.set_page_config(page_title="Ask - PRP", page_icon="🔎", layout="wide")

# Apply custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Animated header
st.markdown(
    render_header(
        "Ask a Research Question",
        "Get citation-grounded answers with full trust verification",
        "🔎"
    ),
    unsafe_allow_html=True
)

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("""
Submit your research question to receive answers backed by verifiable evidence from your legal corpus.
Every response includes citations, trust scores, and retrievable source chunks.
""")
st.markdown('</div>', unsafe_allow_html=True)

# Query input
query = st.text_area(
    "Enter your research question:",
    height=100,
    placeholder="Example: What hallucination rates did Dahl et al. find when testing LLMs on legal questions?",
    help="Ask specific questions about findings, methodologies, or comparisons between sources."
)

# Configuration options
st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("### ⚙️ Configuration")
col1, col2, col3 = st.columns(3)

with col1:
    model = st.selectbox(
        "Model",
        ["gpt-4o", "claude-3-5-sonnet-20241022"],
        index=0,
        help="LLM model for answer generation"
    )

with col2:
    retrieval_mode = st.selectbox(
        "Retrieval",
        ["hybrid", "vector", "bm25"],
        index=0,
        help="hybrid = Vector (0.7) + BM25 (0.3)"
    )

with col3:
    use_rerank = st.checkbox(
        "Rerank",
        value=True,
        help="Use cross-encoder reranking (top-20 → top-5)"
    )

st.markdown('</div>', unsafe_allow_html=True)

# Search button
if st.button("🔍 Search", type="primary", disabled=not query.strip()):
    with st.spinner("Searching corpus and generating answer..."):
        try:
            # Call RAG pipeline (REUSE Phase 2 function)
            result = rag_answer(
                query=query,
                model=model,
                retrieval_mode=retrieval_mode,
                use_rerank=use_rerank,
                log=True
            )

            # Save as thread
            thread = Thread.from_rag_result(result)
            thread_id = save_thread(thread)

            # Success message with animation
            st.markdown(
                '<div class="success-message fade-in">✓ Answer generated and saved as thread <code>{}</code></div>'.format(thread_id[:8] + "..."),
                unsafe_allow_html=True
            )

            # Display answer in styled card
            st.markdown('<div class="custom-card fade-in">', unsafe_allow_html=True)
            st.markdown("## 💡 Answer")
            st.markdown(result['answer'])
            st.markdown('</div>', unsafe_allow_html=True)

            # Display retrieved evidence
            with st.expander("📚 Retrieved Evidence Chunks", expanded=False):
                for i, chunk in enumerate(result['context_chunks'], 1):
                    loc = chunk.get('locator', {})
                    st.markdown(f"**{i}. {chunk['chunk_id']}**")
                    st.caption(
                        f"Source: `{chunk['source_id']}` | "
                        f"Page: {loc.get('page', '?')} | "
                        f"Section: {loc.get('section', 'N/A')}"
                    )

            # Display trust report with styling
            st.markdown('<div class="fade-in">', unsafe_allow_html=True)
            st.markdown("## 🔒 Trust Report")
            report = result['grounding_report']

            # Trust badge
            if report.get('grounding_pass', True):
                st.markdown(
                    render_trust_badge(True, "All citations verified"),
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    render_trust_badge(False, "Citation issues detected"),
                    unsafe_allow_html=True
                )

            st.markdown("<br>", unsafe_allow_html=True)

            # Metrics with custom cards
            cols = st.columns(4)
            with cols[0]:
                st.markdown(
                    render_metric_card("Total Citations", str(report['citation_count']), icon="📊"),
                    unsafe_allow_html=True
                )
            with cols[1]:
                st.markdown(
                    render_metric_card("Valid", str(len(report['valid_citations'])), delta="+100%", icon="✓"),
                    unsafe_allow_html=True
                )
            with cols[2]:
                invalid_count = len(report.get('invalid_citations', []))
                st.markdown(
                    render_metric_card("Invalid", str(invalid_count), icon="⚠" if invalid_count > 0 else "✓"),
                    unsafe_allow_html=True
                )
            with cols[3]:
                st.markdown(
                    render_metric_card("Words", str(report.get('word_count', 0)), icon="📝"),
                    unsafe_allow_html=True
                )

            st.markdown('</div>', unsafe_allow_html=True)

            # Warnings
            warnings = report.get('warnings', [])
            if warnings:
                with st.expander("⚠ Trust Warnings", expanded=True):
                    for w in warnings:
                        st.warning(w)

            # Store in session for artifact generation
            st.session_state['last_thread_id'] = thread_id
            st.session_state['last_query'] = query

            st.info(f"💡 **Tip**: Go to **Threads** to view this result later, or **Artifacts** to generate an evidence table.")

        except Exception as e:
            st.error(f"Error during RAG execution: {e}")
            st.exception(e)

# Sidebar: Recent queries
st.sidebar.markdown("### Recent Queries")
if 'last_query' in st.session_state:
    st.sidebar.info(f"Last: {st.session_state['last_query'][:60]}...")
    st.sidebar.caption(f"Thread ID: `{st.session_state.get('last_thread_id', 'N/A')[:8]}...`")
else:
    st.sidebar.caption("No queries yet")
