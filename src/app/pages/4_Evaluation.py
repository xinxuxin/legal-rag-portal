"""
Evaluation dashboard - view system performance metrics and failure analysis.
"""
import sys
from pathlib import Path

# Add project root to Python path (for imports to work)
project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import json
import pandas as pd
import jsonlines

from src.config import OUTPUTS_DIR, LOGS_DIR
from src.eval.run_eval import run_evaluation
from src.app.utils.styles import get_custom_css, render_header, render_metric_card, render_trust_badge
from src.app.utils.caching import get_cached_eval_summary

st.set_page_config(page_title="Evaluation - PRP", page_icon="📈", layout="wide")

# Apply custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Animated header
st.markdown(
    render_header(
        "System Evaluation Dashboard",
        "Performance metrics, failure analysis, and quality benchmarks",
        "📈"
    ),
    unsafe_allow_html=True
)

st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("""
View comprehensive evaluation results on the **20-query test set** with groundedness and citation precision metrics.

**Evaluation Set**:
- **10 Direct queries**: Single-source, factual questions
- **5 Synthesis queries**: Cross-source comparisons
- **5 Edge/Refusal queries**: Out-of-corpus or ambiguous questions

**Scoring**: 1-4 scale (4 = excellent, 1 = poor)
""")
st.markdown('</div>', unsafe_allow_html=True)

# Load existing summaries (cached for performance)
summary = get_cached_eval_summary()

if summary:

    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.markdown(f"### 🎯 Latest Evaluation Run")
    st.code(f"Run ID: {summary['run_id']}")

    # Main metrics with styled cards
    st.markdown("#### 📊 Overall Metrics")
    st.markdown("<br>", unsafe_allow_html=True)

    cols = st.columns(4)
    with cols[0]:
        st.markdown(
            render_metric_card(
                "Groundedness",
                f"{summary.get('avg_groundedness', 0):.2f} / 4",
                icon="🎯"
            ),
            unsafe_allow_html=True
        )
    with cols[1]:
        st.markdown(
            render_metric_card(
                "Citation Precision",
                f"{summary.get('avg_citation_precision', 0):.2f} / 4",
                icon="📎"
            ),
            unsafe_allow_html=True
        )
    with cols[2]:
        st.markdown(
            render_metric_card(
                "Overall Score",
                f"{summary.get('avg_overall', 0):.2f} / 4",
                icon="⭐"
            ),
            unsafe_allow_html=True
        )
    with cols[3]:
        st.markdown(
            render_metric_card(
                "Success Rate",
                f"{summary.get('successful_queries', 0)}/{summary.get('total_queries', 20)}",
                icon="✓"
            ),
            unsafe_allow_html=True
        )

    st.markdown('</div>', unsafe_allow_html=True)

    # Metadata
    with st.expander("ℹ Run Configuration"):
        st.json({
            "model": summary.get('model', 'N/A'),
            "retrieval_mode": summary.get('retrieval_mode', 'N/A'),
            "use_rerank": summary.get('use_rerank', 'N/A'),
            "timestamp": summary.get('timestamp', 'N/A')
        })

    # By query type
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.markdown("#### 📋 Breakdown by Query Type")

    type_data = []
    for qtype in ['direct', 'synthesis', 'edge']:
        type_data.append({
            'Type': qtype.capitalize(),
            'Groundedness': f"{summary.get(f'{qtype}_avg_groundedness', 0):.2f}",
            'Citation Precision': f"{summary.get(f'{qtype}_avg_citation_precision', 0):.2f}"
        })

    st.table(pd.DataFrame(type_data))
    st.markdown('</div>', unsafe_allow_html=True)

    # Failure analysis
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.markdown("#### ⚠ Failure Cases (Score ≤ 2)")

    eval_log = LOGS_DIR / "eval_runs.jsonl"
    if eval_log.exists():
        failures = []

        with jsonlines.open(eval_log) as reader:
            for entry in reader:
                if entry.get('run_id') == summary['run_id'] and entry.get('metrics'):
                    m = entry['metrics']

                    # Check for failures (score ≤ 2)
                    ground_score = m.get('groundedness', {}).get('groundedness_score', 4)
                    cite_score = m.get('citation_precision', {}).get('citation_precision_score', 4)

                    if ground_score <= 2 or cite_score <= 2:
                        warnings = entry.get('grounding_report', {}).get('warnings', [])
                        issues = ', '.join(warnings) if warnings else 'No specific warnings'

                        failures.append({
                            'Query ID': entry.get('query_id', 'N/A'),
                            'Query': entry.get('query', '')[:60] + "...",
                            'Type': entry.get('query_type', 'N/A'),
                            'Ground': ground_score,
                            'Cite': cite_score,
                            'Issues': issues[:80] + ("..." if len(issues) > 80 else "")
                        })

        if failures:
            st.dataframe(
                pd.DataFrame(failures),
                use_container_width=True,
                hide_index=True
            )
            st.caption(f"**{len(failures)} failure cases** out of {summary.get('total_queries', 20)} queries")
        else:
            st.markdown(
                render_trust_badge(True, "No failures! All queries scored > 2"),
                unsafe_allow_html=True
            )

    else:
        st.warning("Evaluation log file not found")

    st.markdown('</div>', unsafe_allow_html=True)

else:
    st.markdown('<div class="info-box fade-in">', unsafe_allow_html=True)
    st.info("No evaluation results found. Run an evaluation below.")
    st.markdown('</div>', unsafe_allow_html=True)

# Divider
st.markdown("---")

# Run new evaluation
st.markdown('<div class="fade-in">', unsafe_allow_html=True)
st.markdown("### 🚀 Run New Evaluation")

st.markdown("""
Run the complete 20-query evaluation set with custom configuration.
**Note**: This takes 2-3 minutes to complete.
""")

col1, col2, col3 = st.columns(3)

with col1:
    eval_model = st.selectbox(
        "Model",
        ["gpt-4o", "claude-3-5-sonnet-20241022"],
        help="LLM model for answer generation"
    )

with col2:
    eval_mode = st.selectbox(
        "Retrieval",
        ["hybrid", "vector", "bm25"],
        help="Retrieval strategy"
    )

with col3:
    eval_rerank = st.checkbox(
        "Rerank",
        value=True,
        help="Use cross-encoder reranking"
    )

if st.button("🚀 Run Evaluation (20 queries)", type="primary"):
    progress_bar = st.progress(0)
    status_text = st.empty()

    with st.spinner("Running evaluation... this may take 2-3 minutes"):
        try:
            status_text.text("Running RAG on 20 queries...")
            result = run_evaluation(
                model=eval_model,
                retrieval_mode=eval_mode,
                use_rerank=eval_rerank
            )

            progress_bar.progress(100)
            st.success("✓ Evaluation complete!")
            st.json(result['summary'])

            st.info("Refresh the page to see updated results in the dashboard above.")

        except Exception as e:
            st.error(f"Error during evaluation: {e}")
            st.exception(e)

st.markdown('</div>', unsafe_allow_html=True)

# Sidebar: Evaluation info
st.sidebar.markdown("### Evaluation Metrics")
st.sidebar.markdown("""
**Groundedness (1-4)**:
- 4: All claims supported by evidence
- 3: Most claims supported
- 2: Partial support, key omissions
- 1: Hallucinations or false citations

**Citation Precision (1-4)**:
- 4: All citations point to expected sources
- 3: Most citations correct
- 2: Some correct citations
- 1: Most citations wrong/fabricated
""")

st.sidebar.markdown("### Query Set Details")
st.sidebar.caption("""
- 10 Direct: Single-source factual
- 5 Synthesis: Cross-source comparison
- 5 Edge: Refusal/out-of-corpus
""")
