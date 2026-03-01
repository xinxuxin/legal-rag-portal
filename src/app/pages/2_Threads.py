"""
Thread history browser - view and export past research threads.
"""
import sys
from pathlib import Path

# Add project root to Python path (for imports to work)
project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st

from src.threads.manager import list_threads, load_thread
from src.app.utils.export import export_thread_markdown, export_thread_csv
from src.app.utils.styles import (
    get_custom_css,
    render_header,
    render_metric_card,
    render_trust_badge
)
from src.app.utils.caching import get_cached_threads_list, load_cached_thread

st.set_page_config(page_title="Threads - PRP", page_icon="📚", layout="wide")

# Apply custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Animated header
st.markdown(
    render_header(
        "Research Thread History",
        "Browse, search, and export your saved research queries",
        "📚"
    ),
    unsafe_allow_html=True
)

# Load threads (cached for performance)
threads = get_cached_threads_list()

if not threads:
    st.markdown('<div class="info-box fade-in">', unsafe_allow_html=True)
    st.info("No threads yet. Go to **🔎 Ask** to create your first query.")
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown(f"### 📋 {len(threads)} threads saved")
st.caption("Showing newest first")
st.markdown('</div>', unsafe_allow_html=True)

# Search/filter
search = st.text_input(
    "🔍 Search threads",
    placeholder="Filter by query text...",
    help="Search is case-insensitive and filters by query content"
)

filtered = threads
if search:
    search_lower = search.lower()
    filtered = [t for t in threads if search_lower in t['query'].lower()]
    st.caption(f"Showing {len(filtered)} of {len(threads)} threads")

# Display threads
for t in filtered:
    timestamp_short = t['timestamp'][:10]  # Just the date
    query_preview = t['query'][:80] + ("..." if len(t['query']) > 80 else "")

    with st.expander(f"🔍 {query_preview} — {timestamp_short}"):
        # Load full thread (cached)
        try:
            thread = load_cached_thread(t['thread_id'])

            st.markdown('<div class="fade-in">', unsafe_allow_html=True)

            st.markdown(f"**Thread ID**: `{thread.thread_id}`")
            st.markdown(f"**Timestamp**: {thread.timestamp}")
            st.markdown(f"**Model**: {thread.model} | **Retrieval**: {thread.retrieval_mode} | **Rerank**: {thread.use_rerank}")

            st.markdown("### 🔍 Query")
            st.markdown('<div class="info-box">', unsafe_allow_html=True)
            st.markdown(thread.query)
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown("### 💡 Answer")
            st.markdown('<div class="custom-card">', unsafe_allow_html=True)
            st.markdown(thread.answer)
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown("### Retrieved Evidence")
            for i, chunk in enumerate(thread.context_chunks, 1):
                loc = chunk.get('locator', {})
                st.caption(
                    f"{i}. `{chunk['chunk_id']}` ({chunk['source_id']}) — "
                    f"Page {loc.get('page', '?')}, Section: {loc.get('section', 'N/A')}"
                )

            st.markdown("### 🔒 Trust Report")
            report = thread.grounding_report

            # Trust badge
            if report.get('grounding_pass', True):
                st.markdown(
                    render_trust_badge(True, "Grounding check passed"),
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    render_trust_badge(False, "Grounding issues detected"),
                    unsafe_allow_html=True
                )

            st.markdown("<br>", unsafe_allow_html=True)

            # Metric cards
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(
                    render_metric_card("Citations", str(report['citation_count']), icon="📊"),
                    unsafe_allow_html=True
                )
            with col2:
                st.markdown(
                    render_metric_card("Valid", str(len(report['valid_citations'])), icon="✓"),
                    unsafe_allow_html=True
                )
            with col3:
                warning_count = len(report.get('warnings', []))
                st.markdown(
                    render_metric_card("Warnings", str(warning_count), icon="⚠" if warning_count > 0 else "✓"),
                    unsafe_allow_html=True
                )

            if report.get('warnings'):
                st.markdown('<div class="info-box">', unsafe_allow_html=True)
                for w in report['warnings']:
                    st.caption(f"⚠ {w}")
                st.markdown('</div>', unsafe_allow_html=True)

            # Export buttons
            st.markdown("### Export")
            col_md, col_csv = st.columns(2)

            with col_md:
                if st.button("📥 Export Markdown", key=f"md_{thread.thread_id}"):
                    export_path = Path(f"outputs/thread_{thread.thread_id}.md")
                    export_thread_markdown(thread, export_path)
                    st.success(f"✓ Exported to `{export_path}`")

                    # Show download button
                    with open(export_path, 'rb') as f:
                        st.download_button(
                            "⬇ Download Markdown",
                            f,
                            file_name=f"thread_{thread.thread_id}.md",
                            mime="text/markdown",
                            key=f"dl_md_{thread.thread_id}"
                        )

            with col_csv:
                if st.button("📥 Export CSV", key=f"csv_{thread.thread_id}"):
                    export_path = Path(f"outputs/thread_{thread.thread_id}.csv")
                    export_thread_csv(thread, export_path)
                    st.success(f"✓ Exported to `{export_path}`")

                    # Show download button
                    with open(export_path, 'rb') as f:
                        st.download_button(
                            "⬇ Download CSV",
                            f,
                            file_name=f"thread_{thread.thread_id}.csv",
                            mime="text/csv",
                            key=f"dl_csv_{thread.thread_id}"
                        )

            st.markdown('</div>', unsafe_allow_html=True)

        except Exception as e:
            st.error(f"Error loading thread: {e}")

# Sidebar: Statistics
st.sidebar.markdown("### Thread Statistics")
st.sidebar.metric("Total Threads", len(threads))

if threads:
    models = {}
    for t in threads:
        model = t.get('model', 'unknown')
        models[model] = models.get(model, 0) + 1

    st.sidebar.markdown("**By Model**:")
    for model, count in models.items():
        st.sidebar.caption(f"- {model}: {count}")
