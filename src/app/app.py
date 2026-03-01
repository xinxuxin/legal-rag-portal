"""
Main Streamlit app entry point for Personal Research Portal (PRP).

Run with: streamlit run src/app/app.py
"""
import sys
from pathlib import Path

# Add project root to Python path (for imports to work)
project_root = Path(__file__).resolve().parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
from src.app.utils.styles import get_custom_css, render_header, render_metric_card

st.set_page_config(
    page_title="PRP - Personal Research Portal",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Animated header
st.markdown(
    render_header(
        "Personal Research Portal",
        "Research-Grade RAG System for LegalTech + GenAI",
        "🔍"
    ),
    unsafe_allow_html=True
)

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("""
This portal supports the complete research workflow:
**Query → Evidence → Synthesis → Export**

Navigate through your research journey with powerful tools for citation-grounded answers,
thread management, artifact generation, and performance evaluation.
""")
st.markdown('</div>', unsafe_allow_html=True)

# Features in styled cards
st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("## 🎯 Navigation")

col1, col2 = st.columns(2)

with col1:
    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    st.markdown("### 🔎 Ask")
    st.markdown("""
    Submit research queries with configurable retrieval modes.
    Get citation-grounded answers with full trust verification.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    st.markdown("### 📊 Artifacts")
    st.markdown("""
    Generate structured evidence tables from your threads.
    Map claims to evidence with citation traceability.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    st.markdown("### 📚 Threads")
    st.markdown("""
    Browse your research history with search and filters.
    Export threads to Markdown or CSV format.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="custom-card">', unsafe_allow_html=True)
    st.markdown("### 📈 Evaluation")
    st.markdown("""
    View performance metrics on 20-query test set.
    Analyze failures and track quality benchmarks.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# Quick start
st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("## 🚀 Quick Start")

st.markdown("""
1. **Go to Ask** 👈 in the sidebar to submit your first query
2. **View the answer** with inline citations and trust verification
3. **Check Threads** to see your saved research history
4. **Generate Evidence Tables** for structured claim-evidence mapping
""")
st.markdown('</div>', unsafe_allow_html=True)

# Info box
st.markdown('<div class="info-box fade-in pulse">', unsafe_allow_html=True)
st.info("👈 **Get Started**: Select a page from the sidebar to begin your research journey!")
st.markdown('</div>', unsafe_allow_html=True)

st.markdown("---")

# Technical details in expandable section
st.markdown('<div class="fade-in">', unsafe_allow_html=True)
with st.expander("🔧 Technical Details"):
    st.markdown("""
    **Architecture**:
    - Hybrid retrieval system (Vector + BM25) with cross-encoder reranking
    - Powered by Phase 2's research-grade RAG implementation
    - All answers include verifiable citations to source chunks

    **Models**:
    - GPT-4o and Claude 3.5 Sonnet for generation
    - Sentence-BERT for embeddings
    - Cross-encoder for reranking

    **Corpus**:
    - 22 sources (papers, court orders, model reports)
    - 1,672 chunks indexed in FAISS
    - Full citation traceability with chunk_id + source_id
    """)
st.markdown('</div>', unsafe_allow_html=True)
