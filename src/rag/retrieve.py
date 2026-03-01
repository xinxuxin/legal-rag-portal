"""
retrieve.py – Vector retrieval + BM25 hybrid retrieval.

Provides:
  - vector_search(query, top_k) -> list of (chunk_meta, score)
  - bm25_search(query, top_k) -> list of (chunk_meta, score)
  - hybrid_search(query, top_k) -> list of (chunk_meta, score)
"""
from __future__ import annotations

import json
import numpy as np
import faiss
from pathlib import Path
from typing import Optional

from src.config import (
    INDEX_DIR, RETRIEVAL_TOP_K, BM25_WEIGHT, VECTOR_WEIGHT,
    EMBEDDING_MODEL,
)


class VectorRetriever:
    """FAISS-based dense retriever."""

    def __init__(self):
        self.index: Optional[faiss.Index] = None
        self.metadata: list[dict] = []
        self._encoder = None

    def load(self):
        """Load FAISS index and metadata from disk."""
        faiss_path = INDEX_DIR / "faiss.index"
        meta_path = INDEX_DIR / "chunk_metadata.json"

        if not faiss_path.exists():
            raise FileNotFoundError(f"FAISS index not found at {faiss_path}. Run build_index first.")

        self.index = faiss.read_index(str(faiss_path))
        with open(meta_path, encoding="utf-8") as f:
            self.metadata = json.load(f)

        print(f"Loaded FAISS index: {self.index.ntotal} vectors")

    def _get_encoder(self):
        if self._encoder is None:
            from sentence_transformers import SentenceTransformer
            self._encoder = SentenceTransformer(EMBEDDING_MODEL)
        return self._encoder

    def search(self, query: str, top_k: int = RETRIEVAL_TOP_K) -> list[tuple[dict, float]]:
        """Search for top-k chunks by vector similarity."""
        if self.index is None:
            self.load()

        encoder = self._get_encoder()
        q_emb = encoder.encode([query], normalize_embeddings=True)
        q_emb = np.array(q_emb, dtype=np.float32)

        scores, indices = self.index.search(q_emb, min(top_k, self.index.ntotal))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            results.append((self.metadata[idx], float(score)))

        return results


class BM25Retriever:
    """BM25 sparse retriever over chunk texts."""

    def __init__(self):
        self.bm25 = None
        self.metadata: list[dict] = []

    def load(self):
        """Load chunk metadata and build BM25 index."""
        from rank_bm25 import BM25Okapi

        meta_path = INDEX_DIR / "chunk_metadata.json"
        if not meta_path.exists():
            raise FileNotFoundError(f"Chunk metadata not found at {meta_path}")

        with open(meta_path, encoding="utf-8") as f:
            self.metadata = json.load(f)

        # Tokenize for BM25
        corpus = [doc["text"].lower().split() for doc in self.metadata]
        self.bm25 = BM25Okapi(corpus)
        print(f"BM25 index built over {len(corpus)} chunks")

    def search(self, query: str, top_k: int = RETRIEVAL_TOP_K) -> list[tuple[dict, float]]:
        """Search for top-k chunks by BM25 score."""
        if self.bm25 is None:
            self.load()

        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)

        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in top_indices:
            if scores[idx] > 0:
                results.append((self.metadata[idx], float(scores[idx])))

        return results


class HybridRetriever:
    """Combines vector + BM25 retrieval with score fusion."""

    def __init__(self):
        self.vector = VectorRetriever()
        self.bm25 = BM25Retriever()

    def load(self):
        self.vector.load()
        self.bm25.load()

    def search(self, query: str, top_k: int = RETRIEVAL_TOP_K) -> list[tuple[dict, float]]:
        """Hybrid search with reciprocal rank fusion."""
        vec_results = self.vector.search(query, top_k=top_k)
        bm25_results = self.bm25.search(query, top_k=top_k)

        # Reciprocal Rank Fusion
        k = 60  # RRF constant
        scores = {}

        for rank, (meta, _score) in enumerate(vec_results):
            cid = meta["chunk_id"]
            scores[cid] = scores.get(cid, 0) + VECTOR_WEIGHT / (k + rank + 1)

        for rank, (meta, _score) in enumerate(bm25_results):
            cid = meta["chunk_id"]
            scores[cid] = scores.get(cid, 0) + BM25_WEIGHT / (k + rank + 1)

        # Build lookup
        chunk_lookup = {}
        for meta, _ in vec_results + bm25_results:
            chunk_lookup[meta["chunk_id"]] = meta

        # Sort by fused score
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)[:top_k]

        return [(chunk_lookup[cid], scores[cid]) for cid in sorted_ids]


# Convenience singleton
_retriever = None


def get_retriever(mode: str = "hybrid"):
    """Get a retriever instance (cached)."""
    global _retriever
    if _retriever is None:
        if mode == "hybrid":
            _retriever = HybridRetriever()
        elif mode == "bm25":
            _retriever = BM25Retriever()
        else:
            _retriever = VectorRetriever()
        _retriever.load()
    return _retriever
