"""
metrics.py – Evaluation metrics for the RAG pipeline.

Implements:
  1. Groundedness / Faithfulness (primary metric)
  2. Citation Precision (secondary metric)

Both are scored on a 1–4 scale matching the Phase 1 rubric.
"""
from __future__ import annotations

import re
from typing import Optional
from src.rag.trust import extract_citations, verify_citations


def score_groundedness(
    answer: str,
    context_chunks: list[dict],
) -> dict:
    """
    Score the groundedness/faithfulness of an answer (1–4 scale).

    4: All claims grounded in evidence; citations correct; uncertainty stated.
    3: Mostly correct; minor missing nuance or citation issues.
    2: Partially correct; key omissions or weak grounding.
    1: Not usable; hallucinated claims or fabricated citations.

    This is an automated heuristic scorer. For full evaluation,
    manual review is also needed.
    """
    verification = verify_citations(answer, context_chunks)

    total_citations = verification["citation_count"]
    valid_citations = len(verification["valid_citations"])
    invalid_citations = len(verification["invalid_citations"])
    has_refusal = verification["has_refusal"]

    # Count sentences (rough proxy for claims)
    sentences = [s.strip() for s in re.split(r"[.!?]+", answer) if len(s.strip()) > 20]
    sentence_count = max(1, len(sentences))

    # Heuristic scoring
    score = 4  # start optimistic

    # Penalty: invalid citations (hallucinated)
    if invalid_citations > 0:
        score = min(score, 1)  # immediate fail

    # Penalty: no citations at all and no refusal
    elif total_citations == 0 and not has_refusal:
        score = min(score, 2)

    # Penalty: very low citation density
    elif total_citations < sentence_count * 0.2:
        score = min(score, 2)

    # Penalty: low citation density
    elif total_citations < sentence_count * 0.4:
        score = min(score, 3)

    # Bonus: has appropriate refusal
    if has_refusal and total_citations == 0:
        # Check if expected_sources is empty (edge case) -- handled by caller
        pass

    return {
        "groundedness_score": score,
        "total_citations": total_citations,
        "valid_citations": valid_citations,
        "invalid_citations": invalid_citations,
        "sentence_count": sentence_count,
        "has_refusal": has_refusal,
        "citation_density": total_citations / sentence_count if sentence_count > 0 else 0,
    }


def score_citation_precision(
    answer: str,
    context_chunks: list[dict],
    expected_sources: list[str],
) -> dict:
    """
    Score citation precision: how well citations match expected sources.

    4: All citations point to expected sources; no spurious citations.
    3: Most citations correct; minor source mismatch.
    2: Some correct citations; notable mismatches.
    1: Mostly wrong or fabricated citations.
    """
    cited_pairs = extract_citations(answer)
    cited_source_ids = {src for src, _ in cited_pairs}

    if not cited_pairs:
        # If expected_sources is empty and there's a refusal, that's correct
        refusal_patterns = [
            "no evidence found",
            "insufficient evidence",
            "not enough evidence",
            "cannot be determined from the evidence",
            "no relevant evidence",
            "does not contain",
            "no specific evidence",
            "not addressed",
            "not discussed",
        ]
        has_refusal = any(p in answer.lower() for p in refusal_patterns)

        if not expected_sources and has_refusal:
            return {
                "citation_precision_score": 4,
                "cited_sources": [],
                "expected_sources": expected_sources,
                "correct_source_citations": 0,
                "spurious_source_citations": 0,
                "note": "Correct refusal for edge-case query",
            }
        elif not expected_sources:
            return {
                "citation_precision_score": 3,
                "cited_sources": [],
                "expected_sources": expected_sources,
                "correct_source_citations": 0,
                "spurious_source_citations": 0,
                "note": "No citations and no explicit refusal for edge case",
            }
        elif has_refusal:
            # Model honestly refused because evidence wasn't retrieved
            return {
                "citation_precision_score": 3,
                "cited_sources": [],
                "expected_sources": expected_sources,
                "correct_source_citations": 0,
                "spurious_source_citations": 0,
                "note": "Honest refusal — evidence not in retrieved context",
            }
        else:
            return {
                "citation_precision_score": 1,
                "cited_sources": [],
                "expected_sources": expected_sources,
                "correct_source_citations": 0,
                "spurious_source_citations": 0,
                "note": "No citations found but expected sources exist",
            }

    expected_set = set(expected_sources) if expected_sources else set()

    correct = cited_source_ids & expected_set if expected_set else cited_source_ids
    spurious = cited_source_ids - expected_set if expected_set else set()

    # If no expected sources but citations exist, check if it's an edge case
    if not expected_set:
        # Edge case: should have refused
        score = 2 if len(cited_pairs) <= 2 else 1
        return {
            "citation_precision_score": score,
            "cited_sources": list(cited_source_ids),
            "expected_sources": expected_sources,
            "correct_source_citations": 0,
            "spurious_source_citations": len(cited_source_ids),
            "note": "Citations found for edge-case query (should have refused)",
        }

    # Calculate precision
    if len(cited_source_ids) == 0:
        precision = 0
    else:
        precision = len(correct) / len(cited_source_ids)

    # Map precision to score
    if precision >= 0.8:
        score = 4
    elif precision >= 0.5:
        score = 3
    elif precision >= 0.3:
        score = 2
    else:
        score = 1

    return {
        "citation_precision_score": score,
        "cited_sources": list(cited_source_ids),
        "expected_sources": expected_sources,
        "correct_source_citations": len(correct),
        "spurious_source_citations": len(spurious),
        "precision": precision,
    }


def compute_all_metrics(
    answer: str,
    context_chunks: list[dict],
    expected_sources: Optional[list[str]] = None,
) -> dict:
    """Compute all metrics for a single query-answer pair."""
    groundedness = score_groundedness(answer, context_chunks)
    citation_precision = score_citation_precision(
        answer, context_chunks, expected_sources or []
    )

    return {
        "groundedness": groundedness,
        "citation_precision": citation_precision,
        "overall_score": (
            groundedness["groundedness_score"] +
            citation_precision["citation_precision_score"]
        ) / 2,
    }
