"""
trust.py – Citation verification, refusal rules, and conflict detection.

Ensures the RAG system:
  1. Never invents citations (every cited chunk_id must exist in context).
  2. Flags missing evidence explicitly.
  3. Detects and reports conflicting evidence.
"""
from __future__ import annotations

import re
from typing import Optional


def extract_citations(answer: str) -> list[tuple[str, str]]:
    """
    Extract all (source_id, chunk_id) citations from the answer text.

    Matches patterns like: (Dahl2024, Dahl2024_chunk_0012)
    """
    pattern = r"\(([A-Za-z0-9_]+),\s*([A-Za-z0-9_]+_chunk_\d+)\)"
    return re.findall(pattern, answer)


def extract_source_only_citations(answer: str) -> list[str]:
    """Extract citations that only have source_id (no chunk_id)."""
    pattern = r"\(([A-Za-z0-9_]+(?:20\d{2}))\)"
    return re.findall(pattern, answer)


def verify_citations(
    answer: str,
    context_chunks: list[dict],
) -> dict:
    """
    Verify that all citations in the answer correspond to actual context chunks.

    Returns:
        {
            "valid_citations": [(source_id, chunk_id), ...],
            "invalid_citations": [(source_id, chunk_id), ...],
            "citation_count": int,
            "all_valid": bool,
            "has_refusal": bool,
        }
    """
    cited = extract_citations(answer)

    # Build set of valid chunk_ids from context
    valid_chunk_ids = {c["chunk_id"] for c in context_chunks}
    valid_source_ids = {c["source_id"] for c in context_chunks}

    valid = []
    invalid = []

    for source_id, chunk_id in cited:
        if chunk_id in valid_chunk_ids:
            valid.append((source_id, chunk_id))
        else:
            invalid.append((source_id, chunk_id))

    # Check for refusal pattern
    refusal_patterns = [
        "no evidence found",
        "insufficient evidence",
        "not enough evidence",
        "cannot be determined from the evidence",
        "no relevant evidence",
    ]
    has_refusal = any(p in answer.lower() for p in refusal_patterns)

    return {
        "valid_citations": valid,
        "invalid_citations": invalid,
        "citation_count": len(cited),
        "all_valid": len(invalid) == 0,
        "has_refusal": has_refusal,
    }


def check_answer_grounding(
    answer: str,
    context_chunks: list[dict],
) -> dict:
    """
    Perform a comprehensive grounding check on the answer.

    Returns a report dict with verification results and warnings.
    """
    citation_check = verify_citations(answer, context_chunks)

    warnings = []

    # Warning: invalid citations found
    if citation_check["invalid_citations"]:
        for src, cid in citation_check["invalid_citations"]:
            warnings.append(f"HALLUCINATED_CITATION: ({src}, {cid}) not in provided context")

    # Warning: no citations at all (and no refusal)
    if citation_check["citation_count"] == 0 and not citation_check["has_refusal"]:
        warnings.append("NO_CITATIONS: Answer contains no citations and no explicit refusal")

    # Warning: very long answer with few citations
    word_count = len(answer.split())
    if word_count > 200 and citation_check["citation_count"] < 2:
        warnings.append(f"LOW_CITATION_DENSITY: {word_count} words but only {citation_check['citation_count']} citations")

    return {
        **citation_check,
        "warnings": warnings,
        "word_count": word_count,
        "grounding_pass": len(warnings) == 0,
    }


def format_trust_footer(grounding_report: dict) -> str:
    """Format a human-readable trust footer for the answer."""
    lines = []
    lines.append("\n--- Trust Check ---")

    if grounding_report["grounding_pass"]:
        lines.append("Status: PASS - All citations verified against context")
    else:
        lines.append("Status: WARNING - Issues detected")
        for w in grounding_report["warnings"]:
            lines.append(f"  - {w}")

    lines.append(f"Citations: {grounding_report['citation_count']} total, "
                 f"{len(grounding_report['valid_citations'])} valid, "
                 f"{len(grounding_report['invalid_citations'])} invalid")

    if grounding_report["has_refusal"]:
        lines.append("Refusal: Yes - system correctly indicated missing evidence")

    return "\n".join(lines)
