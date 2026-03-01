"""
Thread data schema - wraps RAG results for persistence.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional
import uuid


@dataclass
class Thread:
    """
    Represents a single research thread (query + answer + evidence).

    This wraps the output from rag_answer() and adds a unique thread_id
    for persistence and retrieval.
    """
    thread_id: str
    query: str
    answer: str
    model: str
    retrieval_mode: str
    use_rerank: bool
    context_chunks: list[dict]
    grounding_report: dict
    timestamp: str
    artifacts: Optional[list[str]] = None

    @classmethod
    def from_rag_result(cls, rag_result: dict, thread_id: Optional[str] = None) -> Thread:
        """
        Create a Thread from rag_answer() output.

        Args:
            rag_result: Dict returned by rag_answer() function.
            thread_id: Optional thread ID. If not provided, generates a new UUID.

        Returns:
            Thread instance.
        """
        if thread_id is None:
            thread_id = str(uuid.uuid4())

        return cls(
            thread_id=thread_id,
            query=rag_result["query"],
            answer=rag_result["answer"],
            model=rag_result["model"],
            retrieval_mode=rag_result["retrieval_mode"],
            use_rerank=rag_result["use_rerank"],
            context_chunks=rag_result["context_chunks"],
            grounding_report=rag_result["grounding_report"],
            timestamp=rag_result["timestamp"],
            artifacts=rag_result.get("artifacts", None),
        )

    def to_dict(self) -> dict:
        """Convert Thread to dictionary for JSON serialization."""
        return asdict(self)
