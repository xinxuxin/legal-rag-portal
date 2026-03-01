"""
Export thread and artifacts to various formats.
"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.threads.schema import Thread


def export_thread_markdown(thread: Thread, output_path: Path) -> str:
    """
    Export thread as formatted Markdown.

    Args:
        thread: Thread instance to export.
        output_path: Path to output file.

    Returns:
        Path to exported file (as string).
    """
    md = f"""# Research Thread: {thread.thread_id}

## Query
{thread.query}

## Answer
{thread.answer}

## Retrieved Evidence
"""

    for i, chunk in enumerate(thread.context_chunks, 1):
        loc = chunk.get('locator', {})
        md += f"{i}. **{chunk['chunk_id']}** — {chunk['source_id']}"
        md += f" (page {loc.get('page', '?')}"
        if loc.get('section'):
            md += f", section: {loc.get('section')}"
        md += ")\n"

    md += f"""
## Trust Report
- **Citations**: {thread.grounding_report['citation_count']} total, {len(thread.grounding_report['valid_citations'])} valid
- **Grounding Status**: {'PASS' if thread.grounding_report.get('grounding_pass', True) else 'WARNING'}
- **Warnings**: {len(thread.grounding_report.get('warnings', []))}

"""

    if thread.grounding_report.get('warnings'):
        md += "**Warning Details**:\n"
        for w in thread.grounding_report['warnings']:
            md += f"- {w}\n"

    md += f"""
---
**Metadata**
- Model: {thread.model}
- Retrieval: {thread.retrieval_mode}
- Rerank: {thread.use_rerank}
- Timestamp: {thread.timestamp}
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md)

    return str(output_path)


def export_thread_csv(thread: Thread, output_path: Path) -> str:
    """
    Export thread citations as CSV.

    Args:
        thread: Thread instance to export.
        output_path: Path to output file.

    Returns:
        Path to exported file (as string).
    """
    rows = []
    for chunk in thread.context_chunks:
        loc = chunk.get('locator', {})
        rows.append({
            'chunk_id': chunk['chunk_id'],
            'source_id': chunk['source_id'],
            'page': loc.get('page', ''),
            'section': loc.get('section', ''),
        })

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding='utf-8')
    return str(output_path)
