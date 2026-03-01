"""
Evidence table artifact generator.

Extracts claim-evidence pairs from RAG results with citations.
"""
from __future__ import annotations

import json
import pandas as pd
from pathlib import Path

from src.rag.generate import call_llm
from src.artifacts.prompts import EVIDENCE_TABLE_PROMPT
from src.config import GENERATION_MODEL


def get_artifacts_dir() -> Path:
    """Get artifacts directory, creating it if needed."""
    from src.config import OUTPUTS_DIR

    artifacts_dir = OUTPUTS_DIR / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    return artifacts_dir


def generate_evidence_table(
    thread_id: str,
    query: str,
    answer: str,
    context_chunks: list[dict],
    model: str = GENERATION_MODEL
) -> dict:
    """
    Generate evidence table artifact from thread data.

    Args:
        thread_id: Thread UUID for naming output files.
        query: Original research question.
        answer: Generated answer with citations.
        context_chunks: Retrieved chunks with full text.
        model: LLM model to use for extraction.

    Returns:
        Dict with:
        - csv_path: Path to CSV file
        - md_path: Path to Markdown file
        - table: List of evidence entries
        - row_count: Number of entries
    """
    # Build prompt with context
    chunks_text = "\n\n".join([
        f"[Chunk ID: {c.get('chunk_id', 'unknown')}]\n"
        f"Source: {c.get('source_id', 'unknown')}\n"
        f"Text: {c.get('text', '')[:500]}..."  # Limit to 500 chars for prompt efficiency
        for c in context_chunks
        if 'text' in c
    ])

    user_msg = f"""{EVIDENCE_TABLE_PROMPT}

## Answer to Analyze
{answer}

## Evidence Chunks
{chunks_text}

Generate the evidence table JSON now:"""

    messages = [
        {"role": "system", "content": "You are a precise evidence extraction assistant."},
        {"role": "user", "content": user_msg}
    ]

    # Call LLM for structured extraction (reuse Phase 2 function)
    response = call_llm(messages, model=model)

    # Parse JSON (with error handling)
    try:
        # Extract JSON from markdown code blocks if present
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0].strip()
        else:
            json_str = response.strip()

        data = json.loads(json_str)
        table_data = data.get("table", [])

        if not table_data:
            raise ValueError("Empty table in LLM response")

    except (json.JSONDecodeError, KeyError, ValueError) as e:
        # Fallback: minimal table from error
        table_data = [{
            "claim": "Error parsing LLM output",
            "evidence_snippet": str(e)[:100],
            "source_id": "N/A",
            "chunk_id": "N/A",
            "confidence": "LOW",
            "notes": f"JSON parse error. Raw response: {response[:200]}"
        }]

    # Save as CSV
    df = pd.DataFrame(table_data)
    artifacts_dir = get_artifacts_dir()
    csv_path = artifacts_dir / f"evidence_table_{thread_id}.csv"
    df.to_csv(csv_path, index=False, encoding='utf-8')

    # Save as Markdown
    md_path = artifacts_dir / f"evidence_table_{thread_id}.md"
    md_content = f"""# Evidence Table

**Query**: {query}
**Thread ID**: `{thread_id}`
**Generated**: {pd.Timestamp.now().isoformat()}

---

{df.to_markdown(index=False)}

---

**Note**: Confidence levels:
- HIGH: Direct statement, explicit in chunk
- MEDIUM: Reasonable inference from chunk
- LOW: Weak connection or contradictory evidence exists
"""

    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)

    return {
        "csv_path": str(csv_path),
        "md_path": str(md_path),
        "table": table_data,
        "row_count": len(table_data)
    }
