"""
rerank.py – Cross-encoder reranking (Enhancement #1).

Takes the initial retrieval pool (top-20) and reranks using a
cross-encoder model to produce a more precise top-5.
"""
from __future__ import annotations

from src.config import RERANK_MODEL, RERANK_TOP_K


class CrossEncoderReranker:
    """Rerank retrieved chunks using a cross-encoder model."""

    def __init__(self, model_name: str = RERANK_MODEL):
        self.model_name = model_name
        self._model = None

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(
        self,
        query: str,
        candidates: list[tuple[dict, float]],
        top_k: int = RERANK_TOP_K,
    ) -> list[tuple[dict, float]]:
        """
        Rerank candidates using cross-encoder scores.

        Args:
            query: The user query.
            candidates: List of (chunk_metadata, initial_score) from retrieval.
            top_k: Number of top results to return after reranking.

        Returns:
            Reranked list of (chunk_metadata, rerank_score), sorted by score descending.
        """
        if not candidates:
            return []

        model = self._load_model()

        # Prepare pairs for cross-encoder
        pairs = [(query, meta["text"]) for meta, _ in candidates]

        # Score all pairs
        scores = model.predict(pairs)

        # Combine with metadata
        scored = list(zip([m for m, _ in candidates], scores))
        scored.sort(key=lambda x: x[1], reverse=True)

        # Return top_k
        return [(meta, float(score)) for meta, score in scored[:top_k]]


# Singleton
_reranker = None


def get_reranker() -> CrossEncoderReranker:
    """Get a cached reranker instance."""
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoderReranker()
    return _reranker
