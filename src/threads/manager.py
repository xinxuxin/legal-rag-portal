"""
Thread persistence layer - save/load/list threads from filesystem.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from src.threads.schema import Thread


def get_threads_dir() -> Path:
    """Get threads directory, creating it if needed."""
    from src.config import LOGS_DIR

    threads_dir = LOGS_DIR / "threads"
    threads_dir.mkdir(parents=True, exist_ok=True)
    return threads_dir


def save_thread(thread: Thread) -> str:
    """
    Save thread to JSON file.

    Args:
        thread: Thread instance to save.

    Returns:
        Thread ID (for confirmation/chaining).
    """
    threads_dir = get_threads_dir()
    path = threads_dir / f"{thread.thread_id}.json"

    with open(path, 'w', encoding='utf-8') as f:
        json.dump(thread.to_dict(), f, indent=2, ensure_ascii=False)

    return thread.thread_id


def load_thread(thread_id: str) -> Thread:
    """
    Load thread by ID.

    Args:
        thread_id: Thread UUID.

    Returns:
        Thread instance.

    Raises:
        FileNotFoundError: If thread does not exist.
    """
    threads_dir = get_threads_dir()
    path = threads_dir / f"{thread_id}.json"

    if not path.exists():
        raise FileNotFoundError(f"Thread {thread_id} not found at {path}")

    with open(path, encoding='utf-8') as f:
        data = json.load(f)

    return Thread(**data)


def list_threads(limit: Optional[int] = None) -> list[dict]:
    """
    List all threads sorted by timestamp (newest first).

    Args:
        limit: Optional max number of threads to return.

    Returns:
        List of thread summaries: [{thread_id, query, timestamp, model}, ...]
    """
    threads_dir = get_threads_dir()
    threads = []

    for path in threads_dir.glob("*.json"):
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
                threads.append({
                    'thread_id': data['thread_id'],
                    'query': data['query'],
                    'timestamp': data['timestamp'],
                    'model': data['model'],
                    'retrieval_mode': data.get('retrieval_mode', 'hybrid'),
                })
        except (json.JSONDecodeError, KeyError) as e:
            # Skip malformed files
            continue

    # Sort by timestamp descending (newest first)
    threads.sort(key=lambda x: x['timestamp'], reverse=True)

    if limit:
        threads = threads[:limit]

    return threads


def delete_thread(thread_id: str) -> bool:
    """
    Delete a thread by ID.

    Args:
        thread_id: Thread UUID.

    Returns:
        True if deleted, False if not found.
    """
    threads_dir = get_threads_dir()
    path = threads_dir / f"{thread_id}.json"

    if path.exists():
        path.unlink()
        return True
    return False
