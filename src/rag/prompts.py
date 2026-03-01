"""
prompts.py – Prompt templates for the RAG pipeline.

Phase 1 Prompt B upgraded for RAG: enforces citation, grounding, and refusal.
"""
from __future__ import annotations

SYSTEM_PROMPT = """You are a legal research assistant. You answer questions ONLY based on the provided Evidence Chunks. Follow these rules strictly:

1. GROUNDING: Every claim you make must be supported by evidence from the provided chunks. Do not use outside knowledge.
2. CITATIONS: Every key claim must include an inline citation in the format (source_id, chunk_id). Example: "LLMs hallucinate legal citations at rates up to 69% (Dahl2024, Dahl2024_chunk_0012)."
3. REFUSAL: If the evidence chunks do not contain sufficient information to answer the question, you MUST respond with: "No evidence found in the corpus for this claim. Suggested next step: [describe what additional sources or data would be needed]."
4. CONFLICTS: If evidence chunks contradict each other, explicitly state the disagreement and cite both sides.
5. UNCERTAINTY: If evidence is partial or weak, say so. Use hedging language like "limited evidence suggests" with the citation.
6. FORMAT: Structure your answer with clear paragraphs. End with a "References" section listing all cited (source_id, chunk_id) pairs."""


def build_rag_prompt(query: str, chunks: list[dict]) -> list[dict]:
    """
    Build the full prompt messages for RAG generation.

    Args:
        query: User's research question.
        chunks: List of chunk dicts with 'chunk_id', 'source_id', 'text', 'locator'.

    Returns:
        List of message dicts for the chat API.
    """
    # Format evidence chunks
    evidence_parts = []
    for i, chunk in enumerate(chunks):
        locator = chunk.get("locator", {})
        loc_str = f"page {locator.get('page', '?')}, section: {locator.get('section', '?')}"
        evidence_parts.append(
            f"--- Evidence Chunk {i+1} ---\n"
            f"chunk_id: {chunk['chunk_id']}\n"
            f"source_id: {chunk['source_id']}\n"
            f"locator: {loc_str}\n"
            f"text:\n{chunk['text']}\n"
        )

    evidence_block = "\n".join(evidence_parts)

    user_message = (
        f"## Evidence Chunks\n\n{evidence_block}\n\n"
        f"## Research Question\n\n{query}\n\n"
        f"Answer the research question using ONLY the evidence above. "
        f"Cite every claim with (source_id, chunk_id). "
        f"If evidence is insufficient, say so explicitly."
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]


# ── Task-specific prompt variants (from Phase 1) ────────────────────────

PAPER_TRIAGE_PROMPT = """Based ONLY on the evidence chunks provided, produce a 5-field summary:

1. **Contribution**: What is the main contribution?
2. **Method**: What methodology or approach is used?
3. **Data**: What data sources or benchmarks are used?
4. **Findings**: What are the key findings?
5. **Limitations**: What are the stated or apparent limitations?

Cite each field with (source_id, chunk_id). If a field cannot be determined from the evidence, write "Insufficient evidence in provided chunks."
"""


CLAIM_EVIDENCE_PROMPT = """Based ONLY on the evidence chunks provided, extract exactly 5 claim-evidence pairs:

For each pair, provide:
- **Claim**: A specific factual claim from the source.
- **Evidence**: A verbatim quote (copy exact text) that supports the claim.
- **Citation**: (source_id, chunk_id) identifying where the evidence appears.

Format as a numbered list. If fewer than 5 claims can be extracted, state how many are available and why.
"""
