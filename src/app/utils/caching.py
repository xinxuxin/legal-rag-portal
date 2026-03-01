"""
Performance optimization utilities with caching for Streamlit.
"""
import streamlit as st
from functools import wraps


@st.cache_resource
def get_cached_retriever(mode: str):
    """
    Cache the retriever instance across sessions.
    This prevents reloading FAISS index on every query.
    """
    from src.rag.retrieve import get_retriever
    return get_retriever(mode=mode)


@st.cache_data(ttl=3600)  # Cache for 1 hour
def get_cached_threads_list():
    """
    Cache the threads list to avoid filesystem scans.
    """
    from src.threads.manager import list_threads
    return list_threads()


@st.cache_data(ttl=600)  # Cache for 10 minutes
def load_cached_thread(thread_id: str):
    """
    Cache individual thread loads.
    """
    from src.threads.manager import load_thread
    return load_thread(thread_id)


@st.cache_data(ttl=3600)  # Cache for 1 hour
def get_cached_eval_summary():
    """
    Cache evaluation summary to avoid repeated file reads.
    """
    import json
    from src.config import OUTPUTS_DIR

    summaries = list(OUTPUTS_DIR.glob("eval_*_summary.json"))
    if not summaries:
        return None

    latest = sorted(summaries, key=lambda p: p.stat().st_mtime, reverse=True)[0]
    with open(latest) as f:
        return json.load(f)


def clear_all_caches():
    """
    Clear all Streamlit caches.
    Call this after updates that should invalidate caches.
    """
    st.cache_data.clear()
    st.cache_resource.clear()
