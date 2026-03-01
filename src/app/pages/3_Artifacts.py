"""
Artifact generation page - create evidence tables from threads.
"""
import sys
from pathlib import Path

# Add project root to Python path (for imports to work)
project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import pandas as pd

from src.threads.manager import list_threads, load_thread
from src.artifacts.evidence_table import generate_evidence_table
from src.rag.retrieve import get_retriever
from src.app.utils.styles import get_custom_css, render_header, render_metric_card
from src.app.utils.caching import get_cached_threads_list, load_cached_thread, get_cached_retriever

st.set_page_config(page_title="Artifacts - PRP", page_icon="📊", layout="wide")

# Apply custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Animated header
st.markdown(
    render_header(
        "Generate Research Artifacts",
        "Create structured evidence tables with claim-evidence mapping",
        "📊"
    ),
    unsafe_allow_html=True
)

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("""
Transform your research threads into **structured Evidence Tables** that map claims to supporting evidence
with full citation traceability and confidence scoring.

**Evidence Table Schema**:
- **Claim**: A specific factual claim from the answer
- **Evidence Snippet**: Verbatim quote (15-30 words) supporting the claim
- **Source ID**: Source document identifier
- **Chunk ID**: Specific chunk containing the evidence
- **Confidence**: HIGH/MEDIUM/LOW based on directness of support
- **Notes**: Optional context (contradictions, limitations)
""")
st.markdown('</div>', unsafe_allow_html=True)

# Load threads (cached for performance)
threads = get_cached_threads_list()

if not threads:
    st.markdown('<div class="info-box fade-in">', unsafe_allow_html=True)
    st.info("No threads available. Create a query in **🔎 Ask** first.")
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown(f"### 📋 Select from {len(threads)} threads")
st.caption("Showing 20 most recent")
st.markdown('</div>', unsafe_allow_html=True)

# Thread selection
thread_options = {
    f"{t['query'][:60]}... ({t['timestamp'][:10]})": t['thread_id']
    for t in threads[:20]  # Limit to 20 for performance
}

selected = st.selectbox(
    "Select thread to generate evidence table:",
    options=list(thread_options.keys()),
    help="Choose a thread to extract claim-evidence pairs"
)

thread_id = thread_options[selected]

# Load thread details (cached)
thread = load_cached_thread(thread_id)

st.info(f"**Thread ID**: `{thread_id[:12]}...` | **Model**: {thread.model} | **Citations**: {thread.grounding_report['citation_count']}")

# Generate button
if st.button("📊 Generate Evidence Table", type="primary"):
    with st.spinner("Generating evidence table (this may take 10-30 seconds)..."):
        try:
            # Re-retrieve chunks with full text (threads only save metadata)
            # Use cached retriever for performance
            retriever = get_cached_retriever(mode=thread.retrieval_mode)
            raw_results = retriever.search(thread.query, top_k=20)

            # Build chunk map
            chunk_map = {meta['chunk_id']: meta for meta, _ in raw_results}

            # Merge with thread chunks to get full text
            context_with_text = []
            for c in thread.context_chunks:
                chunk_id = c['chunk_id']
                if chunk_id in chunk_map:
                    context_with_text.append(chunk_map[chunk_id])
                else:
                    # Fallback: use what we have
                    context_with_text.append(c)

            # Generate evidence table
            result = generate_evidence_table(
                thread_id=thread_id,
                query=thread.query,
                answer=thread.answer,
                context_chunks=context_with_text,
                model=thread.model
            )

            # Success with animation
            st.markdown(
                f'<div class="success-message fade-in">✓ Generated evidence table with <strong>{result["row_count"]} entries</strong></div>',
                unsafe_allow_html=True
            )

            # Display table
            st.markdown('<div class="fade-in">', unsafe_allow_html=True)
            st.markdown("### 📋 Evidence Table")
            df = pd.DataFrame(result['table'])

            # Show with formatting
            st.dataframe(
                df,
                use_container_width=True,
                column_config={
                    "claim": st.column_config.TextColumn("Claim", width="large"),
                    "evidence_snippet": st.column_config.TextColumn("Evidence Snippet", width="large"),
                    "confidence": st.column_config.TextColumn("Confidence", width="small"),
                }
            )

            # Download buttons
            st.markdown("### Download")
            col_csv, col_md = st.columns(2)

            with col_csv:
                with open(result['csv_path'], 'rb') as f:
                    st.download_button(
                        "📥 Download CSV",
                        f,
                        file_name=f"evidence_table_{thread_id[:8]}.csv",
                        mime="text/csv",
                        help="Download as CSV for spreadsheet analysis"
                    )

            with col_md:
                with open(result['md_path'], 'rb') as f:
                    st.download_button(
                        "📥 Download Markdown",
                        f,
                        file_name=f"evidence_table_{thread_id[:8]}.md",
                        mime="text/markdown",
                        help="Download as Markdown for human-readable format"
                    )

            # Show file paths
            st.caption(f"Files saved to: `{result['csv_path']}` and `{result['md_path']}`")

            # Confidence distribution
            st.markdown("### 📈 Confidence Distribution")
            confidence_counts = df['confidence'].value_counts()
            st.bar_chart(confidence_counts)

            st.markdown('</div>', unsafe_allow_html=True)

        except Exception as e:
            st.error(f"Error generating evidence table: {e}")
            st.exception(e)

# Sidebar: Artifact info
st.sidebar.markdown("### About Evidence Tables")
st.sidebar.markdown("""
Evidence tables are structured research artifacts that map claims to supporting evidence with verifiable citations.

**Use cases**:
- Legal brief preparation
- Literature review synthesis
- Fact-checking research
- Citation analysis

**Confidence Levels**:
- **HIGH**: Direct statement from source
- **MEDIUM**: Reasonable inference
- **LOW**: Weak or contradictory evidence
""")
